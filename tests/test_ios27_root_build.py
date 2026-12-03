import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_build", ROOT / "scripts/ios27-root-build.py")
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)


class RootBuildTests(unittest.TestCase):
    def test_wrong_host_does_not_create_output_or_compile_helper(self):
        with mock.patch.object(build.base.host, "collect", return_value={"metadata_checks_passed": False}), \
                mock.patch.object(build.diagnostic, "collect") as diagnostic:
            result = build.base.collect(ROOT / "out/not-created-root-build", build.RootExperiment)
        self.assertEqual(result["status"], "FAILED")
        diagnostic.assert_not_called()

    def test_diagnostic_failure_cannot_prepare_or_enable_the_new_profile(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as temporary, \
                mock.patch.object(build.diagnostic, "collect", return_value={"status": "FAILED"}), \
                mock.patch.object(build.parent.SpawnExperiment, "prepare_sources") as prepare:
            experiment = build.RootExperiment(Path(temporary))
            with self.assertRaisesRegex(build.base.ProbeError, "root_diagnostic_build_failed"):
                experiment.prepare_sources({})
        prepare.assert_not_called()

    def test_parent_source_and_all_native_controls_are_used_once_before_matching_helper_pins(self):
        diagnostic = {"status": "OWNED_IOS27_DIAGNOSTIC_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED",
                      "loading_contract": {"sha256": "ab"*32}}
        source = {"status": "PREPARED", "profile": build.parent.spawn.PROFILE}
        matched = {"root_bootstrap": {"readonly_hash_admission": True}}
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as temporary, \
                mock.patch.object(build.diagnostic, "collect", return_value=diagnostic), \
                mock.patch.object(build.parent.SpawnExperiment, "prepare_sources", return_value=source) as parent, \
                mock.patch.object(build.profile, "adapt_prepared", return_value=matched) as adapt:
            output = Path(temporary)
            experiment = build.RootExperiment(output)
            result = experiment.prepare_sources({"source": "fixture"})
            self.assertEqual(result, matched)
            parent.assert_called_once_with({"source": "fixture"})
            adapt.assert_called_once_with(output / "prepared", source,
                                          output / "diagnostic/b2l-ios27-runtime-diagnostic", "ab"*32)
            self.assertEqual(experiment.report["root_bootstrap"], matched["root_bootstrap"])
            self.assertEqual(experiment.report["profile"], build.profile.PROFILE)
            self.assertFalse(experiment.report["full_modern_policy_implemented"])


if __name__ == "__main__":
    unittest.main()
