"""Transfer-boundary fixtures are not real kernels or cryptographic evidence."""

import hashlib
import importlib.util
import io
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("kernel_transfer", ROOT / "scripts/kernel-transfer.py")
transfer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(transfer)
RECIPIENT = "age1pq1" + "q" * 1952  # Shape fixture, deliberately invalid checksum.
SEALED = b"age-encryption.org/v1\n-> mlkem768x25519 UNIT-FIXTURE\n--- FIXTURE\n"


class KernelTransferTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/transfer-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.kernel = self.root / "not-a-real-kernel.fixture"
        data = bytearray(4096)
        struct.pack_into("<4I", data, 0, 0xFEEDFACF, 0x100000C, 0, 2)
        self.kernel.write_bytes(data)
        self.digest = hashlib.sha256(data).hexdigest()
        self.cipher = self.root / "cipher.fixture"
        self.cipher.write_bytes(SEALED + b"x" * 5000)
        self.identity = self.root / "identity.fixture"
        self.identity.write_text("NOT A PRIVATE KEY; UNIT FIXTURE")

    def test_only_one_bounded_native_post_quantum_recipient_shape_is_allowed(self):
        self.assertEqual(transfer.recipient(RECIPIENT), RECIPIENT)
        for value in ("age1" + "q" * 58, RECIPIENT + "\n", "--identity=PRIVATE",
                      RECIPIENT + " " + RECIPIENT, "age1plugin1" + "q" * 1952):
            with self.assertRaisesRegex(transfer.TransferError, "^invalid_public_recipient$"):
                transfer.recipient(value)

    def test_bad_plaintext_hash_refuses_before_creating_output_or_running_age(self):
        output = self.root / "refused"
        with patch.object(transfer.subprocess, "run") as native:
            with self.assertRaisesRegex(transfer.TransferError, "kernel_digest_mismatch"):
                transfer.encrypt(self.kernel, "0" * 64, RECIPIENT, self.root / "age", output)
        native.assert_not_called()
        self.assertFalse(output.exists())

    def test_existing_output_is_never_overwritten(self):
        output = self.root / "owned"
        output.mkdir()
        (output / "retain.txt").write_text("owner bytes")
        with self.assertRaisesRegex(transfer.TransferError, "output_exists"):
            transfer.encrypt(self.kernel, self.digest, RECIPIENT, self.root / "age", output)
        self.assertEqual((output / "retain.txt").read_text(), "owner bytes")

    def test_encryption_failure_cannot_be_reported_as_sealed_even_if_file_exists(self):
        def fail(args, **kwargs):
            Path(args[args.index("-o") + 1]).write_bytes(SEALED + b"x" * 5000)
            return subprocess.CompletedProcess(args, 1)

        with patch.object(transfer.subprocess, "run", side_effect=fail):
            with self.assertRaisesRegex(transfer.TransferError, "^age_encrypt_failed$"):
                transfer.encrypt(self.kernel, self.digest, RECIPIENT, self.root / "age", self.root / "failed")

    def test_successful_command_still_requires_ciphertext_not_plaintext(self):
        def copy_plain(args, **kwargs):
            self.assertEqual(kwargs["env"]["AGE_PQC_REQUIRED"], "YES")
            Path(args[args.index("-o") + 1]).write_bytes(self.kernel.read_bytes())
            return subprocess.CompletedProcess(args, 0)

        with patch.object(transfer.subprocess, "run", side_effect=copy_plain):
            with self.assertRaisesRegex(transfer.TransferError, "ciphertext_invalid"):
                transfer.encrypt(self.kernel, self.digest, RECIPIENT, self.root / "age", self.root / "not-sealed")

    def test_partial_authentication_failure_never_publishes_a_kernel(self):
        output = self.root / "partial"

        def fail(args, **kwargs):
            Path(args[args.index("-o") + 1]).write_bytes(self.kernel.read_bytes()[:100])
            return subprocess.CompletedProcess(args, 1)

        with patch.object(transfer.subprocess, "run", side_effect=fail):
            with self.assertRaisesRegex(transfer.TransferError, "^age_decrypt_failed$"):
                transfer.decrypt(self.cipher, self.identity, self.digest, 4096,
                                 self.root / "age", output)
        self.assertTrue((output / "candidate.partial").exists())
        self.assertFalse((output / "kernel.macho").exists())

    def test_complete_authentication_and_hash_size_match_are_required_before_publication(self):
        def restore(args, **kwargs):
            Path(args[args.index("-o") + 1]).write_bytes(self.kernel.read_bytes())
            return subprocess.CompletedProcess(args, 0)

        with patch.object(transfer.subprocess, "run", side_effect=restore):
            output = self.root / "received"
            report = transfer.decrypt(self.cipher, self.identity, self.digest, 4096,
                                      self.root / "age", output)
            self.assertEqual((output / "kernel.macho").read_bytes(), self.kernel.read_bytes())
            self.assertEqual(report["status"], "RECEIVED_BYTES_CHECKED")
            self.assertEqual(report["flash_clearance"], "BLOCKED")
            with self.assertRaisesRegex(transfer.TransferError, "kernel_digest_mismatch"):
                transfer.decrypt(self.cipher, self.identity, "0" * 64, 4096,
                                 self.root / "age", self.root / "wrong-hash")
        self.assertFalse((self.root / "wrong-hash/kernel.macho").exists())

    def artifact(self, names=("kernel.age",), symlink=False):
        data = io.BytesIO()
        payload = self.cipher.read_bytes()
        with zipfile.ZipFile(data, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name in names:
                info = zipfile.ZipInfo(name)
                info.compress_type = zipfile.ZIP_DEFLATED
                if symlink:
                    info.external_attr = 0o120777 << 16
                archive.writestr(info, payload)
        return data.getvalue(), payload

    def test_artifact_accepts_only_the_exact_expected_ciphertext_entry(self):
        data, payload = self.artifact()
        path = transfer.unpack_artifact(data, hashlib.sha256(payload).hexdigest(),
                                        len(payload), self.root / "download")
        self.assertEqual(path.name, "kernel.age")
        self.assertEqual(path.read_bytes(), payload)

    def test_artifact_paths_extra_files_and_symlinks_refuse_before_output(self):
        for index, (names, symlink) in enumerate((
            (("../identity.txt",), False), (("kernel.age", "private.txt"), False),
            (("kernel.age",), True),
        )):
            data, payload = self.artifact(names, symlink)
            output = self.root / f"refused-{index}"
            with self.assertRaises(transfer.TransferError):
                transfer.unpack_artifact(data, hashlib.sha256(payload).hexdigest(), len(payload), output)
            self.assertFalse(output.exists())

    def test_artifact_hash_and_declared_size_must_match_the_run_receipt(self):
        data, payload = self.artifact()
        for expected, size in (("0" * 64, len(payload)),
                               (hashlib.sha256(payload).hexdigest(), len(payload) + 1)):
            with self.assertRaises(transfer.TransferError):
                transfer.unpack_artifact(data, expected, size, self.root / "refused")
        self.assertFalse((self.root / "refused").exists())

    def test_artifact_does_not_replace_an_existing_directory(self):
        data, payload = self.artifact()
        output = self.root / "existing"
        output.mkdir()
        (output / "owner.txt").write_text("retain")
        with self.assertRaisesRegex(transfer.TransferError, "output_exists"):
            transfer.unpack_artifact(data, hashlib.sha256(payload).hexdigest(), len(payload), output)
        self.assertEqual((output / "owner.txt").read_text(), "retain")


if __name__ == "__main__":
    unittest.main()
