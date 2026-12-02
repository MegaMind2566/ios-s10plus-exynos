"""Original cache-header fixtures, never a real dyld cache or executable."""

import importlib.util
from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("cache_header", ROOT / "scripts/inspect-dyld-cache.py")
cache = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cache)


def fixture(region_size=0x180004000, slide=0x20000000):
    data = bytearray(4096)
    data[:16] = b"dyld_v1  arm64e".ljust(16, b"\0")
    struct.pack_into("<2I", data, 16, 512, 2)
    struct.pack_into("<2Q", data, 40, 0x18000, 0x1000)
    struct.pack_into("<Q", data, 104, 2)
    struct.pack_into("<2I", data, 216, 2, 1)
    struct.pack_into("<3Q", data, 224, 0x180000000, region_size, slide)
    struct.pack_into("<I", data, 364, 0x1B0200)
    struct.pack_into("<2I", data, 392, 1024, 8)
    struct.pack_into("<2I", data, 448, 1200, 100)
    struct.pack_into("<3Q2I", data, 512, 0x180000000, 0x10000, 0, 5, 5)
    struct.pack_into("<3Q2I", data, 544, 0x180020000, 0x8000, 0x10000, 1, 1)
    return bytes(data)


class DyldCacheHeaderTests(unittest.TestCase):
    def test_declared_set_span_and_slide_are_compared_without_claiming_runtime(self):
        report = cache.inspect(fixture(), 0x20000)
        self.assertEqual(report["status"], "HEADER_GEOMETRY_CHECKED")
        self.assertEqual(report["mapping_count"], 2)
        self.assertEqual(report["subcache_count"], 8)
        self.assertEqual(report["minimum_os"], "27.2.0")
        self.assertEqual(report["baseline_region_bytes"], 6 * 1024**3)
        self.assertFalse(report["fits_baseline_all_slides"])
        self.assertEqual(report["required_region_gib_ceiling"], 7)
        self.assertFalse(report["full_cache_verified"])
        self.assertFalse(report["all_subcache_mappings_verified"])
        self.assertFalse(report["signature_verified"])
        self.assertEqual(report["kernel_runtime"], "NOT_RUN")
        self.assertEqual(report["flash_clearance"], "BLOCKED")

    def test_exact_baseline_end_is_allowed_but_one_page_more_is_not(self):
        self.assertTrue(cache.inspect(fixture(region_size=0x160000000), 0x20000)["fits_baseline_all_slides"])
        self.assertFalse(cache.inspect(fixture(region_size=0x160001000), 0x20000)["fits_baseline_all_slides"])

    def test_mapping_file_bounds_use_logical_file_not_prefix_length(self):
        self.assertEqual(cache.inspect(fixture(), 0x20000)["main_file_mapped_end"], 0x18000)
        with self.assertRaisesRegex(cache.CacheError, "cache_mapping_invalid"):
            cache.inspect(fixture(), 0x10000)

    def test_magic_platform_simulator_and_version_must_match_fixed_input(self):
        for offset, value, fmt in ((0, 0, "<I"), (216, 1, "<I"),
                                   (220, 1 | (1 << 9), "<I"), (364, 0x1A0000, "<I")):
            data = bytearray(fixture())
            struct.pack_into(fmt, data, offset, value)
            with self.subTest(offset=offset), self.assertRaises(cache.CacheError):
                cache.inspect(bytes(data), 0x20000)

    def test_truncated_oversized_or_invalid_prefix_and_file_length_refuse(self):
        for data, size in ((b"", 0x20000), (fixture()[:300], 0x20000),
                           (fixture() + bytes(65536), 0x20000), (fixture(), -1), (fixture(), True)):
            with self.assertRaises(cache.CacheError):
                cache.inspect(data, size)
        for offset, value in ((16, 4080), (20, 2**32-1), (16, 200), (16, 513)):
            data = bytearray(fixture())
            struct.pack_into("<I", data, offset, value)
            with self.assertRaisesRegex(cache.CacheError, "cache_mapping_table_invalid"):
                cache.inspect(bytes(data), 0x20000)

    def test_overlapping_outside_region_or_bad_protection_mappings_refuse(self):
        for offset, value, fmt in ((544, 0x180008000, "<Q"), (544+16, 0x8000, "<Q"),
                                   (512, 0x170000000, "<Q"), (512+28, 7, "<I")):
            data = bytearray(fixture())
            struct.pack_into(fmt, data, offset, value)
            with self.subTest(offset=offset), self.assertRaises(cache.CacheError):
                cache.inspect(bytes(data), 0x20000)

    def test_region_slide_and_signature_overflows_refuse(self):
        for offset, value in ((224, 2**64-4096), (232, 2**64-4096),
                              (240, 2**64-4096), (40, 0x20000)):
            data = bytearray(fixture())
            struct.pack_into("<Q", data, offset, value)
            with self.subTest(offset=offset), self.assertRaises(cache.CacheError):
                cache.inspect(bytes(data), 0x20000)


if __name__ == "__main__":
    unittest.main()
