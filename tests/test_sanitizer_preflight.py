"""Diagnostic-only native sanitizer smoke; never validates or exports a kernel."""

import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("sanitizer_preflight", ROOT / "scripts/sanitizer-preflight.py")
smoke = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(smoke)


class SanitizerPreflightTests(unittest.TestCase):
    def test_exact_runtime_diagnostics_are_allowlisted_without_raw_text(self):
        report = smoke.probe.diagnostics(
            b"PRIVATE: AddressSanitizer: detect_leaks is not supported on this platform.\n"
            b"ERROR: AddressSanitizer: heap-buffer-overflow at PRIVATE\n"
        )
        self.assertIn("leak_detection_unsupported", report["categories"])
        self.assertIn("address_sanitizer", report["categories"])
        self.assertNotIn("PRIVATE", json.dumps(report))

    def test_loader_rejection_codes_are_bounded_and_not_raw_diagnostics(self):
        for value in (-1, -14):
            report = smoke.probe.diagnostics(f"Rejected kernel: parser result {value}\n".encode())
            self.assertEqual(report["loader_parser_result"], value)
        for raw in (b"Rejected kernel: parser result -99\n", b"PRIVATE -4",
                    b"Rejected kernel: parser result -4 PRIVATE\n"):
            self.assertNotIn("loader_parser_result", smoke.probe.diagnostics(raw))

    def test_unsupported_leak_option_does_not_invalidate_independent_controls_or_pass_profile(self):
        phases = [
            {"phase": "candidate_profile_clean", "exit_status": -6,
             "diagnostics": {"categories": ["leak_detection_unsupported"]}},
            {"phase": "asan_ubsan_clean", "exit_status": 0},
            {"phase": "asan_negative", "exit_status": 1,
             "diagnostics": {"categories": ["address_sanitizer"]}},
            {"phase": "ubsan_negative", "exit_status": 1,
             "diagnostics": {"categories": ["sanitizer_error"]}},
        ]
        result = smoke.evaluate(phases)
        self.assertTrue(result["asan_ubsan_controls_passed"])
        self.assertTrue(result["leak_option_reported_unsupported"])
        self.assertFalse(result["candidate_profile_clean_succeeded"])
        self.assertEqual(result["leak_detection_effectiveness"], "NOT_TESTED")

    def test_missing_or_unrecognized_negative_control_never_passes(self):
        self.assertFalse(smoke.evaluate([])["asan_ubsan_controls_passed"])
        phases = [
            {"phase": "asan_ubsan_clean", "exit_status": 0},
            {"phase": "asan_negative", "exit_status": 1},
            {"phase": "ubsan_negative", "exit_status": 1},
        ]
        self.assertFalse(smoke.evaluate(phases)["asan_ubsan_controls_passed"])
        self.assertFalse(smoke.evaluate(phases)["candidate_profile_clean_succeeded"])

    def test_wrong_host_does_not_compile_or_create_output(self):
        output = ROOT / "out/sanitizer-preflight-wrong-host-test"
        self.assertFalse(output.exists())
        with patch.object(smoke.probe.host, "collect", return_value={"metadata_checks_passed": False}):
            with patch.object(smoke.probe.Experiment, "run") as native:
                report = smoke.collect(output)
        native.assert_not_called()
        self.assertFalse(output.exists())
        self.assertEqual(report["kernel_build"], "NOT_RUN")
        self.assertEqual(report["status"], "FAILED")

    def test_workflow_stays_manual_fixed_free_and_without_binary_export(self):
        workflow = json.loads((ROOT / ".github/workflows/sanitizer-preflight.yml").read_text())
        self.assertEqual(workflow["on"], {"workflow_dispatch": {}})
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual(set(workflow["jobs"]), {"diagnose"})
        job = workflow["jobs"]["diagnose"]
        self.assertEqual(job["runs-on"], "xcode-27")
        self.assertEqual(job["timeout-minutes"], 5)
        reference = json.loads((ROOT / ".github/workflows/macos-preflight.yml").read_text())["jobs"]["metadata"]
        self.assertEqual(job["env"], reference["env"])
        self.assertEqual(job["steps"][:2], reference["steps"][:2])
        self.assertEqual(job["steps"][2], {
            "name": "Diagnose native sanitizer controls",
            "run": "python3 scripts/sanitizer-preflight.py --output out/native-sanitizer-01",
            "timeout-minutes": 2,
        })
        self.assertEqual(len(job["steps"]), 3)
        self.assertNotIn("secrets.", json.dumps(workflow))
        self.assertNotIn("upload", json.dumps(workflow))


if __name__ == "__main__":
    unittest.main()
