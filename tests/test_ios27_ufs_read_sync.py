import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ufs_sync", ROOT / "scripts/ios27-ufs-read-sync.py")
ufs = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ufs)


class UfsReadSyncTests(unittest.TestCase):
    def test_foreign_transport_has_no_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / ufs.SOURCE_NAME
            source.write_bytes(b"other transport")
            output = root / "experiment"
            with self.assertRaises(ValueError):
                ufs.stage(source, output)
            self.assertFalse(output.exists())

    def test_unmeasured_transformation_cannot_be_staged(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / ufs.SOURCE_NAME
            source.write_bytes(b"short source fixture")
            output = root / "experiment"
            with mock.patch.object(ufs, "SOURCE_SHA256", hashlib.sha256(source.read_bytes()).hexdigest()):
                with self.assertRaisesRegex(ValueError, "unverified UFS transport result"):
                    ufs.stage(source, output)
            self.assertFalse(output.exists())

    def test_publishes_only_after_readback_and_never_reuses_a_directory(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(ufs, "adapt", return_value=b"ready"):
            root = Path(temporary)
            source = root / ufs.SOURCE_NAME
            source.write_bytes(b"original")
            output = root / "experiment"
            ufs.stage(source, output)
            self.assertEqual(list(output.iterdir()), [output / ufs.SOURCE_NAME])
            self.assertEqual((output / ufs.SOURCE_NAME).read_bytes(), b"ready")
            with self.assertRaises(FileExistsError):
                ufs.stage(source, output)
            self.assertEqual(source.read_bytes(), b"original")
            rejected = root / "bad-readback"
            with mock.patch.object(Path, "read_bytes", return_value=b"different"):
                with self.assertRaisesRegex(OSError, "readback mismatch"):
                    ufs.stage(source, rejected)
            self.assertFalse((rejected / ufs.SOURCE_NAME).exists())
