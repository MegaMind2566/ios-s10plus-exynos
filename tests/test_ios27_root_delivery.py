"""Producer boundary fixtures are not real kernels, helpers or cryptography."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_delivery", ROOT / "scripts/ios27-root-delivery.py")
delivery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(delivery)


class RootDeliveryTests(unittest.TestCase):
    def report(self):
        helper = {"bytes": 69200, "sha256": "ab"*32}
        return {
            "status": "COMPLETED", "kernel_build": "BUILT_LOADER_PARSE_CHECKED",
            "profile": delivery.build.profile.PROFILE, "baseline_inputs_unchanged": True,
            "source_revisions": {name: pin for name, (_, pin) in delivery.build.base.SOURCES.items()},
            "kernel_candidate": {"bytes": 4096, "sha256": "cd"*32},
            "diagnostic": {"status": "OWNED_IOS27_DIAGNOSTIC_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED",
                           "loading_contract": helper},
            "root_bootstrap": {"helper": helper, "cache_sha256": delivery.build.profile.CACHE_SHA256,
                               "job_sha256": delivery.build.profile.JOB_SHA256},
        }

    def test_only_completed_matched_profile_can_reach_encryption(self):
        work = ROOT / "out/producer-unit-fixture"
        report = self.report()
        with mock.patch.object(delivery.build.base, "kernel_output",
                               return_value=(work / "fixture", report["kernel_candidate"])), \
                mock.patch.object(delivery.build.profile, "helper_metadata",
                                  return_value=report["root_bootstrap"]["helper"]):
            selected = delivery.validated_candidates(work, report)
        self.assertEqual(selected[1], report["kernel_candidate"])
        self.assertEqual(selected[3], report["root_bootstrap"]["helper"])
        for field, value in (("profile", "kernel-only"), ("status", "FAILED"),
                             ("kernel_build", "MAKE_SUCCEEDED_INSPECTION_PENDING"),
                             ("baseline_inputs_unchanged", False)):
            changed = {**report, field: value}
            with self.subTest(field=field), mock.patch.object(delivery.build.base, "kernel_output") as locate:
                with self.assertRaises(delivery.build.base.ProbeError):
                    delivery.validated_candidates(work, changed)
                locate.assert_not_called()

    def test_mismatched_helper_or_cache_receipt_cannot_be_a_matched_pair(self):
        report = self.report()
        work = ROOT / "out/producer-unit-fixture"
        for bad in ("helper", "cache"):
            altered = self.report()
            if bad == "cache":
                altered["root_bootstrap"]["cache_sha256"] = "0"*64
            with self.subTest(bad=bad), \
                    mock.patch.object(delivery.build.base, "kernel_output",
                                      return_value=(work / "fixture", report["kernel_candidate"])), \
                    mock.patch.object(delivery.build.profile, "helper_metadata",
                                      return_value={"bytes": 99} if bad == "helper" else report["root_bootstrap"]["helper"]):
                with self.assertRaises(delivery.build.base.ProbeError):
                    delivery.validated_candidates(work, altered)

    def test_opt_in_delivery_requires_verified_linked_oids(self):
        report = self.report()
        work = ROOT / "out/producer-unit-fixture"
        for marker in (None, {"linked_oids_checked": False}):
            with self.subTest(marker=marker), \
                    mock.patch.object(delivery.build.base, "kernel_output") as locate:
                if marker is not None:
                    report["public_lockdown_state"] = marker
                with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_lockdown_variant_mismatch"):
                    delivery.validated_candidates(work, report, public_lockdown_state=True)
                locate.assert_not_called()

    def test_opt_in_delivery_rechecks_the_exact_installed_helper(self):
        work = ROOT / "out/producer-unit-fixture"
        report = self.report()
        report["public_lockdown_state"] = {"linked_oids_checked": True}
        helper = report["root_bootstrap"]["helper"]
        with mock.patch.object(delivery.build.base, "kernel_output",
                               return_value=(work / "fixture", report["kernel_candidate"])), \
                mock.patch.object(delivery.build.profile, "helper_metadata", return_value=helper):
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "installed_helper_identity_mismatch"):
                delivery.validated_candidates(work, report, public_lockdown_state=True)
            helper["sha256"] = "70dd6dd0f12140981f129b8be9b2a66df70de24dd91befdb915d0ed3f83a6c7e"
            self.assertEqual(delivery.validated_candidates(work, report, public_lockdown_state=True)[3], helper)
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_lockdown_variant_mismatch"):
                delivery.validated_candidates(work, report)

    def test_framebuffer_variant_requires_prior_lockdown_fix_and_exact_record_receipt(self):
        work = ROOT / "out/producer-unit-fixture"
        report = self.report()
        report["root_bootstrap"]["helper"]["sha256"] = delivery.build.INSTALLED_HELPER_SHA256
        expected = delivery.build.framebuffer_swap_identity()
        report["public_lockdown_state"] = {"linked_oids_checked": True}
        report["bearssl_source_url"] = "https://github.com/status-im/BearSSL.git"
        with mock.patch.object(delivery.build.base, "kernel_output") as locate:
            for record in (None, {**expected, "prepared_sha256": "0"*64}):
                if record is not None:
                    report["framebuffer_swap"] = record
                with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_framebuffer_variant_mismatch"):
                    delivery.validated_candidates(work, report, ios27_swap_record=True)
            report["framebuffer_swap"] = expected
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_framebuffer_variant_mismatch"):
                delivery.validated_candidates(work, report, public_lockdown_state=True)
            report["public_lockdown_state"]["linked_oids_checked"] = False
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_lockdown_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_swap_record=True)
            locate.assert_not_called()
        report["public_lockdown_state"]["linked_oids_checked"] = True
        with mock.patch.object(delivery.build.base, "kernel_output") as locate, \
                self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_bearssl_transport_mismatch"):
            delivery.validated_candidates(work, {**report, "bearssl_source_url": "https://www.bearssl.org/git/BearSSL"},
                                          ios27_swap_record=True)
        locate.assert_not_called()
        helper = report["root_bootstrap"]["helper"]
        with mock.patch.object(delivery.build.base, "kernel_output",
                               return_value=(work / "fixture", report["kernel_candidate"])), \
                mock.patch.object(delivery.build.profile, "helper_metadata", return_value=helper):
            self.assertEqual(delivery.validated_candidates(work, report, ios27_swap_record=True)[3], helper)

    def test_failed_build_never_reaches_either_encryption(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as temporary, \
                mock.patch.object(delivery.build.base.host, "collect", return_value={"metadata_checks_passed": True}), \
                mock.patch.object(delivery.old, "prepare_age", return_value=Path(temporary) / "age"), \
                mock.patch.object(delivery.old, "verify_recipient"), \
                mock.patch.object(delivery.build.base, "collect", return_value={"status": "FAILED"}), \
                mock.patch.object(delivery.old.transfer, "encrypt") as encrypt, \
                mock.patch.object(delivery.old.transfer, "run_age") as run:
            result = delivery.collect(Path(temporary) / "new", "age1pq1"+"q"*1952)
        self.assertEqual(result["status"], "BUILD_FAILED")
        encrypt.assert_not_called()
        run.assert_not_called()

    def test_hfs_variant_requires_exact_source_and_verified_linked_receipt(self):
        work = ROOT / "out/producer-unit-fixture"
        report = self.report()
        report["root_bootstrap"]["helper"]["sha256"] = delivery.build.INSTALLED_HELPER_SHA256
        report["public_lockdown_state"] = {"linked_oids_checked": True}
        report["framebuffer_swap"] = delivery.build.framebuffer_swap_identity()
        report["bearssl_source_url"] = delivery.build.FRAMEBUFFER_BEARSSL_MIRROR
        expected = delivery.build.hfs_attributes_identity(linked=True)
        helper = report["root_bootstrap"]["helper"]
        with mock.patch.object(delivery.build.base, "kernel_output",
                               return_value=(work / "fixture", report["kernel_candidate"])) as locate, \
                mock.patch.object(delivery.build.profile, "helper_metadata", return_value=helper):
            for record in (None, {**expected, "linked_startup_markers_checked": False},
                           {**expected, "prepared_files": {}}):
                if record is not None:
                    report["hfs_attributes"] = record
                with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_hfs_attributes_variant_mismatch"):
                    delivery.validated_candidates(work, report, ios27_hfs_attributes=True)
            report["hfs_attributes"] = expected
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_hfs_attributes_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_swap_record=True)
            locate.assert_not_called()
            self.assertEqual(delivery.validated_candidates(work, report, ios27_hfs_attributes=True)[3], helper)

    def test_software_edr_delivery_requires_the_exact_linked_variant_and_root_pin(self):
        work = ROOT / "out/producer-unit-fixture"
        report = self.report()
        helper = report["root_bootstrap"]["helper"]
        helper["sha256"] = delivery.build.INSTALLED_HELPER_SHA256
        report["public_lockdown_state"] = {"linked_oids_checked": True}
        report["framebuffer_swap"] = delivery.build.framebuffer_swap_identity()
        report["bearssl_source_url"] = delivery.build.FRAMEBUFFER_BEARSSL_MIRROR
        report["hfs_attributes"] = delivery.build.hfs_attributes_identity(linked=True)
        report["software_edr"] = delivery.build.software_edr_identity(linked=True)
        with mock.patch.object(delivery.build.base, "kernel_output",
                               return_value=(work / "fixture", report["kernel_candidate"])), \
                mock.patch.object(delivery.build.profile, "helper_metadata", return_value=helper):
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_helper_or_cache_receipt_mismatch"):
                delivery.validated_candidates(work, report, ios27_software_edr=True)
            report["root_bootstrap"]["cache_sha256"] = delivery.build.SOFTWARE_EDR_CACHE_SHA256
            self.assertEqual(delivery.validated_candidates(work, report, ios27_software_edr=True)[3], helper)
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_software_edr_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_hfs_attributes=True)
            report["software_edr"] = delivery.build.software_edr_identity()
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_software_edr_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_software_edr=True)

    def test_ufs_delivery_requires_opt_in_and_the_exact_cumulative_receipt(self):
        work = ROOT / "out/producer-unit-fixture"
        report = self.report()
        helper = report["root_bootstrap"]["helper"]
        helper["sha256"] = delivery.build.INSTALLED_HELPER_SHA256
        report["root_bootstrap"]["cache_sha256"] = delivery.build.SOFTWARE_EDR_CACHE_SHA256
        report.update(public_lockdown_state={"linked_oids_checked": True},
                      framebuffer_swap=delivery.build.framebuffer_swap_identity(),
                      bearssl_source_url=delivery.build.FRAMEBUFFER_BEARSSL_MIRROR,
                      hfs_attributes=delivery.build.hfs_attributes_identity(linked=True),
                      software_edr=delivery.build.software_edr_identity(linked=True))
        with mock.patch.object(delivery.build.base, "kernel_output",
                               return_value=(work / "fixture", report["kernel_candidate"])) as locate, \
                mock.patch.object(delivery.build.profile, "helper_metadata", return_value=helper):
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_ufs_read_sync_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_ufs_read_sync=True)
            expected = delivery.build.ufs_read_sync_identity()
            report["ufs_read_sync"] = {**expected, "prepared_sha256": "0"*64}
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_ufs_read_sync_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_ufs_read_sync=True)
            report["ufs_read_sync"] = expected
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_ufs_read_sync_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_software_edr=True)
            locate.assert_not_called()
            self.assertEqual(delivery.validated_candidates(work, report, ios27_ufs_read_sync=True)[3], helper)
            del report["software_edr"]
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_software_edr_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_ufs_read_sync=True)

    def test_brightness_scale_delivery_requires_the_dvfs_chain_and_linked_key(self):
        work = ROOT / "out/producer-unit-fixture"
        report = self.report()
        helper = report["root_bootstrap"]["helper"]
        helper["sha256"] = delivery.build.INSTALLED_HELPER_SHA256
        report["root_bootstrap"]["cache_sha256"] = delivery.build.SOFTWARE_EDR_CACHE_SHA256
        report.update(public_lockdown_state={"linked_oids_checked": True},
                      bearssl_source_url=delivery.build.FRAMEBUFFER_BEARSSL_MIRROR,
                      framebuffer_swap=delivery.build.framebuffer_swap_identity(),
                      hfs_attributes=delivery.build.hfs_attributes_identity(linked=True),
                      software_edr=delivery.build.software_edr_identity(linked=True),
                      ufs_read_sync=delivery.build.ufs_read_sync_identity(),
                      software_render=delivery.build.software_render_identity(linked=True),
                      dvfs=delivery.build.dvfs_identity(linked=True))
        with mock.patch.object(delivery.build.base, "kernel_output",
                               return_value=(work / "fixture", report["kernel_candidate"])) as locate, \
                mock.patch.object(delivery.build.profile, "helper_metadata", return_value=helper):
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_brightness_scale_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_brightness_scale=True)
            report["brightness_scale"] = delivery.build.brightness_scale_identity()
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_brightness_scale_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_brightness_scale=True)
            report["brightness_scale"] = delivery.build.brightness_scale_identity(linked=True)
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "incompatible_display_variants"):
                delivery.validated_candidates(work, report, ios27_brightness_scale=True, ios27_ui_inject=True)
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_brightness_scale_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_compositor_dvfs=True)
            locate.assert_not_called()
            self.assertEqual(delivery.validated_candidates(work, report, ios27_brightness_scale=True)[3], helper)
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_bgra_scanout_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_bgra_scanout=True)
            report["bgra_scanout"] = delivery.build.bgra_scanout_identity(linked=True)
            self.assertEqual(delivery.validated_candidates(work, report, ios27_bgra_scanout=True)[3], helper)
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_bgra_scanout_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_brightness_scale=True)
            with self.assertRaises(delivery.build.base.ProbeError):
                delivery.validated_candidates(work, report, ios27_native_edr_config=True)
            del report["software_edr"]
            report["native_edr_config"] = delivery.build.native_edr_config_identity(linked=True)
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_helper_or_cache_receipt_mismatch"):
                delivery.validated_candidates(work, report, ios27_native_edr_config=True)
            report["root_bootstrap"]["cache_sha256"] = delivery.build.profile.CACHE_SHA256
            self.assertEqual(delivery.validated_candidates(work, report, ios27_native_edr_config=True)[3], helper)
            with self.assertRaises(delivery.build.base.ProbeError):
                delivery.validated_candidates(work, report, ios27_bgra_scanout=True)
            report["software_edr"] = delivery.build.software_edr_identity(linked=True)
            with self.assertRaises(delivery.build.base.ProbeError):
                delivery.validated_candidates(work, report, ios27_native_edr_config=True)
            del report["native_edr_config"]
            report["root_bootstrap"]["cache_sha256"] = delivery.build.SOFTWARE_EDR_CACHE_SHA256
            del report["bgra_scanout"]
            del report["dvfs"]
            with self.assertRaisesRegex(delivery.build.base.ProbeError, "matched_compositor_dvfs_variant_mismatch"):
                delivery.validated_candidates(work, report, ios27_brightness_scale=True)

    def test_age_staging_error_remains_sanitized_nonzero_and_never_builds(self):
        output = io.StringIO()
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as temporary, \
                mock.patch.dict(delivery.os.environ, {"AGE_RECIPIENT": "age1pq1"+"q"*1952}), \
                mock.patch.object(delivery.build.base.host, "collect", return_value={"metadata_checks_passed": True}), \
                mock.patch.object(delivery.old, "prepare_age", side_effect=delivery.old.probe.ProbeError("stage_failed")), \
                mock.patch.object(delivery.build.base, "collect") as build, contextlib.redirect_stdout(output):
            status = delivery.main(["--output", str(Path(temporary) / "new")])
        self.assertEqual(status, 1)
        self.assertEqual(json.loads(output.getvalue())["error"], "matched_delivery_refused")
        build.assert_not_called()

    def test_workflow_uploads_only_the_owned_ciphertexts_on_existing_free_manual_route(self):
        workflow = json.loads((ROOT / ".github/workflows/ios27-root-delivery.yml").read_text())
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual(set(workflow["on"]), {"workflow_dispatch"})
        opt_in = workflow["on"]["workflow_dispatch"]["inputs"]["public_lockdown_state"]
        self.assertEqual(opt_in["type"], "boolean")
        self.assertFalse(opt_in["default"])
        framebuffer = workflow["on"]["workflow_dispatch"]["inputs"]["ios27_swap_record"]
        self.assertEqual(framebuffer["type"], "boolean")
        self.assertFalse(framebuffer["default"])
        hfs_attributes = workflow["on"]["workflow_dispatch"]["inputs"]["ios27_hfs_attributes"]
        self.assertEqual(hfs_attributes["type"], "boolean")
        self.assertFalse(hfs_attributes["default"])
        self.assertEqual(workflow["on"]["workflow_dispatch"]["inputs"]["ios27_software_edr"]["type"], "boolean")
        self.assertFalse(workflow["on"]["workflow_dispatch"]["inputs"]["ios27_software_edr"]["default"])
        ufs = workflow["on"]["workflow_dispatch"]["inputs"]["ios27_ufs_read_sync"]
        self.assertEqual(ufs["type"], "boolean")
        self.assertIs(ufs["default"], False)
        job = workflow["jobs"]["deliver"]
        scale = workflow["on"]["workflow_dispatch"]["inputs"]["ios27_brightness_scale"]
        self.assertEqual(scale["type"], "boolean")
        self.assertIs(scale["default"], False)
        self.assertTrue(any("inputs.ios27_brightness_scale && '--ios27-brightness-scale'" in step.get("run", "")
                            for step in job["steps"]))
        native_edr = workflow["on"]["workflow_dispatch"]["inputs"]["ios27_native_edr_config"]
        self.assertEqual(native_edr["type"], "boolean")
        self.assertIs(native_edr["default"], False)
        self.assertTrue(any("inputs.ios27_native_edr_config && '--ios27-native-edr-config'" in step.get("run", "")
                            for step in job["steps"]))
        self.assertTrue(any("inputs.ios27_ufs_read_sync && '--ios27-ufs-read-sync'" in step.get("run", "")
                            for step in job["steps"]))
        self.assertEqual(job["runs-on"], "xcode-27")
        self.assertIn("visibility == 'public'", job["if"])
        uploads = [step for step in job["steps"] if "upload-artifact@" in step.get("uses", "")]
        self.assertEqual(len(uploads), 1)
        # The kernel and diagnostic ciphertexts always; the owned UI-inject
        # payload ciphertext only exists for the ui-inject variant (it matches
        # nothing on other routes, so no extra or plaintext artifact leaves CI).
        self.assertEqual(uploads[0]["with"]["path"].splitlines(),
                         ["out/ios27-root-delivery-01/sealed/kernel.age",
                          "out/ios27-root-delivery-01/sealed/diagnostic.age",
                          "out/ios27-root-delivery-01/sealed/inject.age"])
        self.assertEqual(uploads[0]["with"]["retention-days"], 1)
        self.assertFalse(uploads[0]["with"]["overwrite"])
        self.assertNotIn("continue-on-error", json.dumps(workflow))
        self.assertNotIn("secrets.", json.dumps(workflow))


if __name__ == "__main__":
    unittest.main()
