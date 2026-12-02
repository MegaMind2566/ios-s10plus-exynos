"""Offline tests for the private-output native compilation experiment."""

import importlib.util
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("kernel_build_probe", ROOT / "scripts/kernel-build-probe.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class KernelBuildProbeTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/build-probe-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_build_commands_keep_target_flags_isolated_roots_and_single_job(self):
        for target in ("installhdrs", "build"):
            command = probe.make_command(self.root, self.root / "deps", self.root / "kdk", 7516192768, target)
            self.assertEqual(command[0], "/usr/bin/make")
            for value in ("SDKROOT=macosx", "SDKVERSION=26.5", "PLATFORM=iPhoneOS",
                          "TARGET_CONFIGS=DEVELOPMENT ARM64 B2L", "BUILD_LTO=0",
                          "BTI_BUILD=0", "MAKEJOBS=-j1", "MEMORY_SIZE=7516192768"):
                self.assertIn(value, command)
            self.assertEqual(command[-1], target)
            self.assertNotIn("all", command)
            self.assertNotIn("-w", command)
            self.assertIn("DSTROOT=" + str(self.root / "deps"), command)
        with self.assertRaises(probe.ProbeError):
            probe.make_command(self.root, self.root, self.root, 1, "clean")

    def test_diagnostics_publish_categories_and_safe_relative_headers_only(self):
        raw = (
            b"/Users/PRIVATE/source.c: fatal error: 'machine/types.h' file not found\n"
            b"fatal error: '/Users/PRIVATE/secret.h' file not found\n"
            b"fatal error: '../PRIVATE/key.h' file not found\n"
            b"error: use of undeclared identifier 'PRIVATE'\n"
            b"Undefined symbols for architecture arm64:\n"
        )
        report = probe.diagnostics(raw)
        self.assertEqual(report["missing_headers"], ["machine/types.h"])
        self.assertIn("undeclared_identifier", report["categories"])
        self.assertIn("undefined_symbols", report["categories"])
        self.assertNotIn("PRIVATE", json.dumps(report))

    def test_real_command_failure_is_private_and_retains_raw_local_log(self):
        experiment = probe.Experiment(self.root)
        command = [sys.executable, "-c", "import sys; print('PRIVATE',file=sys.stderr); sys.exit(7)"]
        with self.assertRaisesRegex(probe.ProbeError, "original_command_failed"):
            experiment.run(command, "original_command", timeout=10)
        self.assertEqual(experiment.report["phases"][-1]["exit_status"], 7)
        self.assertNotIn("PRIVATE", json.dumps(experiment.report))
        self.assertIn(b"PRIVATE", (self.root / "original_command.log").read_bytes())

    def test_merge_accepts_identical_overlap_but_never_overwrites_a_conflict(self):
        roots = [self.root / "first", self.root / "second"]
        for root in roots:
            (root / "include").mkdir(parents=True)
            (root / "include/same.h").write_text("original identical header")
        destination = self.root / "merged"
        probe.merge_payloads(roots, destination)
        self.assertEqual((destination / "include/same.h").read_text(), "original identical header")
        (roots[1] / "include/same.h").write_text("different original fixture")
        with self.assertRaisesRegex(probe.ProbeError, "kdk_merge_conflict"):
            probe.merge_payloads(roots, self.root / "conflicting")
        self.assertEqual((destination / "include/same.h").read_text(), "original identical header")

    def test_existing_merge_destination_refuses_before_mutation(self):
        destination = self.root / "existing"
        destination.mkdir()
        (destination / "owner.txt").write_text("retain")
        with self.assertRaises(probe.ProbeError):
            probe.merge_payloads([], destination)
        self.assertEqual((destination / "owner.txt").read_text(), "retain")

    def test_selected_sdk_header_is_copied_exactly_to_isolated_kernel_includes(self):
        sdk, deps = self.root / "sdk-fixture", self.root / "deps"
        header = sdk / "usr/include/TargetConditionals.h"
        header.parent.mkdir(parents=True)
        original = b"/* Original non-SDK unit fixture; not a production header. */\n"
        header.write_bytes(original)
        result = probe.stage_target_conditionals(sdk, deps)
        target = deps / "usr/local/include/kernel/TargetConditionals.h"
        self.assertEqual(target.read_bytes(), original)
        self.assertEqual(result["bytes"], len(original))
        self.assertEqual(len(result["sha256"]), 64)
        self.assertEqual(probe.stage_target_conditionals(sdk, deps), result)
        target.write_bytes(b"retain conflicting owner bytes")
        with self.assertRaisesRegex(probe.ProbeError, "target_conditionals_conflict"):
            probe.stage_target_conditionals(sdk, deps)
        self.assertEqual(target.read_bytes(), b"retain conflicting owner bytes")

    def test_missing_sdk_header_is_not_replaced_with_a_synthetic_header(self):
        with self.assertRaisesRegex(probe.ProbeError, "target_conditionals_missing"):
            probe.stage_target_conditionals(self.root / "missing", self.root / "deps")
        self.assertFalse((self.root / "deps").exists())

    def test_external_package_symlink_is_rejected_without_following_it(self):
        roots = [self.root / "first", self.root / "second"]
        for root in roots:
            root.mkdir()
        source = roots[0] / "external"
        source.write_text("original link-adapter fixture")
        original = Path.is_symlink

        def is_link(path):
            return path == source or original(path)

        with patch.object(Path, "is_symlink", is_link):
            with patch.object(probe.os, "readlink", return_value="../outside"):
                with self.assertRaisesRegex(probe.ProbeError, "kdk_merge_escaped_link"):
                    probe.merge_payloads(roots, self.root / "merged")

    def test_wrong_host_refuses_before_output_network_or_build(self):
        output = self.root / "not-created"
        with patch.object(probe.host, "collect", return_value={"metadata_checks_passed": False}):
            with patch.object(probe.Experiment, "run") as native:
                report = probe.collect(output)
        native.assert_not_called()
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(report["kernel_build"], "NOT_RUN")
        self.assertFalse(output.exists())

    def test_existing_output_refuses_even_on_an_eligible_host(self):
        with patch.object(probe.host, "collect", return_value={"metadata_checks_passed": True}):
            with self.assertRaisesRegex(probe.ProbeError, "invalid_or_existing_output"):
                probe.collect(self.root)

    def test_io_failure_after_a_build_attempt_has_a_terminal_failed_state(self):
        def fail(experiment, preflight):
            experiment.report["kernel_build"] = "ATTEMPTING"
            raise OSError("PRIVATE path")

        with patch.object(probe.host, "collect", return_value={"metadata_checks_passed": True, "xcode": {}}):
            with patch.object(probe.Experiment, "compile", fail):
                report = probe.collect(self.root / "failed")
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(report["kernel_build"], "FAILED")
        self.assertNotIn("PRIVATE", json.dumps(report))

    def test_cli_errors_do_not_echo_arguments_or_io_paths(self):
        for error in (OSError("PRIVATE"), ValueError("PRIVATE"), probe.ProbeError("fixed_code")):
            output = io.StringIO()
            with patch.object(probe, "collect", side_effect=error):
                with contextlib.redirect_stdout(output):
                    self.assertEqual(probe.main(["--output", str(self.root)]), 1)
            self.assertNotIn("PRIVATE", output.getvalue())

    def test_workflow_is_manual_free_fixed_and_never_uploads_or_uses_secrets(self):
        workflow = json.loads((ROOT / ".github/workflows/kernel-build-probe.yml").read_text())
        self.assertEqual(workflow["on"], {"workflow_dispatch": {}})
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual(set(workflow["jobs"]), {"compile"})
        job = workflow["jobs"]["compile"]
        self.assertEqual(job["runs-on"], "xcode-27")
        self.assertEqual(job["timeout-minutes"], 45)
        reference = json.loads((ROOT / ".github/workflows/macos-preflight.yml").read_text())["jobs"]["metadata"]
        self.assertEqual(job["env"], reference["env"])
        self.assertEqual(job["steps"][0], reference["steps"][0])
        self.assertEqual(job["steps"][1], reference["steps"][1])
        self.assertEqual(job["steps"][2], {
            "name": "Private-output kernel compilation experiment",
            "run": "python3 scripts/kernel-build-probe.py --output out/native-kernel-probe-01",
            "timeout-minutes": 40,
        })
        self.assertEqual(len(job["steps"]), 3)
        self.assertNotIn("secrets.", json.dumps(workflow))
        self.assertNotIn("upload", json.dumps(workflow))


if __name__ == "__main__":
    unittest.main()
