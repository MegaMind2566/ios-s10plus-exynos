"""Original native-boundary tests; never a kernel or phone execution."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("diagnostic_build", ROOT / "scripts/ios27-diagnostic-build.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class DiagnosticBuildTests(unittest.TestCase):
    def test_wrong_host_does_not_create_output_or_compile(self):
        with patch.object(probe.cache.input_probe.build.host, "collect", return_value={"metadata_checks_passed": False}), \
                patch.object(probe.cache, "run_command") as run:
            result = probe.collect(ROOT / "out/not-created-diagnostic")
        self.assertEqual(result["status"], "FAILED")
        run.assert_not_called()

    def test_existing_output_refuses_before_native_command(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as scratch, \
                patch.object(probe.cache.input_probe.build.host, "collect", return_value={"metadata_checks_passed": True}), \
                patch.object(probe.cache, "run_command") as run:
            result = probe.collect(Path(scratch))
        self.assertEqual(result["status"], "FAILED")
        run.assert_not_called()

    def test_workflow_remains_manual_public_standard_runner_without_export(self):
        workflow = json.loads((ROOT / ".github/workflows/ios27-diagnostic-build.yml").read_text())
        self.assertEqual(workflow["on"], {"workflow_dispatch": {}})
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        job = workflow["jobs"]["build"]
        self.assertEqual(job["runs-on"], "xcode-27")
        self.assertIn("visibility == 'public'", job["if"])
        self.assertEqual(len([s for s in job["steps"] if "uses" in s]), 1)
        self.assertNotIn("upload", json.dumps(workflow))
