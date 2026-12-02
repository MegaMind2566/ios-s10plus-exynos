"""Verify derivative dispatch/wiring without pretending to compile XNU."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("geometry_build", ROOT / "scripts/ios27-geometry-build.py")
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)


class GeometryBuildTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/geometry-build-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_default_preparation_still_uses_original_kernel_only_profile(self):
        experiment = build.base.Experiment(self.root)
        sources = {"port": self.root / "port", "xnu": self.root / "xnu"}
        with patch.object(build.base.prep, "prepare", return_value={"fixture": True}) as prepare:
            self.assertEqual(experiment.prepare_sources(sources), {"fixture": True})
        prepare.assert_called_once_with(sources["port"], sources["xnu"], self.root / "prepared", "kernel-only")
        self.assertEqual(experiment.report["profile"], "kernel-only")

    def test_derivative_preparation_checks_both_macro_modes_without_enabling_userspace(self):
        experiment = build.GeometryExperiment(self.root)
        sources = {"port": self.root / "port", "xnu": self.root / "xnu"}
        receipt = {"geometry_adaptation": {"selected_region_bytes": 7*1024**3}, "base_profile": "kernel-only"}
        with patch.object(build.geometry, "prepare", return_value=receipt) as prepare, \
                patch.object(experiment, "run") as run:
            self.assertEqual(experiment.prepare_sources(sources), receipt)
        prepare.assert_called_once_with(sources["port"], sources["xnu"], self.root / "prepared")
        self.assertEqual(run.call_count, 2)
        self.assertIn("-DARM64_BOARD_CONFIG_B2L=1", run.call_args_list[0].args[0])
        self.assertNotIn("-DARM64_BOARD_CONFIG_B2L=1", run.call_args_list[1].args[0])
        self.assertEqual(experiment.report["profile"], "kernel-only-ios27-geometry")
        self.assertEqual(experiment.report["kernel_build"], "NOT_RUN")
        self.assertFalse(experiment.report["phone_access"])

    def test_collector_selects_derivative_but_never_turns_a_failure_into_completion(self):
        def fail(experiment, preflight):
            raise build.base.ProbeError("fixture_preparation_failure")
        with patch.object(build.base.host, "collect", return_value={"metadata_checks_passed": True, "xcode": {}}), \
                patch.object(build.GeometryExperiment, "compile", fail):
            report = build.base.collect(self.root / "failure", build.GeometryExperiment)
        self.assertEqual(report["profile"], "kernel-only-ios27-geometry")
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(report["error"], "fixture_preparation_failure")
        self.assertEqual(report["kernel_build"], "NOT_RUN")

    def test_workflow_is_separate_public_free_and_without_binary_export(self):
        workflow = json.loads((ROOT / ".github/workflows/ios27-geometry-build.yml").read_text())
        self.assertEqual(workflow["on"], {"workflow_dispatch": {}})
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual(set(workflow["jobs"]), {"compile"})
        job = workflow["jobs"]["compile"]
        old = json.loads((ROOT / ".github/workflows/kernel-build-probe.yml").read_text())["jobs"]["compile"]
        self.assertEqual(job["if"], "github.event.repository.visibility == 'public'")
        self.assertEqual(job["runs-on"], "xcode-27")
        self.assertEqual(job["timeout-minutes"], 45)
        self.assertEqual(job["env"], old["env"])
        self.assertEqual(job["steps"][:2], old["steps"][:2])
        self.assertEqual(job["steps"][2]["run"],
                         "python3 scripts/ios27-geometry-build.py --output out/ios27-geometry-kernel-01")
        for unsafe in ("upload", "secrets.", "continue-on-error"):
            self.assertNotIn(unsafe, json.dumps(workflow))


if __name__ == "__main__":
    unittest.main()
