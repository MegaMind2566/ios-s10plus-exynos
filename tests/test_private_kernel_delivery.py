"""Offline gates for the one-file, encrypted-only delivery workflow."""

import hashlib
import importlib.util
import io
import json
from pathlib import Path
import struct
import tarfile
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("private_delivery", ROOT / "scripts/private-kernel-delivery.py")
delivery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(delivery)
RECIPIENT = "age1pq1" + "q" * 1952  # Invalid-checksum shape fixture, never dispatched.


class PrivateDeliveryTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/delivery-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_bad_recipient_refuses_before_output_or_tool_download(self):
        with patch.object(delivery, "prepare_age") as download:
            with self.assertRaises(delivery.transfer.TransferError):
                delivery.collect(self.root / "bad", "PRIVATE")
        download.assert_not_called()
        self.assertFalse((self.root / "bad").exists())

    def test_wrong_host_does_not_download_build_or_create_output(self):
        with patch.object(delivery.probe.host, "collect", return_value={"metadata_checks_passed": False}):
            with patch.object(delivery, "prepare_age") as download:
                report = delivery.collect(self.root / "bad", RECIPIENT)
        download.assert_not_called()
        self.assertEqual(report["status"], "FAILED")
        self.assertFalse((self.root / "bad").exists())

    def test_wrong_archive_hash_refuses_before_extraction(self):
        with self.assertRaisesRegex(delivery.probe.ProbeError, "age_archive_mismatch"):
            delivery.unpack_age(b"owned invalid fixture", self.root / "tool")
        self.assertFalse((self.root / "tool").exists())

    def test_pinned_archive_adapter_refuses_symlinks_even_with_matching_hash(self):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w:gz") as archive:
            info = tarfile.TarInfo("age/age")
            info.type, info.linkname = tarfile.SYMTYPE, "../outside"
            archive.addfile(info)
        data = stream.getvalue()
        with patch.object(delivery, "AGE_BYTES", len(data)):
            with patch.object(delivery, "AGE_SHA256", hashlib.sha256(data).hexdigest()):
                with self.assertRaisesRegex(delivery.probe.ProbeError, "age_archive_entry_invalid"):
                    delivery.unpack_age(data, self.root / "tool")
        self.assertFalse((self.root / "outside").exists())

    def test_incomplete_or_unparsed_build_is_never_an_export_candidate(self):
        for report in ({}, {"status": "FAILED"},
                       {"status": "COMPLETED", "kernel_build": "BUILT_HEADER_CHECKED"}):
            with self.assertRaisesRegex(delivery.probe.ProbeError, "kernel_build_not_accepted"):
                delivery.validated_candidate(self.root, report)

    def test_receipt_must_match_the_actual_current_canonical_bytes(self):
        candidate = self.root / "build/obj/DEVELOPMENT_ARM64_B2L/mach.development.b2l"
        candidate.parent.mkdir(parents=True)
        candidate.write_bytes(struct.pack("<8I", 0xFEEDFACF, 0x100000C, 0, 2, 0, 0, 0, 0))
        # Header-only fixture and in-memory receipt, not real loader acceptance.
        kernel, metadata = delivery.probe.kernel_output(self.root)
        report = {"status": "COMPLETED", "kernel_build": "BUILT_LOADER_PARSE_CHECKED",
                  "profile": "kernel-only", "baseline_inputs_unchanged": True,
                  "source_revisions": {name: pin for name, (url, pin) in delivery.probe.SOURCES.items()},
                  "kernel_candidate": metadata}
        self.assertEqual(delivery.validated_candidate(self.root, report), (kernel, metadata))
        report["kernel_candidate"] = dict(metadata, sha256="0" * 64)
        with self.assertRaisesRegex(delivery.probe.ProbeError, "kernel_receipt_mismatch"):
            delivery.validated_candidate(self.root, report)

    def test_failed_build_never_reaches_encryption(self):
        with patch.object(delivery.probe.host, "collect", return_value={"metadata_checks_passed": True}):
            with patch.object(delivery, "prepare_age", return_value=self.root / "unused"):
                with patch.object(delivery, "verify_recipient"):
                    with patch.object(delivery.probe, "collect", return_value={"status": "FAILED"}):
                        with patch.object(delivery.transfer, "encrypt") as encrypt:
                            report = delivery.collect(self.root / "failed-build", RECIPIENT)
        encrypt.assert_not_called()
        self.assertEqual(report["status"], "BUILD_FAILED")
        self.assertFalse((self.root / "failed-build/sealed").exists())

    def test_native_recipient_rejection_prevents_the_expensive_build(self):
        with patch.object(delivery.probe.host, "collect", return_value={"metadata_checks_passed": True}):
            with patch.object(delivery, "prepare_age", return_value=self.root / "unused"):
                with patch.object(delivery, "verify_recipient",
                                  side_effect=delivery.transfer.TransferError("age_recipient_check_failed")):
                    with patch.object(delivery.probe, "collect") as build:
                        with self.assertRaisesRegex(delivery.transfer.TransferError, "age_recipient_check_failed"):
                            delivery.collect(self.root / "bad-key", RECIPIENT)
        build.assert_not_called()

    def test_workflow_uploads_only_one_encrypted_file_after_success(self):
        workflow = json.loads((ROOT / ".github/workflows/private-kernel-delivery.yml").read_text())
        self.assertEqual(workflow["on"], {"workflow_dispatch": {"inputs": {"recipient": {
            "description": "age post-quantum public recipient only; never a private identity",
            "required": True, "type": "string",
        }}}})
        self.assertEqual(workflow["permissions"], {"contents": "read"})
        self.assertEqual(set(workflow["jobs"]), {"deliver"})
        job = workflow["jobs"]["deliver"]
        self.assertEqual(job["if"], "github.event.repository.visibility == 'public'")
        self.assertEqual((job["runs-on"], job["timeout-minutes"]), ("xcode-27", 45))
        reference = json.loads((ROOT / ".github/workflows/macos-preflight.yml").read_text())["jobs"]["metadata"]
        self.assertEqual(job["env"], reference["env"])
        self.assertEqual(job["steps"][:2], reference["steps"][:2])
        self.assertEqual(job["steps"][2], {
            "name": "Build, validate and encrypt the kernel",
            "run": "python3 scripts/private-kernel-delivery.py --output out/kernel-delivery-01",
            "env": {"AGE_RECIPIENT": "${{ inputs.recipient }}"},
            "timeout-minutes": 40,
        })
        self.assertEqual(job["steps"][3], {
            "name": "Upload ciphertext only (upload-artifact v7.0.2)",
            "uses": "actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9",
            "timeout-minutes": 2,
            "with": {"name": "sealed-kernel", "path": "out/kernel-delivery-01/sealed/kernel.age",
                     "if-no-files-found": "error", "retention-days": 1,
                     "compression-level": 0, "overwrite": False,
                     "include-hidden-files": False, "archive": True},
        })
        self.assertEqual(len(job["steps"]), 4)
        self.assertNotIn("secrets.", json.dumps(workflow))
        self.assertNotIn("continue-on-error", json.dumps(workflow))
        self.assertNotIn("always()", json.dumps(workflow))


if __name__ == "__main__":
    unittest.main()
