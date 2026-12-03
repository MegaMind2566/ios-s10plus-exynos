"""Original inert ZIP fixtures for the fixed N104 profile input."""
import hashlib
import importlib.util
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("n104_input", ROOT / "scripts/ios27-n104-profile-input.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class N104InputTests(unittest.TestCase):
    def test_exact_crc_size_reference_and_readback_are_required(self):
        data = b"original-inert-profile-fixture"
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("profile.im4p", data)
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as scratch:
            output = Path(scratch)
            for failed in (True, False):
                target = output / ("wrong" if failed else "exact")
                target.mkdir()
                with zipfile.ZipFile(io.BytesIO(buffer.getvalue())) as archive:
                    info = archive.infolist()[0]
                    pin = {"member": info.filename, "header_offset": 0, "member_bytes": len(data),
                           "compressed_bytes": info.compress_size, "zip_crc32": info.CRC,
                           "manifest_reference_digest": "0"*96 if failed else hashlib.sha384(data).hexdigest()}
                    with patch.object(probe, "PIN", pin):
                        if failed:
                            with self.assertRaises(probe.ProfileError):
                                probe.acquire(archive, target)
                            self.assertFalse((target / "N104.im4p").exists())
                        else:
                            result = probe.acquire(archive, target)
                            self.assertTrue(result["manifest_reference_matched"])
                            self.assertEqual((target / "N104.im4p").read_bytes(), data)

    def test_existing_destination_or_wrong_metadata_refuses_without_overwrite(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as scratch:
            output = Path(scratch)
            keep = output / "N104.im4p"
            keep.write_bytes(b"retain-owner-fixture")
            with self.assertRaises(probe.ProfileError):
                probe.acquire(None, output)
            self.assertEqual(keep.read_bytes(), b"retain-owner-fixture")
