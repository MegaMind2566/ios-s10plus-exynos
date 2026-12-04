"""Original shape controls for the private verifier's catalog-array derivative."""
import hashlib
import importlib.util
from pathlib import Path
import re
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("verify_array", ROOT / "scripts/prepare-hfs-verify-array.py")
repair = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(repair)


def fixture():
    return (
        '#include "hfs-verify-memory.h"\n'
        "typedef struct { size_t nitems;\n    HfsVerifyMemory allocations;\n} Check;\n"
        "void example(Check *c) {\n"
        "c->items = hfs_verify_memory_realloc(&c->allocations, c->items, (c->nitems + 1) * sizeof(Item));\n"
        'require(c, c->items != NULL, "catalog memory");\n'
        "item = &c->items[c->nitems++];\n"
        'require(c, n == 248, "original record shape");\n'
        "other = hfs_verify_memory_realloc(&c->allocations, other, 32);\n}\n"
    )


class VerifyArrayPreparationTests(unittest.TestCase):
    def transform(self, source):
        with patch.object(repair, "SOURCE_SHA256", hashlib.sha256(source.encode()).hexdigest()):
            return repair.transform(source)

    def test_only_catalog_array_growth_changes_and_all_predicates_remain_exact(self):
        source = fixture()
        result = self.transform(source)
        self.assertIn('#include "hfs-verify-array.h"', result)
        self.assertIn("size_t nitems, item_capacity;", result)
        self.assertIn("hfs_verify_array_append(&c->allocations, c->items,", result)
        self.assertIn("&c->item_capacity, c->nitems, sizeof(Item)", result)
        self.assertIn("item = &c->items[c->nitems++];", result)
        self.assertIn("other = hfs_verify_memory_realloc(&c->allocations, other, 32);", result)
        self.assertEqual(re.findall(r"require\([\s\S]*?\);", result),
                         re.findall(r"require\([\s\S]*?\);", source))

    def test_wrong_digest_refuses_before_transforming(self):
        with self.assertRaisesRegex(repair.RepairError, "digest"):
            repair.transform(fixture())

    def test_changed_or_duplicated_source_anchor_refuses_even_with_matching_fixture_digest(self):
        for source in (
            fixture().replace("size_t nitems;", "size_t count;"),
            fixture().replace("sizeof(Item)", "sizeof(Other)"),
            fixture() + fixture(),
            fixture().replace('#include "hfs-verify-memory.h"', ""),
        ):
            with self.subTest(source=source[:60]), self.assertRaises(repair.RepairError):
                self.transform(source)

    def test_already_transformed_source_refuses_even_with_its_own_digest(self):
        source = self.transform(fixture())
        with self.assertRaises(repair.RepairError):
            self.transform(source)
