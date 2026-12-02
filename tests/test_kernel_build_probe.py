"""Offline tests for the private-output native compilation experiment."""

import importlib.util
import contextlib
import io
import json
from pathlib import Path
import struct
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

    def test_artifact_lookup_uses_the_embedded_build_target_not_the_macos_install_name(self):
        expected = self.root / "build/obj/DEVELOPMENT_ARM64_B2L/mach.development.b2l"
        expected.parent.mkdir(parents=True)
        # Original header-only fixture; deliberately not an EFI-loadable kernel.
        expected.write_bytes(struct.pack("<8I", 0xFEEDFACF, 0x100000C, 0, 2, 0, 0, 0, 0))
        kernel, info = probe.kernel_output(self.root)
        self.assertEqual(kernel, expected)
        self.assertEqual(info["path"], "build/obj/DEVELOPMENT_ARM64_B2L/mach.development.b2l")
        self.assertEqual(info["bytes"], 32)
        self.assertEqual(len(info["sha256"]), 64)
        expected.unlink()
        wrong = self.root / "build/sym/kernel.development.b2l"
        wrong.parent.mkdir(parents=True)
        wrong.write_bytes(b"must not be accepted as the embedded build output")
        with self.assertRaisesRegex(probe.ProbeError, "kernel_build_output_missing"):
            probe.kernel_output(self.root)

    def test_wrong_cpu_subtype_or_file_kind_is_not_accepted_at_the_correct_path(self):
        expected = self.root / "build/obj/DEVELOPMENT_ARM64_B2L/mach.development.b2l"
        expected.parent.mkdir(parents=True)
        for cpu, subtype, kind in ((0x1000007, 0, 2), (0x100000C, 2, 2), (0x100000C, 0, 1)):
            expected.write_bytes(struct.pack("<8I", 0xFEEDFACF, cpu, subtype, kind, 0, 0, 0, 0))
            with self.assertRaisesRegex(probe.ProbeError, "kernel_header_not_generic_arm64_execute"):
                probe.kernel_output(self.root)

    def test_real_loader_inspector_output_is_strictly_parsed_without_raw_output(self):
        raw = b"ARM64 XNU: 8 segments, VA 0xfffffff007000000..0xfffffff009000000, entry 0xfffffff007004000\n"
        report = probe.loader_inspection(raw)
        self.assertEqual(report["segments"], 8)
        self.assertEqual(report["entry"], 0xFFFFFFF007004000)
        for bad in (b"PRIVATE", raw + b"PRIVATE", raw.replace(b"8 segments", b"33 segments"),
                    raw.replace(b"entry 0xfffffff007004000", b"entry 0x1000")):
            with self.assertRaisesRegex(probe.ProbeError, "loader_inspection_output_invalid"):
                probe.loader_inspection(bad)

    def test_native_inspector_command_retains_both_fatal_sanitizers(self):
        port, binary = self.root / "port", self.root / "inspect-kernel"
        command = probe.loader_inspector_command(port, binary)
        self.assertEqual(command[:3], ["/usr/bin/xcrun", "clang", "-arch"])
        for flag in ("arm64", "-Wall", "-Wextra", "-Werror",
                     "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                     "-fno-omit-frame-pointer"):
            self.assertIn(flag, command)
        self.assertIn(str(port / "tests/inspect_kernel.c"), command)
        self.assertIn(str(port / "uefi/XnuLoader/MachO.c"), command)
        self.assertEqual(command[-2:], ["-o", str(binary)])
        self.assertFalse(any(flag.startswith("-fno-sanitize=") for flag in command))

    def test_supported_native_environment_does_not_disable_either_sanitizer(self):
        self.assertEqual(probe.loader_sanitizer_environment(), {
            "ASAN_OPTIONS": "halt_on_error=1",
            "UBSAN_OPTIONS": "halt_on_error=1:print_stacktrace=1",
        })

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

    def test_inspection_failure_does_not_turn_successful_make_into_a_compile_failure(self):
        def fail(experiment, preflight):
            experiment.report.update(kernel_build="MAKE_SUCCEEDED_INSPECTION_PENDING", kernel_make_exit_status=0)
            raise probe.ProbeError("kernel_build_output_missing")

        with patch.object(probe.host, "collect", return_value={"metadata_checks_passed": True, "xcode": {}}):
            with patch.object(probe.Experiment, "compile", fail):
                report = probe.collect(self.root / "failed-inspection")
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(report["kernel_make_exit_status"], 0)
        self.assertEqual(report["kernel_build"], "ARTIFACT_INSPECTION_FAILED")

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
