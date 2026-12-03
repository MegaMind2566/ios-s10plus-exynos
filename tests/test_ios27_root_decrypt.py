"""Original decoder-boundary fixtures; no real cryptography or firmware."""

import base64
import hashlib
import importlib.util
import json
from pathlib import Path, PureWindowsPath
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zlib


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_decrypt", ROOT / "scripts/ios27-root-decrypt.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class AbsoluteWindowsFixture(PureWindowsPath):
    """Represent only explicit Windows test paths, without touching a host."""

    def absolute(self):
        if not self.is_absolute():
            raise ValueError("fixture_requires_absolute_windows_path")
        return self


class RootDecryptTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/root-decrypt-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        marker = {"purpose": "ios27-private-root-staging", "workspace_created_fresh": True,
                  "repository": "MegaMind2566/ios-s10plus-exynos", "owner_only_acl_verified": True}
        (self.root / ".workspace-owner.json").write_text(json.dumps(marker), encoding="utf-8")
        keyname = base64.urlsafe_b64encode(b"k"*32).decode()
        field = b"com.apple.wkms.fcs-key-url\0"+("https://wkms-public.apple.com/fcs-keys/"+keyname).encode()
        metadata = struct.pack("<I", len(field)+4)+field
        self.prefix = struct.pack("<4sII", b"AEA1", 1, len(metadata))+metadata
        self.source = self.root / "fixture.aea.partial"
        self.source.write_bytes(self.prefix+b"original-inert-body")
        self.tool = self.root / "decoder-fixture-not-executable"
        self.tool.write_bytes(b"original-inert-decoder-fixture")
        self.data = b"\0"*32+b"NXSB"+b"original-inert-plaintext"*64
        self.member = {"component": "SystemOS", "bytes": self.source.stat().st_size,
                       "sha384": hashlib.sha384(self.data).hexdigest(),
                       "reference_domain": "aea_domain_unverified"}
        self.output = self.root / "decrypt"
        self.addCleanup(patch.stopall)
        patch.object(probe, "PREFIXES", {"SystemOS": (len(self.prefix), hashlib.sha256(self.prefix).hexdigest())}).start()
        patch.object(probe, "TOOL_BYTES", self.tool.stat().st_size).start()
        patch.object(probe.acceptance, "DECODER_SHA256", hashlib.sha256(self.tool.read_bytes()).hexdigest()).start()

    def key_fetch(self, url, directory):
        name = url.rsplit("/", 1)[-1]
        data = b"original-inert-PEM-fixture-not-a-key"
        (directory / "keys.json").write_text(json.dumps({name: base64.b64encode(data).decode()}), encoding="utf-8")
        return hashlib.sha256(data).hexdigest()

    def execute(self, args, output):
        (output / "plaintext" / self.source.stem).write_bytes(self.data)
        return 0

    def decrypt(self, *, host="nt", **changes):
        args = dict(member=self.member, ciphertext=self.source, expected_crc=zlib.crc32(self.source.read_bytes()),
                    tool=self.tool, workspace=self.root, output=self.output)
        args.update(changes)
        # Exercise the Windows-only flow on real inert files on any host.
        # Command construction is checked separately using explicit drive paths.
        with patch.object(probe, "os", SimpleNamespace(name=host)), \
                patch.object(probe, "decoder_command", return_value=["original-inert-command-not-executed"]):
            return probe.decrypt_aea(**args)

    def test_non_windows_host_refuses_before_key_output_or_execution(self):
        with patch.object(probe.inputs.input_probe, "fetch_public_restore_key", side_effect=self.key_fetch) as fetch, \
                patch.object(probe, "run_decoder", side_effect=self.execute) as execute:
            with self.assertRaisesRegex(probe.inputs.input_probe.build.ProbeError, "root_aea_output_or_host_refused"):
                self.decrypt(host="posix")
        fetch.assert_not_called()
        execute.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_windows_drive_mapping_and_unc_refusal_without_host_access(self):
        with patch.object(probe, "Path", AbsoluteWindowsFixture):
            self.assertEqual(probe.linux_path("D:/fixture/private/input.aea.partial"),
                             "/mnt/d/fixture/private/input.aea.partial")
            with self.assertRaisesRegex(probe.inputs.input_probe.build.ProbeError, "root_wsl_path_refused"):
                probe.linux_path(r"\\fixture-server\share\input.aea.partial")

    def test_exact_explicit_pem_decode_returns_bound_proof_but_no_accepted_image(self):
        with patch.object(probe.inputs.input_probe, "fetch_public_restore_key", side_effect=self.key_fetch), \
                patch.object(probe, "run_decoder", side_effect=self.execute):
            proof = self.decrypt()
        self.assertEqual(proof["decoder_exit_status"], 0)
        self.assertEqual(proof["plaintext_sha384"], self.member["sha384"])
        self.assertEqual(proof["ciphertext_sha384"], hashlib.sha384(self.source.read_bytes()).hexdigest())
        self.assertTrue(proof["explicit_private_PEM_used"])
        self.assertFalse(proof["embedded_or_online_key_fallback_used"])
        self.assertFalse((self.root / "SystemOS.dmg").exists())

    def test_wrong_tool_prefix_crc_or_existing_output_stops_before_key_and_execution(self):
        for failure in ("tool", "prefix", "crc", "existing"):
            with self.subTest(failure=failure), patch.object(probe.inputs.input_probe, "fetch_public_restore_key") as fetch, \
                    patch.object(probe, "run_decoder") as execute:
                options = {}
                if failure == "tool":
                    self.tool.write_bytes(b"changed-tool")
                elif failure == "prefix":
                    patcher = patch.object(probe, "PREFIXES", {"SystemOS": (len(self.prefix), "0"*64)})
                    patcher.start()
                elif failure == "crc":
                    options["expected_crc"] = 0
                else:
                    self.output.mkdir()
                with self.assertRaises(probe.inputs.input_probe.build.ProbeError):
                    self.decrypt(**options)
                fetch.assert_not_called()
                execute.assert_not_called()
                if failure == "prefix":
                    patcher.stop()
                self.tool.write_bytes(b"original-inert-decoder-fixture")

    def test_failed_authentication_keeps_output_unaccepted_even_if_plaintext_exists(self):
        def fail(args, output):
            self.execute(args, output)
            return 1
        with patch.object(probe.inputs.input_probe, "fetch_public_restore_key", side_effect=self.key_fetch), \
                patch.object(probe, "run_decoder", side_effect=fail):
            with self.assertRaisesRegex(probe.inputs.input_probe.build.ProbeError, "root_aea_decoder_failed"):
                self.decrypt()
        self.assertTrue((self.output / "plaintext" / self.source.stem).exists())
        self.assertFalse((self.root / "SystemOS.dmg").exists())
        self.assertEqual(json.loads((self.output / "decoder-proof.json").read_text())["status"], "FAILED")

    def test_plaintext_reference_mismatch_remains_a_failed_decoder_proof(self):
        def wrong_output(args, output):
            (output / "plaintext" / self.source.stem).write_bytes(self.data[:-1]+b"X")
            return 0
        with patch.object(probe.inputs.input_probe, "fetch_public_restore_key", side_effect=self.key_fetch), \
                patch.object(probe, "run_decoder", side_effect=wrong_output):
            with self.assertRaisesRegex(probe.inputs.input_probe.build.ProbeError, "root_plaintext_manifest_digest_mismatch"):
                self.decrypt()
        self.assertEqual(json.loads((self.output / "decoder-proof.json").read_text())["status"], "FAILED")

    def test_embedded_key_is_refused_before_any_online_key_or_decoder_use(self):
        field = b"encryption_key\0original-inert-fixture-not-a-key"
        metadata = self.prefix[12:]+struct.pack("<I", len(field)+4)+field
        prefix = struct.pack("<4sII", b"AEA1", 1, len(metadata))+metadata
        self.source.write_bytes(prefix+b"original-inert-body")
        with patch.object(probe, "PREFIXES", {"SystemOS": (len(prefix), hashlib.sha256(prefix).hexdigest())}), \
                patch.object(probe.inputs.input_probe, "fetch_public_restore_key") as fetch, \
                patch.object(probe, "run_decoder") as execute:
            with self.assertRaisesRegex(probe.inputs.input_probe.build.ProbeError, "root_aea_embedded_key_refused"):
                self.decrypt(member={**self.member, "bytes": self.source.stat().st_size})
            fetch.assert_not_called()
            execute.assert_not_called()
        self.assertFalse(self.output.exists())

    def test_decoder_command_is_local_bounded_isolated_and_never_requests_key_output(self):
        with patch.object(probe, "Path", AbsoluteWindowsFixture):
            args = probe.decoder_command("D:/fixture/decoder", "D:/fixture/input.aea.partial",
                                         "D:/fixture/restore.pem", "D:/fixture/output")
        self.assertEqual(args[:3], ["wsl", "--exec", "/usr/bin/env"])
        self.assertIn("/mnt/d/fixture/input.aea.partial", args)
        self.assertIn("HOME=/mnt/d/fixture/output/home", args)
        self.assertIn("-i", args)
        self.assertIn("GOMAXPROCS=1", args)
        self.assertIn("GOMEMLIMIT=512MiB", args)
        self.assertIn("/usr/bin/timeout", args)
        self.assertIn("--pem", args)
        self.assertNotIn("--key", args)
        self.assertNotIn("--fcs-key", args)
        self.assertNotIn("--insecure", args)
        self.assertNotIn("--remote", args)


if __name__ == "__main__":
    unittest.main()
