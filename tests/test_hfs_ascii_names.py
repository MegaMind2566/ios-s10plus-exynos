"""Original ASCII name-plan controls; no firmware paths or filesystem writes."""
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("hfs_ascii_names", ROOT / "scripts/hfs-ascii-names.py")
names = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(names)


class HFSAsciiNameTests(unittest.TestCase):
    def test_posix_colon_and_raw_catalog_slash_are_distinct_representations(self):
        posix, disk = names.project("a:b")
        self.assertEqual(posix, b"\0a\0:\0b")
        self.assertEqual(disk, b"\0a\0/\0b")

    def test_case_backslash_and_control_characters_are_not_folded_or_escaped(self):
        self.assertEqual(names.project("A\\b\r"), (b"\0A\0\\\0b\0\r",)*2)
        self.assertNotEqual(names.project("A")[1], names.project("a")[1])

    def test_exact_name_boundary_and_unknown_unicode_fail_closed(self):
        self.assertEqual(len(names.project("x"*255)[1]), 510)
        for value in ("x"*256, "", ".", "..", "/", "a/b", "a\0b", "\u00e9", True, b"a"):
            with self.subTest(value_type=type(value).__name__):
                with self.assertRaises(ValueError):
                    names.project(value)

    def test_full_parent_scoped_hfsx_plan_allows_case_distinctions(self):
        records = [{"path": "/", "kind": 4}, {"path": "/dir", "kind": 4},
                   {"path": "/dir/A", "kind": 8}, {"path": "/dir/a", "kind": 10},
                   {"path": "/dir/a:b", "kind": 8}, {"path": "/a", "kind": 8}]
        result = names.audit(records)
        self.assertEqual(result["entries"], 6)
        self.assertEqual(result["leaf_names"], 5)
        self.assertEqual(result["colon_leaf_names"], 1)
        self.assertEqual(result["maximum_catalog_utf16_units"], 3)
        self.assertEqual(result["projected_key_collisions"], 0)
        self.assertFalse(result["metadata_applied"])
        self.assertFalse(result["native_copier_verified"])

    def test_duplicate_paths_missing_or_nondirectory_parents_and_bad_kinds_refuse(self):
        root = {"path": "/", "kind": 4}
        for records in ([], [{"path": "/", "kind": 8}], [root, root],
                        [{"path": "/absent/a", "kind": 8}],
                        [root, {"path": "/a", "kind": 8}, {"path": "/a/b", "kind": 8}],
                        [root, {"path": "/a", "kind": True}],
                        [root, {"path": "/a/../b", "kind": 8}],
                        [root, {"path": "/\u00e9", "kind": 8}]):
            with self.subTest(records=len(records)), self.assertRaises(ValueError):
                names.audit(records)

    def test_record_budget_exact_boundary_and_larger_ceiling_refusal(self):
        records = [{"path": "/", "kind": 4}, {"path": "/a", "kind": 8}]
        self.assertEqual(names.audit(records, max_entries=2)["entries"], 2)
        for limit in (1, 0, True, 750001):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                names.audit(records, max_entries=limit)


if __name__ == "__main__":
    unittest.main()
