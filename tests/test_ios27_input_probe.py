"""Original envelope/program-header fixtures; never real Apple programs or keys."""

import base64
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import plistlib
import struct
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ios27_input", ROOT / "scripts/ios27-input-probe.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
PUBLIC_URL = "https://wkms-public.apple.com/fcs-keys/" + base64.urlsafe_b64encode(bytes(32)).decode()
CDN_URL = PUBLIC_URL.replace("wkms-public.apple.com", "fcs-keys-pub-prod.cdn-apple.com")


def envelope(pairs):
    data = b""
    for key, value in pairs:
        pair = key.encode() + b"\0" + value
        data += struct.pack("<I", len(pair) + 4) + pair
    return struct.pack("<4sII", b"AEA1", 1, len(data)) + data


class Ios27InputTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/ios27-input-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_only_the_official_exact_https_key_endpoint_is_allowed(self):
        self.assertEqual(probe.fcs_url(envelope([
            ("com.apple.wkms.fcs-key-url", PUBLIC_URL.encode()),
        ])), PUBLIC_URL)
        for value in (PUBLIC_URL.replace("https:", "http:"),
                      PUBLIC_URL.replace(".com/", ".com.evil/"),
                      PUBLIC_URL.replace("//wkms", "//user@wkms"),
                      PUBLIC_URL + "?extra=1", PUBLIC_URL + "#fragment",
                      "\n" + PUBLIC_URL, PUBLIC_URL + "\n",
                      PUBLIC_URL.replace("/fcs-keys/", "/fcs-keys/../"),
                      "https://127.0.0.1/fcs-keys/PRIVATE",
                      "https://wkms-public.apple.com/fcs-keys/SHORT"):
            with self.subTest(value=value), self.assertRaises(probe.build.ProbeError):
                probe.fcs_url(envelope([("com.apple.wkms.fcs-key-url", value.encode())]))

    def test_truncated_oversized_duplicate_or_wrong_profile_metadata_refuses(self):
        valid = envelope([("com.apple.wkms.fcs-key-url", PUBLIC_URL.encode())])
        duplicate = envelope([("com.apple.wkms.fcs-key-url", PUBLIC_URL.encode())] * 2)
        inputs = [b"", valid[:-1], duplicate, valid + b"hidden"]
        for offset, value in ((4, 2), (8, 2**32-1), (12, 3)):
            data = bytearray(valid)
            struct.pack_into("<I", data, offset, value)
            inputs.append(bytes(data))
        for data in inputs:
            with self.assertRaises(probe.build.ProbeError):
                probe.fcs_url(data)

    def test_tool_archive_mismatch_refuses_before_creating_output(self):
        with self.assertRaisesRegex(probe.build.ProbeError, "ipsw_archive_mismatch"):
            probe.unpack_tool(b"not an executable archive", self.root / "tool")
        self.assertFalse((self.root / "tool").exists())

    def test_tool_member_symlink_refuses_even_with_matching_archive_hash(self):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w:gz") as archive:
            item = tarfile.TarInfo("ipsw")
            item.type, item.linkname = tarfile.SYMTYPE, "../outside"
            archive.addfile(item)
        data = stream.getvalue()
        with patch.object(probe, "TOOL_SIZE", len(data)):
            with patch.object(probe, "TOOL_SHA256", hashlib.sha256(data).hexdigest()):
                with self.assertRaisesRegex(probe.build.ProbeError, "ipsw_archive_entry_invalid"):
                    probe.unpack_tool(data, self.root / "tool")
        self.assertFalse((self.root / "tool").exists())

    def test_command_is_exact_ranged_and_does_not_request_keys_or_fallback(self):
        command = probe.extract_command(self.root / "tool/ipsw", self.root)
        self.assertEqual(command, [
            str(self.root / "tool/ipsw"), "--config", str(self.root / "config.yml"),
            "--config-quiet", "--no-color", "extract", "--remote", "--files",
            "--ranged", "--ranged-dmg", "fs", "--device", "iPhone12,1",
            "--pattern", r"^/?(System/Library/CoreServices/SystemVersion\.plist|sbin/launchd)$",
            "--pem-db", str(self.root / "keys.json"), "--output", str(self.root / "raw"),
            probe.IPSW_URL,
        ])
        for unsafe in ("--insecure", "--key", "--fcs-key", "--sys-ver", "--dyld", "--flat"):
            self.assertNotIn(unsafe, command)

    def test_loader_mode_extends_only_the_four_fixed_paths(self):
        command = probe.extract_command(self.root / "tool/ipsw", self.root, loader_contracts=True)
        expected = probe.extract_command(self.root / "tool/ipsw", self.root)
        expected[expected.index("--pattern")+1] = (
            r"^/?(System/Library/CoreServices/SystemVersion\.plist|sbin/launchd"
            r"|usr/lib/dyld|System/Library/xpc/launchd\.plist)$"
        )
        self.assertEqual(command, expected)

    def fixtures(self, version="27.2", subtype=2):
        output = self.root / "raw/reference"
        plist = output / "System/Library/CoreServices/SystemVersion.plist"
        plist.parent.mkdir(parents=True, exist_ok=True)
        plist.write_bytes(plistlib.dumps({"ProductVersion": version,
                                        "ProductBuildVersion": "24B119",
                                        "ProductName": "iPhone OS"}))
        program = output / "sbin/launchd"
        program.parent.mkdir(parents=True, exist_ok=True)
        # Header fixture only, NOT an executable program.
        data = bytearray(256)
        struct.pack_into("<8I", data, 0, 0xFEEDFACF, 0x100000C, subtype, 2, 1, 24, 0, 0)
        struct.pack_into("<2I", data, 32, 0x1B, 24)
        program.write_bytes(data)
        return output

    def test_real_file_checker_requires_version_and_reports_header_only_not_abi(self):
        self.fixtures()
        report = probe.inspect_files(self.root / "raw")
        self.assertEqual(report["product_version"], "27.2")
        self.assertEqual(report["product_build"], "24B119")
        self.assertEqual(report["launchd_cpu_subtype"], "ARM64E")
        self.assertEqual(report["launchd_execution"], "NOT_RUN")
        self.assertEqual(report["abi_compatibility"], "NOT_CHECKED")
        self.assertEqual(report["flash_clearance"], "BLOCKED")

    def test_wrong_version_header_or_extra_file_never_becomes_accepted_input(self):
        self.fixtures(version="26.6.2")
        with self.assertRaisesRegex(probe.build.ProbeError, "ios27_version_mismatch"):
            probe.inspect_files(self.root / "raw")
        output = self.fixtures(subtype=1)
        with self.assertRaisesRegex(probe.build.ProbeError, "launchd_header_invalid"):
            probe.inspect_files(self.root / "raw")
        self.fixtures()
        (output / "extra.fixture").write_text("PRIVATE")
        with self.assertRaisesRegex(probe.build.ProbeError, "unexpected_extracted_files"):
            probe.inspect_files(self.root / "raw")

    def test_wrong_host_does_not_download_or_create_output(self):
        output = self.root / "wrong-host"
        with patch.object(probe.build.host, "collect", return_value={"metadata_checks_passed": False}):
            with patch.object(probe.urllib.request, "urlopen") as download:
                report = probe.collect(output)
        download.assert_not_called()
        self.assertFalse(output.exists())
        self.assertEqual(report["status"], "FAILED")

    def test_existing_output_refuses_before_tool_download(self):
        output = self.root / "existing"
        output.mkdir()
        (output / "owner.txt").write_text("retain")
        with patch.object(probe.build.host, "collect", return_value={"metadata_checks_passed": True}):
            with patch.object(probe.urllib.request, "urlopen") as download:
                with self.assertRaisesRegex(probe.build.ProbeError, "invalid_or_existing_output"):
                    probe.collect(output)
        download.assert_not_called()
        self.assertEqual((output / "owner.txt").read_text(), "retain")

    def test_full_download_response_is_rejected_by_prefix_reader(self):
        class Response(io.BytesIO):
            status, headers = 200, {}

            def geturl(self):
                return probe.IPSW_URL

        with patch.object(probe.urllib.request, "build_opener") as factory:
            factory.return_value.open.return_value = Response(b"not an allowed full download")
            with self.assertRaisesRegex(probe.build.ProbeError, "invalid_prefix_range_response"):
                probe.fetch_prefix()

    def test_only_one_observed_https_fcs_redirect_with_identical_key_path_is_allowed(self):
        handler = probe.FcsRedirect(PUBLIC_URL)
        request = probe.urllib.request.Request(PUBLIC_URL)
        redirected = handler.redirect_request(request, None, 301, "Moved", {}, CDN_URL)
        self.assertEqual(redirected.full_url, CDN_URL)
        self.assertEqual(handler.final_url, CDN_URL)
        self.assertEqual(handler.redirect_hops, 1)
        with self.assertRaisesRegex(probe.build.ProbeError, "fcs_redirect_refused"):
            handler.redirect_request(redirected, None, 301, "Moved", {}, PUBLIC_URL)

    def test_fcs_redirect_refuses_other_status_host_scheme_path_or_request(self):
        targets = (PUBLIC_URL, CDN_URL.replace("https:", "http:"),
                   CDN_URL.replace(".com/", ".com.evil/"),
                   CDN_URL.replace("//fcs", "//user@fcs"),
                   CDN_URL.replace(".com/", ".com:443/"),
                   CDN_URL + "?extra=1", CDN_URL + "#fragment",
                   CDN_URL.replace("/fcs-keys/", "/other/"),
                   CDN_URL[:-1] + "A")
        for target in targets:
            with self.subTest(target=target), self.assertRaises(probe.build.ProbeError):
                probe.FcsRedirect(PUBLIC_URL).redirect_request(
                    probe.urllib.request.Request(PUBLIC_URL), None, 301, "Moved", {}, target)
        for status in (302, 307, 308):
            with self.assertRaises(probe.build.ProbeError):
                probe.FcsRedirect(PUBLIC_URL).redirect_request(
                    probe.urllib.request.Request(PUBLIC_URL), None, status, "Moved", {}, CDN_URL)
        with self.assertRaises(probe.build.ProbeError):
            probe.FcsRedirect(PUBLIC_URL).redirect_request(
                probe.urllib.request.Request(PUBLIC_URL, method="POST"), None, 301, "Moved", {}, CDN_URL)

    def test_archive_prefix_redirects_remain_forbidden(self):
        with self.assertRaisesRegex(probe.build.ProbeError, "apple_redirect_refused"):
            probe.NoRedirect().redirect_request(
                probe.urllib.request.Request(probe.IPSW_URL), None, 301, "Moved", {}, CDN_URL)

    def test_key_fetch_uses_the_restricted_redirect_and_records_no_material_in_source_report(self):
        fixture = b"-----BEGIN PRIVATE KEY-----\nUNIT-FIXTURE-NOT-A-KEY\n-----END PRIVATE KEY-----\n"

        class Response(io.BytesIO):
            status = 200

            def geturl(self):
                return CDN_URL

        def factory(handler, proxy):
            class Opener:
                def open(self, url, timeout):
                    handler.redirect_request(probe.urllib.request.Request(url),
                                             None, 301, "Moved", {}, CDN_URL)
                    return Response(fixture)
            return Opener()

        with patch.object(probe.urllib.request, "build_opener", side_effect=factory):
            digest = probe.fetch_public_restore_key(PUBLIC_URL, self.root)
        self.assertEqual(digest, hashlib.sha256(fixture).hexdigest())
        metadata = json.loads((self.root / "public-restore-key-source.json").read_text())
        self.assertEqual(metadata, {"https_host": "fcs-keys-pub-prod.cdn-apple.com", "redirect_hops": 1})
        self.assertNotIn("UNIT-FIXTURE", json.dumps(metadata))

    def test_unapproved_final_key_response_refuses_before_writing_files(self):
        class Response(io.BytesIO):
            status = 200

            def geturl(self):
                return CDN_URL + "?unexpected=1"

        with patch.object(probe.urllib.request, "build_opener") as factory:
            factory.return_value.open.return_value = Response(b"PRIVATE")
            with self.assertRaisesRegex(probe.build.ProbeError, "fcs_response_invalid"):
                probe.fetch_public_restore_key(PUBLIC_URL, self.root)
        self.assertFalse((self.root / "keys.json").exists())

    def test_failed_native_command_is_not_accepted_even_if_files_are_present(self):
        self.fixtures()
        with patch.object(probe.subprocess, "run",
                          return_value=subprocess.CompletedProcess([], 1)) as native:
            with self.assertRaisesRegex(probe.build.ProbeError, "ranged_extract_failed"):
                probe.run_extract(self.root / "tool", self.root, {})
        self.assertIsNotNone(native.call_args.kwargs["preexec_fn"])
        self.assertEqual(native.call_args.kwargs["timeout"], 300)
        self.assertEqual(native.call_args.kwargs["stdin"], subprocess.DEVNULL)

    def test_loader_flag_reaches_native_extraction_without_changing_limits(self):
        with patch.object(probe.subprocess, "run",
                          return_value=subprocess.CompletedProcess([], 0)) as native:
            probe.run_extract(self.root / "tool", self.root, {}, loader_contracts=True)
        command = native.call_args.args[0]
        self.assertIn("usr/lib/dyld", command[command.index("--pattern")+1])
        self.assertEqual(native.call_args.kwargs["timeout"], 300)
        self.assertIsNotNone(native.call_args.kwargs["preexec_fn"])

    def test_cli_loader_flag_accepts_only_the_loader_collection_success(self):
        with patch.object(probe, "collect", return_value={"status": "READ_ONLY_LOADER_CONTRACTS_CHECKED"}) as collect:
            with contextlib.redirect_stdout(io.StringIO()):
                code = probe.main(["--output", str(self.root), "--loader-contracts"])
        self.assertEqual(code, 0)
        collect.assert_called_once_with(self.root, True)

    def test_workflow_remains_manual_public_free_and_without_binary_export(self):
        workflow = json.loads((ROOT / ".github/workflows/ios27-input-probe.yml").read_text())
        self.assertEqual(workflow["on"], {"workflow_dispatch": {}})
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual(set(workflow["jobs"]), {"inspect"})
        job = workflow["jobs"]["inspect"]
        self.assertEqual(job["if"], "github.event.repository.visibility == 'public'")
        self.assertEqual((job["runs-on"], job["timeout-minutes"]), ("xcode-27", 10))
        reference = json.loads((ROOT / ".github/workflows/macos-preflight.yml").read_text())["jobs"]["metadata"]
        self.assertEqual(job["env"], reference["env"])
        self.assertEqual(job["steps"][:2], reference["steps"][:2])
        self.assertEqual(job["steps"][2], {
            "name": "Read only selected actual iOS 27 input files",
            "run": "python3 scripts/ios27-input-probe.py --output out/ios27-input-01 --loader-contracts",
            "timeout-minutes": 8,
        })
        self.assertEqual(len(job["steps"]), 3)
        self.assertNotIn("upload", json.dumps(workflow))
        self.assertNotIn("secrets.", json.dumps(workflow))
        self.assertNotIn("continue-on-error", json.dumps(workflow))


if __name__ == "__main__":
    unittest.main()
