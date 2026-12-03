"""Original source-shape fixtures for the pinned private verifier repair."""
import hashlib
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("verify_repair", ROOT / "scripts/prepare-hfs-verify-memory.py")
repair = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(repair)


def fixture():
    return (
        "#include <unistd.h>\n"
        "typedef struct { size_t nitems;\n} Check;\n"
        "void require(Check *c, int ok, const char *why);\n"
        "void example(Check *c) {\n"
        "Check *c = calloc(1, sizeof(Check));\n"
        + "x = malloc(16);\n" * 3
        + "x = calloc(1, 16);\n" * 3
        + "x = realloc(x, 32);\n" * 3
        + "free(x);\n" * 16
        + 'require(c, 0, "original refusal remains");\n'
        "    free(c);\n}\n"
    )


class VerifyRepairTests(unittest.TestCase):
    def transform(self, source):
        with patch.object(repair, "SOURCE_SHA256", hashlib.sha256(source.encode()).hexdigest()):
            return repair.transform(source)

    def test_all_owned_allocations_are_tracked_and_predicate_root_allocation_preserved(self):
        source = fixture()
        result = self.transform(source)
        self.assertIn('require(c, 0, "original refusal remains");', result)
        self.assertIn("Check *c = calloc(1, sizeof(Check));", result)
        self.assertEqual(result.count("hfs_verify_memory_malloc(&c->allocations,"), 3)
        self.assertEqual(result.count("hfs_verify_memory_calloc(&c->allocations,"), 3)
        self.assertEqual(result.count("hfs_verify_memory_realloc(&c->allocations,"), 3)
        self.assertEqual(result.count("hfs_verify_memory_free(&c->allocations,"), 16)
        self.assertIn("hfs_verify_memory_cleanup(&c->allocations);\n    free(c);", result)
        self.assertEqual(result.count("require("), source.count("require("))

    def test_wrong_digest_already_repaired_or_changed_shape_refuses(self):
        with self.assertRaises(repair.RepairError):
            repair.transform(fixture())
        for source in (fixture().replace("size_t nitems;", "size_t other;"),
                       fixture().replace("x = malloc(16);\n", "", 1),
                       fixture() + '#include "hfs-verify-memory.h"\n'):
            with self.subTest(source=source[:40]), self.assertRaises(repair.RepairError):
                self.transform(source)


if __name__ == "__main__":
    unittest.main()
