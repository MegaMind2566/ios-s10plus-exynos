import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "macos_preflight", ROOT / "scripts/macos-preflight.py"
)
preflight = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(preflight)


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.responses = {
            ("/usr/bin/sw_vers", "-productVersion"): "27.0.1\n",
            ("/usr/bin/xcodebuild", "-version"): "Xcode 27.1\nBuild version 27A9275\n",
            ("/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-version"): "27.0\n",
            ("/usr/bin/xcrun", "--sdk", "iphoneos", "--show-sdk-version"): "27.1\n",
            ("/usr/bin/xcrun", "clang", "--version"): (
                "Apple clang version 20.0.0 (clang-example)\nTarget: arm64-apple-darwin\n"
            ),
            ("/usr/sbin/sysctl", "-n", "hw.memsize"): "7516192768\n",
            ("/usr/sbin/sysctl", "-n", "hw.logicalcpu"): "3\n",
        }
        self.context = contextlib.ExitStack()
        self.addCleanup(self.context.close)
        self.context.enter_context(patch.dict(
            os.environ, {"DEVELOPER_DIR": preflight.DEVELOPER_DIR}, clear=True
        ))
        self.context.enter_context(patch.object(preflight.platform, "system", return_value="Darwin"))
        self.context.enter_context(patch.object(preflight.platform, "machine", return_value="arm64"))
        self.run = self.context.enter_context(patch.object(
            preflight, "run_command", side_effect=lambda args: self.responses[tuple(args)]
        ))
        self.context.enter_context(patch.object(
            preflight.shutil, "disk_usage", return_value=(100000, 25000, 75000)
        ))
        self.context.enter_context(patch.object(
            preflight.shutil, "which", return_value="/private/unreported/tool/path"
        ))

    def test_valid_metadata_does_not_clear_build_or_device(self):
        report = preflight.collect()
        self.assertTrue(report["metadata_checks_passed"])
        self.assertEqual(report["xcode"], {"version": "27.1", "build": "27A9275"})
        self.assertEqual(report["sdks"], {"macosx": "27.0", "iphoneos": "27.1"})
        self.assertEqual(report["resources"]["memory_bytes"], 7516192768)
        self.assertEqual(report["resources"]["disk_free_bytes"], 75000)
        self.assertEqual(report["build_clearance"], "BLOCKED")
        self.assertEqual(report["kernel_build"], "NOT_RUN")
        self.assertFalse(report["phone_access"])
        self.assertNotIn("/private/unreported", json.dumps(report))

    def test_wrong_os_stops_before_probes(self):
        with patch.object(preflight.platform, "system", return_value="Linux"):
            report = preflight.collect()
        self.assertFalse(report["metadata_checks_passed"])
        self.run.assert_not_called()

    def test_wrong_architecture_stops_before_probes(self):
        with patch.object(preflight.platform, "machine", return_value="x86_64"):
            report = preflight.collect()
        self.assertFalse(report["metadata_checks_passed"])
        self.run.assert_not_called()

    def test_unselected_xcode_stops_before_probes(self):
        with patch.dict(os.environ, {"DEVELOPER_DIR": "/other/Xcode"}):
            report = preflight.collect()
        self.assertFalse(report["metadata_checks_passed"])
        self.run.assert_not_called()

    def test_other_xcode_version_is_not_a_silent_upgrade(self):
        self.responses[("/usr/bin/xcodebuild", "-version")] = (
            "Xcode 27.2\nBuild version 27B52\n"
        )
        self.assertFalse(preflight.collect()["metadata_checks_passed"])

    def test_strict_readings_reject_trailing_text_and_nonnumeric_resources(self):
        readings = {
            ("/usr/bin/sw_vers", "-productVersion"): ("27.0\nPRIVATE", "27.0\x1b"),
            ("/usr/bin/xcodebuild", "-version"): (
                "Xcode 27.1\nBuild version PRIVATE/PATH",
                "Xcode 27.1\nBuild version 27A9275\nPRIVATE",
            ),
            ("/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-version"): ("27.0/private",),
            ("/usr/bin/xcrun", "--sdk", "iphoneos", "--show-sdk-version"): ("27.1\nPRIVATE",),
            ("/usr/sbin/sysctl", "-n", "hw.memsize"): ("0", "-1", "1.5", "1e10"),
            ("/usr/sbin/sysctl", "-n", "hw.logicalcpu"): ("0", "-1", "3\nPRIVATE"),
        }
        for command, values in readings.items():
            original = self.responses[command]
            for value in values:
                with self.subTest(command=command, value=value):
                    self.responses[command] = value
                    report = preflight.collect()
                    self.assertFalse(report["metadata_checks_passed"])
                    self.assertNotIn("PRIVATE", json.dumps(report))
            self.responses[command] = original

    def test_clang_reports_only_the_parsed_apple_version(self):
        command = ("/usr/bin/xcrun", "clang", "--version")
        self.responses[command] += "InstalledDir: /PRIVATE/LOCAL/PATH\n"
        report = preflight.collect()
        self.assertTrue(report["metadata_checks_passed"])
        self.assertEqual(report["apple_clang_version"], "20.0.0")
        self.assertNotIn("PRIVATE", json.dumps(report))

    def test_invalid_or_failed_probes_do_not_disclose_their_output(self):
        for command in self.responses:
            original = self.responses[command]
            for value in (None, "", "PRIVATE-OUTPUT-NOT-FOR-LOGS"):
                with self.subTest(command=command, value=value):
                    self.responses[command] = value
                    report = preflight.collect()
                    self.assertFalse(report["metadata_checks_passed"])
                    self.assertNotIn("PRIVATE-OUTPUT", json.dumps(report))
            self.responses[command] = original

    def test_missing_auxiliary_tools_are_explicit_not_build_success(self):
        with patch.object(preflight.shutil, "which", return_value=None):
            report = preflight.collect()
        self.assertTrue(report["metadata_checks_passed"])
        self.assertTrue(all(value is False for value in report["tools_on_path"].values()))
        self.assertEqual(report["build_clearance"], "BLOCKED")

    def test_invalid_disk_reading_blocks_preflight(self):
        for reading in ((100, 25, -1), (100, 25, 101), (0, 0, 0)):
            with self.subTest(reading=reading):
                with patch.object(preflight.shutil, "disk_usage", return_value=reading):
                    self.assertFalse(preflight.collect()["metadata_checks_passed"])

    def test_disk_errors_are_generic(self):
        with patch.object(preflight.shutil, "disk_usage", side_effect=OSError("PRIVATE-PATH")):
            report = preflight.collect()
        self.assertFalse(report["metadata_checks_passed"])
        self.assertNotIn("PRIVATE-PATH", json.dumps(report))

    def test_summary_labels_metadata_not_execution(self):
        summary = preflight.render_summary(preflight.collect())
        self.assertIn("metadata only", summary)
        self.assertIn("27.1", summary)
        self.assertIn("BLOCKED", summary)
        self.assertIn("NOT_RUN", summary)
        self.assertNotIn("/private/unreported", summary)


class CommandBoundaryTests(unittest.TestCase):
    @staticmethod
    def completed_probe(output, returncode=0):
        def complete(*args, **kwargs):
            kwargs["stdout"].write(output)
            return subprocess.CompletedProcess(args[0], returncode)
        return complete

    def test_process_has_timeout_no_shell_and_discards_stderr(self):
        with patch.object(
            preflight.subprocess, "run", side_effect=self.completed_probe(b"27.1\n")
        ) as run:
            self.assertEqual(preflight.run_command(["/usr/bin/xcodebuild", "-version"]), "27.1")
        self.assertEqual(run.call_args.kwargs["timeout"], 10)
        self.assertIs(run.call_args.kwargs["shell"], False)
        self.assertEqual(run.call_args.kwargs["stderr"], subprocess.DEVNULL)
        self.assertEqual(run.call_args.kwargs["stdin"], subprocess.DEVNULL)
        self.assertNotEqual(run.call_args.kwargs["stdout"], subprocess.PIPE)

    def test_command_failures_and_oversized_output_return_no_payload(self):
        results = [
            self.completed_probe(b"PRIVATE-FAILURE", 1),
            self.completed_probe(b"X" * 4097),
            self.completed_probe(b"\xff"),
        ]
        for result in results:
            with patch.object(preflight.subprocess, "run", side_effect=result):
                self.assertIsNone(preflight.run_command(["/usr/bin/xcodebuild", "-version"]))

    def test_real_subprocess_boundary_accepts_small_and_rejects_large_output(self):
        self.assertEqual(
            preflight.run_command([sys.executable, "-c", "print('27.1')"]), "27.1"
        )
        self.assertIsNone(preflight.run_command([
            sys.executable, "-c", "print('X' * 4097)"
        ]))
        for error in (OSError("PRIVATE-PATH"), subprocess.TimeoutExpired("probe", 10)):
            with patch.object(preflight.subprocess, "run", side_effect=error):
                self.assertIsNone(preflight.run_command(["/usr/bin/xcodebuild", "-version"]))

    def test_cli_returns_failure_and_sanitized_json_for_blocked_report(self):
        report = {"metadata_checks_passed": False, "errors": ["unsupported_host"]}
        output = io.StringIO()
        with patch.object(preflight, "collect", return_value=report):
            with patch.dict(os.environ, {}, clear=True), contextlib.redirect_stdout(output):
                self.assertEqual(preflight.main(), 1)
        self.assertEqual(
            json.loads(output.getvalue().removeprefix(preflight.REPORT_MARKER)), report
        )

    def test_cli_writes_summary_on_success(self):
        report = {"metadata_checks_passed": True}
        with tempfile.TemporaryDirectory() as directory:
            summary_path = Path(directory) / "summary.md"
            with patch.object(preflight, "collect", return_value=report):
                with patch.object(preflight, "render_summary", return_value="metadata only\n"):
                    with patch.dict(
                        os.environ, {"GITHUB_STEP_SUMMARY": str(summary_path)}, clear=True
                    ), contextlib.redirect_stdout(io.StringIO()):
                        self.assertEqual(preflight.main(), 0)
            self.assertEqual(summary_path.read_text(encoding="utf-8"), "metadata only\n")


if __name__ == "__main__":
    unittest.main()
