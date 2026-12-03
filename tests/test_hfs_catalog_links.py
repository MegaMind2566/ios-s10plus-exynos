"""Original repair-boundary tests; positive actual source remains private."""
import importlib.util
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("catalog_links", ROOT / "scripts/prepare-hfs-catalog-links.py")
repair = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(repair)


class CatalogLinksRepairTests(unittest.TestCase):
    def test_unpinned_or_truncated_sources_refuse(self):
        for data in (b"", repair.ANCHOR, repair.ANCHOR+repair.ADDITION, b"other catalog revision"):
            with self.subTest(length=len(data)):
                with self.assertRaisesRegex(ValueError, "hfs_catalog_source_digest_refused"):
                    repair.transform_catalog(data)

    def test_nonbyte_input_never_reaches_a_file_operation(self):
        for data in (None, repair.ANCHOR.decode(), bytearray(repair.ANCHOR), 1):
            with self.subTest(kind=type(data).__name__):
                with self.assertRaisesRegex(ValueError, "hfs_catalog_source_digest_refused"):
                    repair.transform_catalog(data)
