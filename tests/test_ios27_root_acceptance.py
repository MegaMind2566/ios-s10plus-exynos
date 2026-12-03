"""Layered acceptance of original inert fixtures, not Apple images."""

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zlib


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_acceptance", ROOT / "scripts/ios27-root-acceptance.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class RootAcceptanceTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/root-acceptance-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.workspace = Path(self.temp.name).resolve()
        marker = {"purpose": "ios27-private-root-staging", "workspace_created_fresh": True,
                  "repository": "MegaMind2566/ios-s10plus-exynos", "owner_only_acl_verified": True}
        (self.workspace / ".workspace-owner.json").write_text(json.dumps(marker), encoding="utf-8")
        self.ciphertext = self.workspace / "fixture.aea.partial"
        self.ciphertext.write_bytes(b"AEA1-original-inert-ciphertext"*32)
        self.plaintext = self.workspace / "unaccepted-plaintext"
        self.data = b"\0"*32+b"NXSB"+b"original-inert-plaintext"*64
        self.plaintext.write_bytes(self.data)
        self.output = self.workspace / "accepted"
        self.output.mkdir()
        self.member = {"component": "OS", "bytes": self.ciphertext.stat().st_size,
                       "reference_domain": "aea_domain_unverified",
                       "sha384": hashlib.sha384(self.data).hexdigest()}
        self.crc = zlib.crc32(self.ciphertext.read_bytes())
        self.proof = {
            "decoder_version": probe.DECODER_VERSION, "decoder_source": probe.DECODER_SOURCE,
            "decoder_executable_sha256": probe.DECODER_SHA256, "decoder_exit_status": 0,
            "explicit_private_PEM_used": True, "embedded_or_online_key_fallback_used": False,
            "ciphertext_sha384": hashlib.sha384(self.ciphertext.read_bytes()).hexdigest(),
            "plaintext_bytes": len(self.data), "plaintext_sha384": self.member["sha384"],
        }

    def accept(self, **changes):
        args = dict(member=self.member, ciphertext=self.ciphertext, plaintext=self.plaintext,
                    expected_crc=self.crc, proof=self.proof, output=self.output, workspace=self.workspace)
        args.update(changes)
        return probe.accept_plaintext(**args)

    def test_complete_reference_and_bound_decoder_proof_publish_only_plaintext(self):
        result = self.accept()
        self.assertEqual(result["status"], "AUTHENTICATED_PLAINTEXT_REFERENCE_VERIFIED")
        self.assertEqual((self.output / "OS.dmg").read_bytes(), self.data)
        self.assertTrue(result["manifest_digest_matched"])
        self.assertEqual(result["reference_domain"], "authenticated_plaintext")
        self.assertTrue(self.ciphertext.exists())
        self.assertTrue(self.plaintext.exists())
        self.assertEqual(result["flash_clearance"], "BLOCKED")

    def test_failed_unpinned_fallback_or_other_input_decoder_proof_never_publishes(self):
        changes = (("decoder_exit_status", 1), ("decoder_exit_status", False),
                   ("decoder_source", "0"*40), ("decoder_executable_sha256", "0"*64),
                   ("decoder_version", "other"), ("explicit_private_PEM_used", False),
                   ("embedded_or_online_key_fallback_used", True), ("ciphertext_sha384", "0"*96),
                   ("plaintext_sha384", "0"*96), ("plaintext_bytes", len(self.data)+1))
        for key, value in changes:
            with self.subTest(key=key, value=value), self.assertRaises(probe.inputs.input_probe.build.ProbeError):
                self.accept(proof={**self.proof, key: value})
            self.assertFalse((self.output / "OS.dmg").exists())

    def test_crc_size_or_plaintext_reference_mismatch_never_publishes(self):
        for changes in ({"expected_crc": self.crc ^ 1},
                        {"member": {**self.member, "bytes": self.member["bytes"]+1}},
                        {"member": {**self.member, "sha384": "0"*96}}):
            with self.subTest(changes=changes), self.assertRaises(probe.inputs.input_probe.build.ProbeError):
                self.accept(**changes)
            self.assertFalse((self.output / "OS.dmg").exists())

    def test_plaintext_change_after_decoder_and_non_apfs_magic_are_refused(self):
        self.plaintext.write_bytes(self.data[:-1]+b"X")
        with self.assertRaises(probe.inputs.input_probe.build.ProbeError):
            self.accept()
        non_apfs = b"original-not-an-apfs-container"
        self.plaintext.write_bytes(non_apfs)
        digest = hashlib.sha384(non_apfs).hexdigest()
        with self.assertRaises(probe.inputs.input_probe.build.ProbeError):
            self.accept(member={**self.member, "sha384": digest},
                        proof={**self.proof, "plaintext_bytes": len(non_apfs), "plaintext_sha384": digest})
        self.assertFalse((self.output / "OS.dmg").exists())

    def test_paths_outside_workspace_and_oversized_plaintext_refuse_before_hashing(self):
        for changes in ({"workspace": self.workspace / "other-root"},
                        {"output": self.workspace.parent}):
            with self.subTest(changes=changes), self.assertRaises(probe.inputs.input_probe.build.ProbeError):
                self.accept(**changes)
        with patch.object(probe, "PLAINTEXT_LIMIT", len(self.data)-1):
            with self.assertRaises(probe.inputs.input_probe.build.ProbeError):
                self.accept()

    def test_intervening_destination_is_preserved_and_no_input_is_deleted(self):
        original_link = probe.os.link
        def intervene(source, destination):
            destination.write_bytes(b"retain-owner-file")
            return original_link(source, destination)
        with patch.object(probe.os, "link", side_effect=intervene), self.assertRaises(FileExistsError):
            self.accept()
        self.assertEqual((self.output / "OS.dmg").read_bytes(), b"retain-owner-file")
        self.assertTrue(self.ciphertext.exists())
        self.assertTrue(self.plaintext.exists())

    def input_set(self):
        os_receipt = self.accept()
        (self.output / "SystemOS.dmg").write_bytes(self.data)
        (self.output / "AppOS-fixture.dmg").write_bytes(self.data)
        receipts = {"OS": os_receipt, "SystemOS": {**os_receipt, "component": "SystemOS"},
                    "AppOS": {"component": "AppOS", "manifest_digest_matched": True, "independent_readback_matched": True,
                              "bytes": len(self.data), "sha384": self.member["sha384"]}}
        return receipts

    def verify_set(self, receipts):
        members = (self.member, {**self.member, "component": "SystemOS"})
        with patch.object(probe.inputs, "MEMBERS", members), \
                patch.object(probe.inputs.appos, "MEMBER", "AppOS-fixture.dmg"), \
                patch.object(probe.inputs.appos, "MEMBER_BYTES", len(self.data)), \
                patch.object(probe.inputs.appos, "MEMBER_SHA384", self.member["sha384"]):
            return probe.verify_input_set(self.output, receipts, self.workspace)

    def test_complete_rehashed_input_set_is_not_a_populated_root_or_flash_package(self):
        result = self.verify_set(self.input_set())
        self.assertEqual(result["status"], "FIXED_ROOT_PLAINTEXT_INPUTS_VERIFIED")
        self.assertEqual(len(result["components"]), 3)
        self.assertFalse(result["populated_root_exists"])
        self.assertFalse(result["filesystem_mounted"])
        self.assertEqual(result["flash_clearance"], "BLOCKED")

    def test_missing_pending_or_changed_component_never_completes_the_input_set(self):
        receipts = self.input_set()
        for component in ("OS", "SystemOS", "AppOS"):
            with self.subTest(component=component), self.assertRaises(probe.inputs.input_probe.build.ProbeError):
                self.verify_set({key: value for key, value in receipts.items() if key != component})
        with self.assertRaises(probe.inputs.input_probe.build.ProbeError):
            self.verify_set({**receipts, "SystemOS": {**receipts["SystemOS"], "status": "AWAITING_AUTHENTICATION"}})
        (self.output / "SystemOS.dmg").write_bytes(self.data[:-1]+b"X")
        with self.assertRaises(probe.inputs.input_probe.build.ProbeError):
            self.verify_set(receipts)


if __name__ == "__main__":
    unittest.main()
