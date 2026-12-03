"""Pair-boundary fixtures, not real kernels, signatures or cryptographic proof."""
import copy
import hashlib
import importlib.util
import io
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest import mock
import warnings
import zipfile

from test_ios27_loader_contracts import command_offset, macho_fixture

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_transfer", ROOT / "scripts/ios27-root-transfer.py")
pair = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(pair)
SEALED = b"age-encryption.org/v1\n-> mlkem768x25519 UNIT-FIXTURE\n--- FIXTURE\n"


class RootTransferTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.payloads = {"kernel.age": SEALED+b"k"*6000, "diagnostic.age": SEALED+b"h"*5000}
        self.expected = {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                         for name, data in self.payloads.items()}
        kernel = bytearray(4096)
        struct.pack_into("<4I", kernel, 0, 0xFEEDFACF, 0x100000C, 0, 2)
        helper = bytearray(macho_fixture())
        struct.pack_into("<I", helper, command_offset(helper, 0x32)+12, 0x1B0000)
        self.plaintexts = {"kernel.age": bytes(kernel), "diagnostic.age": bytes(helper)}
        self.kernel = {"bytes": len(kernel), "sha256": hashlib.sha256(kernel).hexdigest()}
        helper_path = self.root / "fixture-helper"
        helper_path.write_bytes(helper)
        self.helper = pair.profile.helper_metadata(helper_path, hashlib.sha256(helper).hexdigest())
        self.identity = self.root / "fixture-identity"
        self.identity.write_text("NOT A PRIVATE KEY")
        self.sealed = {}
        for name, data in self.payloads.items():
            path = self.root / name
            path.write_bytes(data)
            self.sealed[name] = path

    def archive(self, names=None, symlink=False):
        data = io.BytesIO()
        with warnings.catch_warnings(), zipfile.ZipFile(data, "w") as archive:
            warnings.simplefilter("ignore", UserWarning)
            for name in names or self.payloads:
                item = zipfile.ZipInfo(name)
                item.compress_type = zipfile.ZIP_DEFLATED
                item.external_attr = (0o120777 if symlink else 0o100600) << 16
                archive.writestr(item, self.payloads.get(name, self.payloads["kernel.age"]))
        return data.getvalue()

    def restore(self, args, **kwargs):
        target = Path(args[args.index("-o")+1])
        target.write_bytes(self.plaintexts[Path(args[-1]).name])
        self.assertEqual(kwargs["env"]["AGE_PQC_REQUIRED"], "YES")
        return subprocess.CompletedProcess(args, 0)

    def test_exact_two_ciphertexts_are_independently_size_and_hash_checked(self):
        result = pair.unpack_artifact(self.archive(), self.expected, self.root / "download")
        self.assertEqual(set(result), set(self.payloads))
        for name, path in result.items():
            self.assertEqual(path.read_bytes(), self.payloads[name])

    def test_missing_extra_duplicate_path_and_symlink_entries_refuse_before_output(self):
        for index, (names, symlink) in enumerate((
            (["kernel.age"], False), (["kernel.age", "diagnostic.age", "private.txt"], False),
            (["kernel.age", "kernel.age"], False), (["kernel.age", "../diagnostic.age"], False),
            (["kernel.age", "diagnostic.age"], True),
        )):
            output = self.root / f"bad-archive-{index}"
            with self.subTest(names=names, symlink=symlink), self.assertRaises(pair.transfer.TransferError):
                pair.unpack_artifact(self.archive(names, symlink), self.expected, output)
            self.assertFalse(output.exists())

    def test_either_ciphertext_mismatch_or_invalid_expectation_refuses_before_output(self):
        for name in self.expected:
            for key, value in (("sha256", "0"*64), ("bytes", 100), ("bytes", True)):
                expected = copy.deepcopy(self.expected)
                expected[name][key] = value
                output = self.root / "refused"
                with self.subTest(name=name, key=key, value=value), self.assertRaises(pair.transfer.TransferError):
                    pair.unpack_artifact(self.archive(), expected, output)
                self.assertFalse(output.exists())
        expected = copy.deepcopy(self.expected)
        expected["diagnostic.age"]["bytes"] = (512 << 10)+(1 << 20)+1
        with self.assertRaises(pair.transfer.TransferError):
            pair.unpack_artifact(self.archive(), expected, self.root / "too-big")

    def test_both_authenticated_plaintexts_and_loading_contract_precede_accepted_pair(self):
        output = self.root / "received"
        with mock.patch.object(pair.transfer.subprocess, "run", side_effect=self.restore):
            result = pair.decrypt_components(self.sealed, self.identity, self.kernel, self.helper,
                                             self.root / "age", output)
        self.assertEqual(result["status"], "MATCHED_COMPONENT_BYTES_RECEIVED_NOT_EXECUTED")
        self.assertEqual(result["helper"], self.helper)
        self.assertEqual(result["flash_clearance"], "BLOCKED")
        self.assertEqual((output / "complete/kernel.macho").read_bytes(), self.plaintexts["kernel.age"])
        self.assertEqual((output / "complete/b2l-ios27-runtime-diagnostic").read_bytes(),
                         self.plaintexts["diagnostic.age"])

    def test_second_authentication_failure_retains_partials_but_no_accepted_pair(self):
        def partial(args, **kwargs):
            result = self.restore(args, **kwargs)
            return subprocess.CompletedProcess(args, 1) if args[-1].endswith("diagnostic.age") else result
        output = self.root / "failed"
        with mock.patch.object(pair.transfer.subprocess, "run", side_effect=partial), \
                self.assertRaisesRegex(pair.transfer.TransferError, "age_diagnostic_decrypt_failed"):
            pair.decrypt_components(self.sealed, self.identity, self.kernel, self.helper,
                                    self.root / "age", output)
        self.assertFalse((output / "complete").exists())
        self.assertTrue((output / "diagnostic.partial").is_file())

    def test_wrong_helper_bytes_or_loading_metadata_never_publish_the_kernel_alone(self):
        for index, mode in enumerate(("hash", "metadata", "not-executable")):
            helper = copy.deepcopy(self.helper)
            if mode == "hash":
                helper["sha256"] = "0"*64
            elif mode == "metadata":
                helper["cpu_subtype"] = "ARM64_ALL"
            else:
                self.plaintexts["diagnostic.age"] = bytes(2048)
                helper["sha256"] = hashlib.sha256(bytes(2048)).hexdigest()
            output = self.root / f"helper-failure-{index}"
            with mock.patch.object(pair.transfer.subprocess, "run", side_effect=self.restore), \
                    self.assertRaises(pair.transfer.TransferError):
                pair.decrypt_components(self.sealed, self.identity, self.kernel, helper,
                                        self.root / "age", output)
            self.assertFalse((output / "complete").exists())

    def test_existing_output_is_never_reused_or_overwritten(self):
        output = self.root / "owned"
        output.mkdir()
        marker = output / "retain"
        marker.write_bytes(b"owner")
        with mock.patch.object(pair.transfer.subprocess, "run") as native:
            with self.assertRaisesRegex(pair.transfer.TransferError, "output_exists"):
                pair.decrypt_components(self.sealed, self.identity, self.kernel, self.helper,
                                        self.root / "age", output)
        native.assert_not_called()
        with self.assertRaisesRegex(pair.transfer.TransferError, "output_exists"):
            pair.unpack_artifact(self.archive(), self.expected, output)
        self.assertEqual(marker.read_bytes(), b"owner")
