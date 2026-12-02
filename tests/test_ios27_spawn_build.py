"""Verify guarded derivative orchestration, not a claimed native build."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spawn_build", ROOT / "scripts/ios27-spawn-build.py")
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)


class SpawnBuildTests(unittest.TestCase):
    def test_derivative_keeps_geometry_and_requires_fatal_sanitized_original_c_tests(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as directory:
            output = Path(directory)
            experiment = build.SpawnExperiment(output)
            receipt = {"geometry_adaptation": {"selected_region_bytes": 7 << 30},
                       "spawn_adaptation": {"full_modern_policy_implemented": False}}
            sources = {"port": output / "port", "xnu": output / "xnu"}
            before = dict(experiment.env)
            with patch.object(build.spawn, "prepare", return_value=receipt) as prepare, \
                    patch.object(experiment, "run") as run:
                self.assertEqual(experiment.prepare_sources(sources), receipt)
            prepare.assert_called_once_with(sources["port"], sources["xnu"], output / "prepared")
            self.assertEqual(run.call_count, 4)
            self.assertIn("-DARM64_BOARD_CONFIG_B2L=1", run.call_args_list[0].args[0])
            self.assertNotIn("-DARM64_BOARD_CONFIG_B2L=1", run.call_args_list[1].args[0])
            self.assertIn("-fsanitize=address,undefined", run.call_args_list[2].args[0])
            self.assertIn("-fno-sanitize-recover=all", run.call_args_list[2].args[0])
            self.assertEqual(run.call_args_list[3].args[1], "spawn_decoder_host_test")
            self.assertEqual(experiment.env, before)
            self.assertEqual(experiment.report["profile"], "kernel-only-ios27-spawn-guarded")
            self.assertEqual(experiment.report["spawn_decoder_host_test"]["leak_detection"], "NOT_RUN")
            self.assertEqual(experiment.report["kernel_build"], "NOT_RUN")
            self.assertFalse(experiment.report["phone_access"])

    def test_workflow_changes_only_fixed_derivative_command_and_name(self):
        expected = json.loads((ROOT / ".github/workflows/ios27-geometry-build.yml").read_text())
        expected["name"] = "Build guarded iOS 27 spawn derivative (no export)"
        expected["jobs"]["compile"]["steps"][2]["name"] = "Build guarded spawn subset and inspect the real derivative kernel"
        expected["jobs"]["compile"]["steps"][2]["run"] = (
            "python3 scripts/ios27-spawn-build.py --output out/ios27-spawn-kernel-01")
        actual = json.loads((ROOT / ".github/workflows/ios27-spawn-build.yml").read_text())
        self.assertEqual(actual, expected)

    def test_failed_native_c_test_stays_failed_and_restores_the_original_environment(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as directory:
            experiment = build.SpawnExperiment(Path(directory))
            before = dict(experiment.env)
            receipt = {"geometry_adaptation": {}, "spawn_adaptation": {}}
            def run(args, phase):
                if phase == "spawn_decoder_host_test":
                    raise build.base.ProbeError("spawn_decoder_host_test_failed")
            with patch.object(build.spawn, "prepare", return_value=receipt), \
                    patch.object(experiment, "run", side_effect=run):
                with self.assertRaisesRegex(build.base.ProbeError, "spawn_decoder_host_test_failed"):
                    experiment.prepare_sources({"port": Path(directory), "xnu": Path(directory)})
            self.assertEqual(experiment.env, before)
            self.assertEqual(experiment.report["kernel_build"], "NOT_RUN")
            self.assertNotIn("spawn_decoder_host_test", experiment.report)


if __name__ == "__main__":
    unittest.main()
