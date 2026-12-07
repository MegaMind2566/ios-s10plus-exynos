import hashlib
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


class PublicLockdownTests(unittest.TestCase):
    source = b"/* fixture */\n\n__startup_func\nvoid\nlockdown_mode_init(void)\n{}\n"
    helper = {"bytes": 69200,
              "sha256": "70dd6dd0f12140981f129b8be9b2a66df70de24dd91befdb915d0ed3f83a6c7e"}

    def test_only_the_opt_in_build_adds_the_read_only_quad_to_prepared_xnu(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as temporary:
            output = Path(temporary)
            path = output / "prepared/xnu/bsd/kern/lockdown_mode.c"
            path.parent.mkdir(parents=True)
            path.write_bytes(self.source)
            receipt = {"status": "PREPARED", "profile": build.profile.PROFILE,
                       "patch_count": 59, "profile_files": {}, "root_bootstrap": {"helper": self.helper}}
            with mock.patch.object(build.RootExperiment, "prepare_sources", return_value=receipt), \
                    mock.patch.object(build, "LOCKDOWN_SOURCE_SHA256", hashlib.sha256(self.source).hexdigest()):
                result = build.PublicLockdownExperiment(output).prepare_sources({})
            prepared = path.read_bytes()
            board = b"#if defined(ARM64_BOARD_CONFIG_B2L)\n"
            start = prepared.index(board)
            end = prepared.index(b"#endif\n\n", start) + len(b"#endif\n\n")
            self.assertEqual(prepared[:start] + prepared[end:], self.source)
            leaf = prepared[start:end]
            self.assertIn(b"SYSCTL_PROC(_security_mac, OID_AUTO, lockdown_mode_state_public,", leaf)
            self.assertIn(b"CTLTYPE_QUAD | CTLFLAG_RD | CTLFLAG_LOCKED", leaf)
            self.assertIn(b'&lockdown_mode_state, 0, sysctl_handle_int2quad, "Q"', b" ".join(leaf.split()))
            self.assertNotIn(b"CTLFLAG_WR", leaf)
            self.assertEqual(result["profile"], build.profile.PROFILE)
            self.assertEqual(result["profile_files"]["bsd/kern/lockdown_mode.c"],
                             hashlib.sha256(prepared).hexdigest())

    def test_foreign_helper_in_opt_in_build_leaves_the_prepared_source_untouched(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as temporary:
            output = Path(temporary)
            path = output / "prepared/xnu/bsd/kern/lockdown_mode.c"
            path.parent.mkdir(parents=True)
            path.write_bytes(self.source)
            receipt = {"status": "PREPARED", "profile": build.profile.PROFILE, "patch_count": 59,
                       "root_bootstrap": {"helper": {**self.helper, "sha256": "ab"*32}}}
            with mock.patch.object(build.RootExperiment, "prepare_sources", return_value=receipt), \
                    self.assertRaisesRegex(build.base.ProbeError, "installed_helper_identity_mismatch"):
                build.PublicLockdownExperiment(output).prepare_sources({})
            self.assertEqual(path.read_bytes(), self.source)

    def test_changed_lockdown_source_is_refused(self):
        with self.assertRaisesRegex(build.profile.RootProfileError, "source_identity_mismatch"):
            build.transform_lockdown_mode(self.source)


class FramebufferSwapBuildTests(unittest.TestCase):
    source = (
        b"#define B2L_FB_SWAP_REC_SIZE          0x588\n"
        b"\t\tuint8_t rec[B2L_FB_SWAP_REC_SIZE];\n"
        b"\t\tif (args->structureInputDescriptor != NULL ||\n"
        b"\t\t    args->structureInput == NULL || args->structureInputSize != B2L_FB_SWAP_REC_SIZE) {\n"
    )

    def test_selects_the_new_profile_only_when_explicitly_requested(self):
        self.assertIs(build.experiment_for(), build.RootExperiment)
        self.assertIs(build.experiment_for(public_lockdown_state=True), build.PublicLockdownExperiment)
        self.assertIs(build.experiment_for(ios27_swap_record=True), build.FramebufferSwapExperiment)
        self.assertTrue(issubclass(build.FramebufferSwapExperiment, build.PublicLockdownExperiment))

    def test_only_the_framebuffer_variant_fetches_the_same_bearssl_pin_from_the_mirror(self):
        official_url, revision = build.base.SOURCES["bearssl"]
        mirror_url = "https://github.com/status-im/BearSSL.git"
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as temporary, \
                mock.patch.object(build.base.Experiment, "run") as git, \
                mock.patch.object(build.base.prep, "validate_repo") as validate:
            output = Path(temporary).resolve()
            build.PublicLockdownExperiment(output / "lockdown").checkout("bearssl")
            variant = build.FramebufferSwapExperiment(output / "framebuffer")
            bearssl = variant.checkout("bearssl")
            variant.checkout("hfs")
        fetches = [call.args[0][-2:] for call in git.call_args_list if call.args[1].endswith("_fetch")]
        self.assertEqual(fetches, [[official_url, revision], [mirror_url, revision], list(build.base.SOURCES["hfs"])])
        self.assertIn(mock.call(bearssl, revision), validate.call_args_list)
        self.assertEqual(variant.report["bearssl_source_url"], mirror_url)

    def test_prepared_24b119_adapter_stays_bound_to_the_host_checked_bytes(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as temporary:
            output = Path(temporary).resolve()
            source = output / "prepared" / "xnu" / build.FRAMEBUFFER_SWAP_PATH
            source.parent.mkdir(parents=True)
            source.write_bytes(self.source)
            receipt = {"status": "PREPARED", "profile_files": {}, "patch_count": 59}
            with mock.patch.object(build, "FRAMEBUFFER_SWAP_ORIGINAL_SHA256",
                                   hashlib.sha256(self.source).hexdigest()):
                expected = build.transform_framebuffer_swap(self.source)
                self.assertIn(b"#define B2L_FB_SWAP_REC_SIZE          0x588", expected)
                self.assertIn(b"#define B2L_FB_IOS27_SWAP_REC_SIZE    0x6e0", expected)
                self.assertIn(b"args->structureOutputDescriptorSize != 0", expected)
                experiment = build.FramebufferSwapExperiment(output)
                with mock.patch.object(build.PublicLockdownExperiment, "prepare_sources", return_value=receipt), \
                        self.assertRaisesRegex(build.base.ProbeError, "framebuffer_swap_host_identity_mismatch"):
                    experiment.prepare_sources({})
                self.assertEqual(source.read_bytes(), self.source)
                digest = hashlib.sha256(expected).hexdigest()
                with mock.patch.object(build, "FRAMEBUFFER_SWAP_ADAPTED_SHA256", digest), \
                        mock.patch.object(build.PublicLockdownExperiment, "prepare_sources", return_value=receipt) as parent:
                    accepted = experiment.prepare_sources({})
                parent.assert_called_once_with({})
            self.assertEqual(source.read_bytes(), expected)
            self.assertEqual(accepted["profile_files"][build.FRAMEBUFFER_SWAP_PATH], digest)
            self.assertEqual(accepted["framebuffer_swap"], experiment.report["framebuffer_swap"])
            self.assertEqual(accepted["patch_count"], 59)

    def test_changed_framebuffer_source_is_refused(self):
        with self.assertRaisesRegex(build.profile.RootProfileError, "source_identity_mismatch"):
            build.transform_framebuffer_swap(self.source)


class BrightnessScaleBuildTests(unittest.TestCase):
    source = (b'\tsetProperty("external", false);\n'
              b'\tsetProperty("DisplayPipePlaneBaseAlignment", 64ULL, 32);\n'
              b'\tregisterService();\n')

    def test_publishes_only_the_numeric_unity_scale_before_registration(self):
        digest = hashlib.sha256(self.source).hexdigest()
        with mock.patch.object(build, "SOFTWARE_RENDER_PREPARED_SHA256", digest):
            output = build.transform_brightness_scale(self.source)
            self.assertEqual(output, self.source.replace(
                b'\tregisterService();', b'\tsetProperty("Brightness_Scale", 65536ULL, 32);\n\tregisterService();'))
            with self.assertRaisesRegex(build.profile.RootProfileError, "source_identity_mismatch"):
                build.transform_brightness_scale(output)

    def test_variant_is_independent_of_the_other_dvfs_derivative(self):
        variant = build.experiment_for(ios27_brightness_scale=True)
        self.assertIs(variant, build.BrightnessScaleExperiment)
        self.assertIs(variant.__base__, build.CompositorDvfsExperiment)
        self.assertIs(build.experiment_for(ios27_compositor_dvfs=True), build.CompositorDvfsExperiment)
        with self.assertRaises(build.base.ProbeError):
            build.experiment_for(ios27_brightness_scale=True, ios27_ui_inject=True)

    def test_prepare_pins_and_rereads_the_revised_framebuffer(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as tmp:
            output = Path(tmp).resolve()
            source = output / "prepared/xnu" / build.FRAMEBUFFER_SWAP_PATH
            source.parent.mkdir(parents=True)
            source.write_bytes(self.source)
            experiment = build.BrightnessScaleExperiment(output)
            receipt = {"status": "PREPARED", "profile_files": {}, "dvfs": build.dvfs_identity()}
            with mock.patch.object(build.CompositorDvfsExperiment, "prepare_sources", return_value=receipt):
                with self.assertRaisesRegex(build.base.ProbeError, "source_identity_mismatch"):
                    experiment.prepare_sources({})
                self.assertEqual(source.read_bytes(), self.source)
                self.assertNotIn("brightness_scale", receipt)
                with mock.patch.object(build, "SOFTWARE_RENDER_PREPARED_SHA256",
                                       hashlib.sha256(self.source).hexdigest()):
                    expected = build.transform_brightness_scale(self.source)
                    digest = hashlib.sha256(expected).hexdigest()
                    with self.assertRaisesRegex(build.base.ProbeError, "identity_mismatch"):
                        experiment.prepare_sources({})
                    self.assertEqual(source.read_bytes(), self.source)
                    with mock.patch.object(build, "BRIGHTNESS_SCALE_PREPARED_SHA256", digest):
                        result = experiment.prepare_sources({})
            self.assertEqual(source.read_bytes(), expected)
            self.assertEqual(result["profile_files"][build.FRAMEBUFFER_SWAP_PATH], digest)
            self.assertEqual(result["brightness_scale"], experiment.report["brightness_scale"])
            self.assertFalse(result["brightness_scale"]["linked_key_checked"])
            self.assertEqual(result["dvfs"], build.dvfs_identity())

    def test_linked_key_must_match_the_whole_property_name(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as tmp, \
                mock.patch.object(build.CompositorDvfsExperiment, "compile"):
            output = Path(tmp)
            experiment = build.BrightnessScaleExperiment(output)
            experiment.report["kernel_candidate"] = {"path": "kernel"}
            kernel = output / "kernel"
            kernel.write_bytes(b"\0Brightness_Scale_old\0OldBrightness_Scale\0")
            with self.assertRaisesRegex(build.base.ProbeError, "brightness_scale_linked_key_missing"):
                experiment.compile({})
            self.assertNotEqual(experiment.report["kernel_build"], "BUILT_LOADER_PARSE_CHECKED")
            kernel.write_bytes(b"\0Brightness_Scale\0")
            experiment.compile({})
            self.assertEqual(experiment.report["brightness_scale"], build.brightness_scale_identity(linked=True))


class BgraScanoutBuildTests(unittest.TestCase):
    def test_native_edr_config_keeps_the_backboardd_cache_and_the_bgra_driver(self):
        variant = build.experiment_for(ios27_native_edr_config=True)
        self.assertTrue(issubclass(variant, build.BgraScanoutExperiment))
        for conflict in ("ios27_software_edr", "ios27_ui_inject"):
            with self.subTest(conflict=conflict), self.assertRaisesRegex(build.base.ProbeError, "incompatible_display_variants"):
                build.experiment_for(ios27_native_edr_config=True, **{conflict: True})
        original = build.profile.pin_header(build.INSTALLED_HELPER_BYTES, build.INSTALLED_HELPER_SHA256)
        expected = build.native_edr_config_identity()
        self.assertEqual(expected["cache_sha256"], build.profile.CACHE_SHA256)
        self.assertEqual(expected["prepared_files"], {
            **build.SOFTWARE_EDR_PREPARED_SHA256, build.BOOTSTRAP_PIN_HEADER: hashlib.sha256(original.encode()).hexdigest()
        })
        self.assertEqual(build.software_edr_identity()["cache_sha256"], build.SOFTWARE_EDR_CACHE_SHA256)

    def test_native_edr_link_requires_only_its_pin_and_both_spawn_markers(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as tmp, \
                mock.patch.object(build.HfsAttributesExperiment, "compile"):
            output = Path(tmp)
            experiment = build.experiment_for(ios27_native_edr_config=True)(output)
            experiment.report["kernel_candidate"] = {"path": "kernel"}
            kernel = output / "kernel"
            original = bytes.fromhex(build.profile.CACHE_SHA256)
            alternate = bytes.fromhex(build.SOFTWARE_EDR_CACHE_SHA256)
            entry = b"B2L IOS27 SPAWN: phase=entry "
            returned = b"B2L IOS27 SPAWN: phase=return "
            for wrong in (alternate + entry + returned, original + alternate + entry + returned,
                          original + entry, original + returned):
                kernel.write_bytes(wrong)
                with self.assertRaisesRegex(build.base.ProbeError, "cache_pin_or_spawn_markers_refused"):
                    build.SoftwareEdrExperiment.compile(experiment, {})
            kernel.write_bytes(original + entry + returned)
            build.SoftwareEdrExperiment.compile(experiment, {})
            self.assertEqual(experiment.report["native_edr_config"], build.native_edr_config_identity(linked=True))
            self.assertNotIn("software_edr", experiment.report)

    def test_driver_only_registers_with_the_three_unsupported_capabilities_disabled(self):
        source = b'\tfLock = IOLockAlloc();\n\tregisterService();\n'
        with mock.patch.object(build, "BRIGHTNESS_SCALE_PREPARED_SHA256", hashlib.sha256(source).hexdigest()):
            result = build.transform_bgra_scanout(source)
            for key in ("IOMFBBlendDisabledKey", "IOMFBYUVPackedUnSupported", "IOMFBYUV420UnSupported"):
                self.assertIn(f'!setProperty("{key}", true)'.encode(), result.split(b"return false;")[0])
            self.assertTrue(result.endswith(source))
            with self.assertRaises(build.profile.RootProfileError):
                build.transform_bgra_scanout(result)

    def test_linked_bgra_profile_inherits_scale_and_requires_each_exact_key(self):
        variant = build.experiment_for(ios27_bgra_scanout=True)
        self.assertTrue(issubclass(variant, build.BrightnessScaleExperiment))
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as tmp, \
                mock.patch.object(build.BrightnessScaleExperiment, "compile"):
            output = Path(tmp)
            experiment = variant(output)
            experiment.report["kernel_candidate"] = {"path": "kernel"}
            kernel = output / "kernel"
            keys = [b"IOMFBBlendDisabledKey", b"IOMFBYUVPackedUnSupported", b"IOMFBYUV420UnSupported"]
            for key in keys:
                kernel.write_bytes(b"\0" + b"\0".join(k if k != key else k + b"X" for k in keys) + b"\0")
                with self.assertRaisesRegex(build.base.ProbeError, "bgra_scanout_linked_key_missing"):
                    experiment.compile({})
            kernel.write_bytes(b"\0" + b"\0".join(keys) + b"\0")
            experiment.compile({})
            self.assertEqual(experiment.report["bgra_scanout"], build.bgra_scanout_identity(linked=True))


class HfsAttributesBuildTests(unittest.TestCase):
    def test_explicit_hfs_variant_inherits_the_verified_framebuffer_variant(self):
        experiment = build.experiment_for(ios27_hfs_attributes=True)
        self.assertIs(experiment, build.HfsAttributesExperiment)
        self.assertTrue(issubclass(experiment, build.FramebufferSwapExperiment))
        self.assertIs(build.experiment_for(ios27_swap_record=True), build.FramebufferSwapExperiment)

    def test_hfs_volume_advertises_only_the_two_existing_extended_attributes(self):
        relative = "bsd/vfs/vfs_attrlist.c"
        source = b"\t\tvs.f_attributes.validattr.commonattr |= VFS_DFLT_ATTR_CMN;\n"
        _, edits = build.HFS_ATTRIBUTE_EDITS[relative]
        with mock.patch.dict(build.HFS_ATTRIBUTE_EDITS,
                             {relative: (hashlib.sha256(source).hexdigest(), edits)}):
            output = build.transform_hfs_attribute_source(relative, source)
        addition = output.removeprefix(source)
        self.assertTrue(output.startswith(source))
        self.assertIn(b"FSOPT_ATTR_CMN_EXTENDED", addition)
        self.assertIn(b"MNT_ROOTFS", addition)
        self.assertIn(b'f_fstypename, "hfs"', addition)
        self.assertIn(b"validattr.forkattr |= ATTR_CMNEXT_REALDEVID | ATTR_CMNEXT_LINKID", addition)
        self.assertNotIn(b"nativeattr", addition)
        self.assertNotIn(b"ATTR_CMNEXT_CLONEID", addition)
        with self.assertRaisesRegex(build.profile.RootProfileError, "source_identity_mismatch"):
            build.transform_hfs_attribute_source(relative, source)


class SoftwareEdrBuildTests(unittest.TestCase):
    def test_selects_an_explicit_derivative_of_hfs_attributes(self):
        variant = build.experiment_for(ios27_software_edr=True)
        self.assertIs(variant, build.SoftwareEdrExperiment)
        self.assertTrue(issubclass(variant, build.HfsAttributesExperiment))
        self.assertIs(build.experiment_for(ios27_hfs_attributes=True), build.HfsAttributesExperiment)
        self.assertNotEqual(build.SOFTWARE_EDR_CACHE_SHA256, build.profile.CACHE_SHA256)

    def test_cache_pin_edit_replaces_only_the_digest_and_refuses_a_second_input(self):
        path = "bsd/kern/b2l-ios27-bootstrap-pins.h"
        original = build.profile.pin_header(build.INSTALLED_HELPER_BYTES, build.INSTALLED_HELPER_SHA256)
        expected = original.replace(build.profile.digest_array(build.profile.CACHE_SHA256),
                                    build.profile.digest_array(build.SOFTWARE_EDR_CACHE_SHA256))
        self.assertEqual(build.transform_software_edr_source(path, original.encode()), expected.encode())
        with self.assertRaisesRegex(build.profile.RootProfileError, "source_identity_mismatch"):
            build.transform_software_edr_source(path, expected.encode())


class UfsReadSyncBuildTests(unittest.TestCase):
    def test_selects_the_cumulative_variant_only_on_request(self):
        variant = build.experiment_for(ios27_ufs_read_sync=True)
        self.assertIs(variant, build.UfsReadSyncExperiment)
        self.assertTrue(issubclass(variant, build.SoftwareEdrExperiment))
        self.assertIs(build.experiment_for(ios27_software_edr=True), build.SoftwareEdrExperiment)

    def test_software_render_variant_layers_on_the_full_chain_without_a_metal_plugin(self):
        variant = build.experiment_for(ios27_software_render=True)
        self.assertIs(variant, build.SoftwareRenderExperiment)
        self.assertTrue(issubclass(variant, build.UfsReadSyncExperiment))
        identity = build.software_render_identity(linked=True)
        self.assertEqual(identity["accelerator_service"], "sgx")
        self.assertFalse(identity["metal_plugin_advertised"])
        self.assertTrue(identity["linked_marker_checked"])
        self.assertEqual(identity["prepared_sha256"], build.SOFTWARE_RENDER_PREPARED_SHA256)
        self.assertNotEqual(build.SOFTWARE_RENDER_PREPARED_SHA256, build.SOFTWARE_RENDER_INPUT_SHA256)
        # The published stand-in names no Metal or OpenGL ES driver.
        self.assertNotIn("MetalPluginName", build.SOFTWARE_RENDER_PUBLISH)
        self.assertIn("OSTypeAlloc(IOAcceleratorES)", build.SOFTWARE_RENDER_PUBLISH)
        self.assertRaises(build.profile.RootProfileError,
                          build.transform_software_render, b"not the pinned framebuffer source")

    def test_compositor_dvfs_variant_pins_the_exynos9820_clusters_on_the_render_chain(self):
        variant = build.experiment_for(ios27_compositor_dvfs=True)
        self.assertIs(variant, build.CompositorDvfsExperiment)
        self.assertTrue(issubclass(variant, build.SoftwareRenderExperiment))
        identity = build.dvfs_identity(linked=True)
        self.assertEqual(identity["driver"], "exynos9820_acpm_dvfs")
        self.assertEqual(identity["channel"], 5)
        self.assertEqual(identity["domains"], {"cl0": 1950000, "cl1": 2400000, "cl2": 2080000})
        self.assertTrue(identity["linked_marker_checked"])
        self.assertEqual(identity["prepared_sha256"], build.DVFS_PREPARED_SHA256)
        self.assertNotEqual(build.DVFS_PREPARED_SHA256, build.DVFS_INPUT_SHA256)
        self.assertIn(build.DVFS_MARKER, build.DVFS_BLOCK.encode())
        # The driver maps the ACPM blocks, asks the top OPP of each cluster, and
        # only spins through a bounded microsecond delay (never a sleep/block).
        self.assertIn("ml_io_map(B2L_ACPM_INTR_PHYS", build.DVFS_BLOCK)
        self.assertIn("b2l_acpm_set_rate(2, 1950000)", build.DVFS_BLOCK)
        self.assertIn("b2l_acpm_set_rate(3, 2400000)", build.DVFS_BLOCK)
        self.assertIn("b2l_acpm_set_rate(4, 2080000)", build.DVFS_BLOCK)
        self.assertIn("IODelay(10)", build.DVFS_BLOCK)
        # The one-time call runs after SMP bring-up, before the thread exits.
        self.assertIn("b2l_dvfs_pin_max();\n    thread_terminate(current_thread());",
                      build.DVFS_CALL_REPLACEMENT)
        self.assertRaises(build.profile.RootProfileError,
                          build.transform_dvfs, b"not the pinned B2LCPU source")

    def test_ui_inject_variant_inserts_backboardd_library_on_the_dvfs_chain(self):
        variant = build.experiment_for(ios27_ui_inject=True)
        self.assertIs(variant, build.UIInjectExperiment)
        self.assertTrue(issubclass(variant, build.CompositorDvfsExperiment))
        identity = build.exec_inject_identity(linked=True)
        self.assertEqual(identity["mechanism"], "exec_extract_strings_dyld_insert")
        self.assertEqual(identity["boot_arg"], "b2l_inject")
        self.assertEqual(identity["target"], "/usr/libexec/backboardd")
        self.assertEqual(identity["dylib"], build.EXEC_INJECT_DYLIB_PATH)
        self.assertTrue(identity["linked_marker_checked"])
        self.assertEqual(identity["prepared_sha256"], build.EXEC_INJECT_PREPARED_SHA256)
        self.assertNotEqual(build.EXEC_INJECT_PREPARED_SHA256, build.EXEC_INJECT_INPUT_SHA256)
        self.assertIn(build.EXEC_INJECT_MARKER, build.EXEC_INJECT_FUNC.encode())
        # The hook is gated to backboardd and the boot-arg, and only adds the
        # insert variable once, reusing the port's own checked env-string copier.
        self.assertIn('PE_parse_boot_argn("b2l_inject"', build.EXEC_INJECT_FUNC)
        self.assertIn('strcmp(path, "/usr/libexec/backboardd")', build.EXEC_INJECT_FUNC)
        self.assertIn("DYLD_INSERT_LIBRARIES=/usr/local/libexec/libb2l-inject.dylib", build.EXEC_INJECT_FUNC)
        self.assertIn("exec_add_user_string(imgp, CAST_USER_ADDR_T(setting)", build.EXEC_INJECT_FUNC)
        # It is called right after the port's graphics-diag hook in kern_exec.c.
        self.assertIn("b2l_exec_graphics_diag(imgp, new_ptr_size);", build.EXEC_INJECT_CALL_REPLACEMENT)
        self.assertIn("b2l_exec_inject(imgp, new_ptr_size);", build.EXEC_INJECT_CALL_REPLACEMENT)
        self.assertRaises(build.profile.RootProfileError,
                          build.transform_exec_inject, b"not the software-edr-prepared kern_exec.c")

    def test_prepared_receipt_requires_verified_transport_bytes(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as temporary:
            output = Path(temporary).resolve()
            name = "bsd/dev/b2l_ufs_transport.c"
            source = output / "prepared/xnu" / name
            source.parent.mkdir(parents=True)
            source.write_bytes(b"synthetic transport")
            receipt = {"status": "PREPARED", "profile_files": {}, "patch_count": 59}
            experiment = build.UfsReadSyncExperiment(output)
            with mock.patch.object(build.SoftwareEdrExperiment, "prepare_sources", return_value=receipt):
                with self.assertRaisesRegex(build.base.ProbeError, "unexpected UFS transport source"):
                    experiment.prepare_sources({})
                self.assertEqual(source.read_bytes(), b"synthetic transport")
                self.assertNotIn("ufs_read_sync", experiment.report)
                candidate = b"synthetic transformed transport"
                with mock.patch.object(build.ufs, "adapt", return_value=candidate), \
                        mock.patch.object(build.ufs, "PREPARED_SHA256", hashlib.sha256(candidate).hexdigest()):
                    prepared = experiment.prepare_sources({})
                self.assertEqual(source.read_bytes(), candidate)
                self.assertEqual(prepared["profile_files"][name], hashlib.sha256(candidate).hexdigest())
                self.assertEqual(prepared["ufs_read_sync"], experiment.report["ufs_read_sync"])
                self.assertEqual(prepared["status"], "PREPARED")
                self.assertEqual(prepared["patch_count"], 59)


if __name__ == "__main__":
    unittest.main()
