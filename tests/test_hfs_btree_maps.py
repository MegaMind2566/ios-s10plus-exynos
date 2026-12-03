"""Source-boundary tests only; the additional native diagnostic is deferred."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("map_repair", ROOT / "scripts/prepare-hfs-btree-maps.py")
repair = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(repair)


class BTreeMapRepairTests(unittest.TestCase):
    def test_unpinned_truncated_or_already_changed_source_refuses(self):
        for data in (b"", b"static uint32_t findFree(", repair.MAP_BYTE, b"unreviewed btree revision"):
            with self.subTest(length=len(data)), self.assertRaisesRegex(ValueError, "source_digest_refused"):
                repair.transform_btree(data)

    def test_nonbytes_never_reach_a_file_operation(self):
        for data in (None, "source", bytearray(), True):
            with self.subTest(kind=type(data).__name__), self.assertRaisesRegex(ValueError, "source_digest_refused"):
                repair.transform_btree(data)
