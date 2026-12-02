"""KDK inspection tests use original metadata fixtures, never an Apple archive."""

import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("inspect_kdk", ROOT / "scripts/inspect-kdk.py")
kdk = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(kdk)
SIGNATURE = (
    'Package "KernelDebugKit.pkg":\n'
    "  Status: signed by a certificate trusted by macOS\n"
    "  Certificate Chain:\n"
    "   1. Software Update\n"
    "   2. Apple Software Update Certification Authority\n"
    "   3. Apple Root CA\n"
)


class KdkInspectionTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out" / "kdk-unit-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_signature_requires_trusted_status_and_the_apple_update_chain(self):
        kdk.require_apple_signature(SIGNATURE)
        for invalid in (
            SIGNATURE.replace("signed by a certificate trusted by macOS", "unsigned"),
            SIGNATURE.replace("1. Software Update", "1. Unknown Vendor"),
            SIGNATURE.replace("Apple Software Update Certification Authority", "Untrusted CA"),
            SIGNATURE.replace("Apple Root CA", "Untrusted Root"),
            SIGNATURE + "\nStatus: unsigned\n",
        ):
            with self.assertRaisesRegex(kdk.InspectionError, "signature_not_apple_trusted"):
                kdk.require_apple_signature(invalid)

    def test_download_accepts_only_the_exact_expected_size_and_digest(self):
        data = b"original fixture bytes"
        for payload, expected_error in (
            (data, None), (data[:-1], "download_size_mismatch"),
            (data + b"extra", "download_size_mismatch"),
            (b"X" * len(data), "download_digest_mismatch"),
        ):
            path = self.root / str(len(list(self.root.iterdir())))
            with patch.object(kdk, "EXPECTED_BYTES", len(data)):
                with patch.object(kdk, "EXPECTED_SHA256", hashlib.sha256(data).hexdigest()):
                    with patch.object(kdk.urllib.request, "urlopen", return_value=io.BytesIO(payload)):
                        if expected_error:
                            with self.assertRaisesRegex(kdk.InspectionError, expected_error):
                                kdk.download(path)
                        else:
                            kdk.download(path)
                            self.assertEqual(path.read_bytes(), data)

    def test_native_apple_software_class_still_requires_the_exact_trusted_chain(self):
        native = SIGNATURE.replace(
            "signed by a certificate trusted by macOS", "signed Apple Software"
        )
        kdk.require_apple_signature(native)
        for invalid in (
            native.replace("signed Apple Software", "signed Apple Software EXTRA"),
            native.replace("signed Apple Software", "signed by a certificate that has since expired"),
            native.replace("1. Software Update", "1. Unknown Vendor"),
            native.replace("Apple Root CA", "Untrusted Root"),
            native + "Status: signed Apple Software\n",
        ):
            with self.assertRaisesRegex(kdk.InspectionError, "signature_not_apple_trusted"):
                kdk.require_apple_signature(invalid)

    def fixture(self, expanded):
        for name in ("KDK.pkg", "KDK_SDK.pkg"):
            (expanded / name).mkdir(parents=True)
        sdk = expanded / "KDK_SDK.pkg/Payload/Library/Developer/KDKs" / kdk.EXPECTED_ROOT
        archive = sdk / "usr/local/lib/kernel/platform/libcc_kext.a"
        archive.parent.mkdir(parents=True)
        archive.write_bytes(b"original metadata fixture; not a linkable library")
        return archive

    def test_inventory_does_not_promote_arm64e_to_generic_arm64(self):
        expanded = self.root / "expanded"
        archive = self.fixture(expanded)
        with patch.object(kdk, "run", return_value=b"arm64e\n"):
            report = kdk.inventory(expanded)
        self.assertFalse(report["generic_arm64_cc_kext_found"])
        self.assertEqual(report["cc_kext_libraries"][0]["architectures"], ["arm64e"])
        self.assertEqual(report["cc_kext_libraries"][0]["sha256"], kdk.file_digest(archive))
        with patch.object(kdk, "run", return_value=b"x86_64 arm64\n"):
            self.assertTrue(kdk.inventory(expanded)["generic_arm64_cc_kext_found"])

    def test_missing_payloads_or_version_and_invalid_architecture_refuse(self):
        expanded = self.root / "expanded"
        archive = self.fixture(expanded)
        with patch.object(kdk, "run", return_value=b"arm64 PRIVATE\n"):
            with self.assertRaisesRegex(kdk.InspectionError, "invalid_architectures"):
                kdk.inventory(expanded)
        (expanded / "KDK.pkg").rmdir()
        with self.assertRaisesRegex(kdk.InspectionError, "kdk_payloads_missing"):
            kdk.inventory(expanded)
        (expanded / "KDK.pkg").mkdir()
        archive.parents[5].rename(archive.parents[5].with_name("wrong-version"))
        with self.assertRaisesRegex(kdk.InspectionError, "kdk_version_layout_missing"):
            kdk.inventory(expanded)

    def test_install_relative_payload_requires_exact_signed_package_metadata(self):
        expanded = self.root / "expanded"
        for name in ("KDK.pkg", "KDK_SDK.pkg"):
            package = expanded / name
            (package / "Payload/usr/local/lib/kernel/platform").mkdir(parents=True)
            (package / "PackageInfo").write_text(
                '<pkg-info identifier="com.apple.pkg.' + name.removesuffix(".pkg")
                + '.25F71" install-location="/Library/Developer/KDKs/'
                + kdk.EXPECTED_ROOT + '" version="1.0.0.0.123"/>'
            )
        archive = expanded / "KDK_SDK.pkg/Payload/usr/local/lib/kernel/platform/libcc_kext.a"
        archive.write_bytes(b"original metadata fixture; not a library")
        with patch.object(kdk, "run", return_value=b"arm64e\n"):
            report = kdk.inventory(expanded)
        self.assertEqual(report["payload_layouts"]["KDK_SDK.pkg"], "install-relative")
        self.assertFalse(report["generic_arm64_cc_kext_found"])
        metadata = expanded / "KDK_SDK.pkg/PackageInfo"
        original = metadata.read_text()
        for invalid in (
            original.replace("25F71", "25F99"),
            original.replace(kdk.EXPECTED_ROOT, "wrong-version.kdk"),
            '<!DOCTYPE x [<!ENTITY x "PRIVATE">]>' + original,
            "X" * 1048577,
        ):
            metadata.write_text(invalid)
            with self.assertRaisesRegex(kdk.InspectionError, "invalid_package_metadata"):
                kdk.inventory(expanded)

    def test_wrong_platform_stops_before_output_download_or_native_commands(self):
        output = self.root / "inspection"
        with patch.object(kdk.platform, "system", return_value="Windows"):
            with patch.object(kdk, "download") as download, patch.object(kdk, "run") as run:
                with self.assertRaisesRegex(kdk.InspectionError, "requires_darwin_arm64"):
                    kdk.inspect(output)
                download.assert_not_called()
                run.assert_not_called()
        self.assertFalse(output.exists())

    def test_inspection_is_read_only_unmounts_and_never_grants_build_clearance(self):
        output = self.root / "inspection"
        commands = []

        def native(args, phase, timeout=120):
            commands.append(args)
            if "attach" in args:
                mount = Path(args[args.index("-mountpoint") + 1])
                (mount / "KernelDebugKit.pkg").write_bytes(b"original package fixture")
            if "--check-signature" in args:
                return SIGNATURE.encode()
            if "--expand-full" in args:
                self.fixture(Path(args[-1]))
            if "-archs" in args:
                return b"arm64e\n"
            return b""

        with patch.object(kdk.platform, "system", return_value="Darwin"):
            with patch.object(kdk.platform, "machine", return_value="arm64"):
                with patch.object(kdk, "download"), patch.object(kdk, "run", side_effect=native):
                    report = kdk.inspect(output)
        self.assertEqual(report["status"], "INSPECTED")
        self.assertTrue(report["apple_installer_signature_verified"])
        self.assertTrue(report["unmounted"])
        self.assertEqual(report["build_clearance"], "BLOCKED")
        self.assertFalse(report["licence_clearance"])
        self.assertEqual(report["kernel_build"], "NOT_RUN")
        attach = next(args for args in commands if "attach" in args)
        self.assertIn("-readonly", attach)
        self.assertNotIn("-acceptlicense", attach)
        self.assertTrue(any("detach" in args for args in commands))
        self.assertFalse(any("installer" in Path(args[0]).name for args in commands))

    def test_bad_signature_unmounts_without_expanding_and_retains_failed_report(self):
        output = self.root / "inspection"
        commands = []

        def native(args, phase, timeout=120):
            commands.append(args)
            if "attach" in args:
                mount = Path(args[args.index("-mountpoint") + 1])
                (mount / "KernelDebugKit.pkg").write_bytes(b"original package fixture")
            return b"Status: unsigned\n" if "--check-signature" in args else b""

        with patch.object(kdk.platform, "system", return_value="Darwin"):
            with patch.object(kdk.platform, "machine", return_value="arm64"):
                with patch.object(kdk, "download"), patch.object(kdk, "run", side_effect=native):
                    with self.assertRaisesRegex(kdk.InspectionError, "signature_not_apple_trusted"):
                        kdk.inspect(output)
        self.assertTrue(any("detach" in args for args in commands))
        self.assertFalse(any("--expand-full" in args for args in commands))
        report = json.loads((output / "inspection.json").read_text())
        self.assertEqual(report["status"], "FAILED")
        self.assertTrue(report["unmounted"])
        self.assertFalse(report["apple_installer_signature_verified"])
        self.assertEqual(report["build_clearance"], "BLOCKED")

    def test_reuse_refuses_before_native_commands_or_download(self):
        output = self.root / "owner-output"
        output.mkdir()
        marker = output / "owner.txt"
        marker.write_text("owner data")
        with patch.object(kdk.platform, "system", return_value="Darwin"):
            with patch.object(kdk.platform, "machine", return_value="arm64"):
                with patch.object(kdk, "download") as download, patch.object(kdk, "run") as run:
                    with self.assertRaisesRegex(kdk.InspectionError, "output_exists"):
                        kdk.inspect(output)
                    run.assert_not_called()
                    download.assert_not_called()
        self.assertEqual(marker.read_text(), "owner data")

    def test_cli_errors_do_not_echo_private_paths(self):
        output = io.StringIO()
        with patch.object(kdk.platform, "system", return_value="Windows"):
            with contextlib.redirect_stdout(output):
                self.assertEqual(kdk.main(["--output", str(self.root / "PRIVATE")]), 1)
        self.assertEqual(json.loads(output.getvalue())["error"], "requires_darwin_arm64")
        self.assertNotIn("PRIVATE", output.getvalue())

    def test_native_command_boundary_bounds_output_timeout_and_discards_diagnostics(self):
        self.assertEqual(kdk.run([
            sys.executable, "-c", "import sys; sys.stdout.buffer.write(b'small\\n')"
        ], "probe"), b"small\n")
        for program, code in (
            ("print('X'*65537)", "probe_output_too_large"),
            ("import sys; sys.stderr.write('PRIVATE'); sys.exit(7)", "probe_failed"),
        ):
            with self.assertRaisesRegex(kdk.InspectionError, code):
                kdk.run([sys.executable, "-c", program], "probe")
        with patch.object(kdk.subprocess, "run", side_effect=subprocess.TimeoutExpired("PRIVATE", 3)):
            with self.assertRaisesRegex(kdk.InspectionError, "probe_unavailable"):
                kdk.run(["not-executed"], "probe", timeout=3)

    def test_unmount_failure_cannot_report_success(self):
        output = self.root / "inspection"

        def native(args, phase, timeout=120):
            if "attach" in args:
                mount = Path(args[args.index("-mountpoint") + 1])
                (mount / "KernelDebugKit.pkg").write_bytes(b"original package fixture")
            if "--check-signature" in args:
                return SIGNATURE.encode()
            if "--expand-full" in args:
                self.fixture(Path(args[-1]))
            if "-archs" in args:
                return b"arm64e\n"
            if "detach" in args:
                raise kdk.InspectionError("unmount_unavailable")
            return b""

        with patch.object(kdk.platform, "system", return_value="Darwin"):
            with patch.object(kdk.platform, "machine", return_value="arm64"):
                with patch.object(kdk, "download"), patch.object(kdk, "run", side_effect=native):
                    with self.assertRaisesRegex(kdk.InspectionError, "unmount_failed"):
                        kdk.inspect(output)
        report = json.loads((output / "inspection.json").read_text())
        self.assertEqual(report["status"], "FAILED")
        self.assertFalse(report["unmounted"])

    def test_failed_cli_retains_bounded_signature_diagnostics_without_relaxing_trust(self):
        output = self.root / "PRIVATE-inspection"

        def native(args, phase, timeout=120):
            if "attach" in args:
                mount = Path(args[args.index("-mountpoint") + 1])
                (mount / "KernelDebugKit.pkg").write_bytes(b"original package fixture")
            if "--check-signature" in args:
                return (SIGNATURE.replace("signed by a", "signed by   a")
                        + "\nPRIVATE HOSTNAME user/path\n").encode()
            return b""

        console = io.StringIO()
        with patch.object(kdk.platform, "system", return_value="Darwin"):
            with patch.object(kdk.platform, "machine", return_value="arm64"):
                with patch.object(kdk, "download"), patch.object(kdk, "run", side_effect=native):
                    with contextlib.redirect_stdout(console):
                        self.assertEqual(kdk.main(["--output", str(output)]), 1)
        report = json.loads(console.getvalue())
        self.assertEqual(report["error"], "signature_not_apple_trusted")
        self.assertTrue(report["download_verified"])
        self.assertTrue(report["unmounted"])
        self.assertTrue(report["signature_observation"]["expected_chain"])
        self.assertEqual(report["signature_observation"]["status_count"], 1)
        self.assertNotIn("PRIVATE", console.getvalue())
        self.assertNotIn("HOSTNAME", console.getvalue())
        self.assertNotIn("user/path", console.getvalue())


if __name__ == "__main__":
    unittest.main()
