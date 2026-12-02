"""Original compiler-runtime fixtures; no usable Apple archive is included."""

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_runtime_archive import thin_archive


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("runtime_inventory", ROOT / "scripts/runtime-inventory.py")
runtime = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runtime)


class RuntimeInventoryTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/runtime-unit-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root / "lib/darwin/libclang_rt.cc_kext_ios.a"
        self.archive.parent.mkdir(parents=True)
        self.archive.write_bytes(thin_archive())
        self.symbols = (
            b"___llvm_profile_get_size_for_buffer\n"
            b"___llvm_profile_write_buffer\n"
            b"___llvm_profile_get_size_for_buffer_internal\n"
            b"___llvm_profile_write_buffer_internal\n"
        )

    def native(self, args, phase):
        if args[:2] == ["/usr/bin/lipo", "-archs"]:
            return b"x86_64 arm64 arm64e\n"
        self.assertEqual(args[:6], ["/usr/bin/nm", "-arch", "arm64", "-g", "-U", "-j"])
        return self.symbols

    def test_real_runtime_names_and_required_generic_arm64_profile_symbols(self):
        other = self.archive.with_name("libclang_rt.cc_kext.a")
        other.write_bytes(self.archive.read_bytes())
        self.archive.with_name("libcc_kext.a").write_bytes(b"unrelated fixture")
        self.archive.with_name("libclang_rt.cc_kext_watchos.a").write_bytes(b"unselected fixture")
        with patch.object(runtime.kdk, "run", side_effect=self.native):
            report = runtime.inventory(self.root)
        self.assertTrue(report["generic_arm64_profile_symbols_found"])
        self.assertEqual(len(report["libraries"]), 2)
        self.assertEqual(report["libraries"][1]["path"], "lib/darwin/libclang_rt.cc_kext_ios.a")
        self.assertTrue(all(report["libraries"][1]["required_symbols"].values()))
        self.assertEqual(len(report["libraries"][1]["sha256"]), 64)
        self.assertEqual(report["libraries"][1]["member_headers"]["object_count"], 7)
        self.assertTrue(report["generic_arm64_member_headers_verified"])

    def test_native_architecture_label_cannot_override_actual_arm64e_member_bytes(self):
        self.archive.write_bytes(thin_archive(subtype=2))
        with patch.object(runtime.kdk, "run", side_effect=self.native) as native:
            with self.assertRaisesRegex(runtime.kdk.InspectionError, "not_generic_arm64_object"):
                runtime.inventory(self.root)
        self.assertEqual(native.call_count, 1)

    def test_arm64e_is_not_generic_arm64_and_does_not_run_nm(self):
        with patch.object(runtime.kdk, "run", return_value=b"arm64e\n") as native:
            report = runtime.inventory(self.root)
        self.assertFalse(report["generic_arm64_profile_symbols_found"])
        self.assertEqual(native.call_count, 1)
        self.assertNotIn("required_symbols", report["libraries"][0])

    def test_historical_darwin_slices_do_not_disqualify_real_arm64(self):
        def native(args, phase):
            if phase == "runtime_lipo":
                return b"i386 x86_64 x86_64h armv7 armv7s armv7k arm64 arm64e arm64_32\n"
            return self.native(args, phase)

        with patch.object(runtime.kdk, "run", side_effect=native):
            report = runtime.inventory(self.root)
        self.assertTrue(report["generic_arm64_profile_symbols_found"])
        self.assertTrue(all(report["libraries"][0]["required_symbols"].values()))

    def test_incomplete_or_undefined_symbols_never_close_the_input(self):
        self.symbols = self.symbols.replace(b"___llvm_profile_write_buffer\n", b"")
        with patch.object(runtime.kdk, "run", side_effect=self.native):
            report = runtime.inventory(self.root)
        self.assertFalse(report["generic_arm64_profile_symbols_found"])
        self.assertFalse(report["libraries"][0]["required_symbols"]["__llvm_profile_write_buffer"])

    def test_empty_runtime_directory_is_an_observation_not_a_provider(self):
        self.archive.unlink()
        with patch.object(runtime.kdk, "run") as native:
            report = runtime.inventory(self.root)
        native.assert_not_called()
        self.assertEqual(report["libraries"], [])
        self.assertFalse(report["generic_arm64_profile_symbols_found"])

    def test_unknown_or_duplicate_architectures_fail_closed(self):
        for arches in (b"arm64 PRIVATE\n", b"arm64 arm64\n", b""):
            with self.subTest(arches=arches):
                with patch.object(runtime.kdk, "run", return_value=arches):
                    with self.assertRaisesRegex(runtime.kdk.InspectionError, "invalid_architectures"):
                        runtime.inventory(self.root)

    def test_invalid_architecture_cli_keeps_only_allowlisted_diagnostic_categories(self):
        output = io.StringIO()
        with patch.object(runtime.kdk, "run", return_value=b"arm64 PRIVATE/private-host\n"):
            with contextlib.redirect_stdout(output):
                try:
                    runtime.inventory(self.root)
                except runtime.kdk.InspectionError as error:
                    with patch.object(runtime, "collect", side_effect=error):
                        self.assertEqual(runtime.main(), 1)
        report = json.loads(output.getvalue())
        self.assertEqual(report["error"], "invalid_architectures")
        self.assertEqual(report["observation"]["architecture_tokens"], ["arm64", "UNRECOGNIZED"])
        self.assertEqual(report["observation"]["architecture_token_count"], 2)
        self.assertNotIn("PRIVATE", output.getvalue())

    def test_nonarchive_bytes_are_rejected_before_native_commands(self):
        self.archive.write_bytes(b"not an archive")
        with patch.object(runtime.kdk, "run") as native:
            with self.assertRaisesRegex(runtime.kdk.InspectionError, "invalid_runtime_archive"):
                runtime.inventory(self.root)
        native.assert_not_called()

    def test_escaped_archive_is_rejected(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / self.archive.name).write_bytes(self.archive.read_bytes())
        resource = self.root / "resource"
        (resource / "lib").mkdir(parents=True)
        link = resource / "lib/darwin"
        if os.name == "nt":
            # Directory junctions exercise real resolution without symlink privileges.
            subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(link), str(outside)],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10,
            )
        else:
            link.symlink_to(outside, target_is_directory=True)
        with patch.object(runtime.kdk, "run") as native:
            with self.assertRaisesRegex(runtime.kdk.InspectionError, "invalid_runtime_archive"):
                runtime.inventory(resource)
        native.assert_not_called()

    def test_native_symbol_command_failure_is_not_a_successful_inventory(self):
        def native(args, phase):
            if phase == "runtime_lipo":
                return b"arm64\n"
            raise runtime.kdk.InspectionError("runtime_nm_failed")

        with patch.object(runtime.kdk, "run", side_effect=native):
            with self.assertRaisesRegex(runtime.kdk.InspectionError, "runtime_nm_failed"):
                runtime.inventory(self.root)

    def test_resource_directory_must_be_inside_the_selected_toolchain(self):
        developer = self.root / "Developer"
        expected = developer / "Toolchains/XcodeDefault.xctoolchain/usr/lib/clang/18"
        expected.mkdir(parents=True)
        self.assertEqual(runtime.resource_root(str(expected).encode(), developer), expected.resolve())
        for raw in (b"relative/18", str(self.root).encode(), b"/PRIVATE/path\n/another/path"):
            with self.subTest(raw=raw):
                with self.assertRaisesRegex(runtime.kdk.InspectionError, "invalid_resource_root"):
                    runtime.resource_root(raw, developer)

    def test_host_preflight_failure_stops_before_toolchain_commands(self):
        with patch.object(runtime.host, "collect", return_value={"metadata_checks_passed": False}):
            with patch.object(runtime.kdk, "run") as native:
                report = runtime.collect()
        native.assert_not_called()
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(report["build_clearance"], "BLOCKED")
        self.assertFalse(report["phone_access"])

    def test_successful_collection_still_never_grants_build_or_licence_clearance(self):
        developer = self.root / "Developer"
        resource = developer / "Toolchains/XcodeDefault.xctoolchain/usr/lib/clang/18"
        resource.mkdir(parents=True)
        preflight = {"metadata_checks_passed": True, "xcode": {"version": "27.1"},
                     "apple_clang_version": "18.0.0"}
        with patch.object(runtime.host, "DEVELOPER_DIR", str(developer)):
            with patch.object(runtime.host, "collect", return_value=preflight):
                with patch.object(runtime.kdk, "run", return_value=str(resource).encode()) as native:
                    report = runtime.collect()
        self.assertEqual(native.call_args.args[0], ["/usr/bin/xcrun", "clang", "--print-resource-dir"])
        self.assertEqual(report["status"], "INSPECTED")
        self.assertEqual(report["kernel_build"], "NOT_RUN")
        self.assertEqual(report["build_clearance"], "BLOCKED")
        self.assertFalse(report["licence_clearance"])
        self.assertFalse(report["archive_staged"])
        self.assertNotIn(str(developer), json.dumps(report))

    def test_cli_errors_never_echo_native_diagnostics_or_local_paths(self):
        for error in (OSError("PRIVATE user/path"), UnicodeError("PRIVATE"), ValueError("PRIVATE")):
            output = io.StringIO()
            with patch.object(runtime, "collect", side_effect=error):
                with contextlib.redirect_stdout(output):
                    self.assertEqual(runtime.main(), 1)
            self.assertEqual(json.loads(output.getvalue())["error"], "runtime_inventory_io_error")
            self.assertNotIn("PRIVATE", output.getvalue())

    def test_manual_workflow_keeps_the_historical_metadata_only_boundary(self):
        expected = json.loads((ROOT / ".github/workflows/macos-preflight.yml").read_text())
        expected["name"] = "Clang kernel-runtime metadata inventory"
        expected["jobs"]["metadata"]["steps"][2] = {
            "name": "Inspect Clang runtime architectures and profile symbols only",
            "run": "python3 scripts/runtime-inventory.py",
            "timeout-minutes": 2,
        }
        workflow = json.loads((ROOT / ".github/workflows/runtime-inventory.yml").read_text())
        self.assertEqual(workflow, expected)


if __name__ == "__main__":
    unittest.main()
