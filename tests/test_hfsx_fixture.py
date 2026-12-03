"""Original in-memory HFSX geometry fixtures, never a phone or Apple image."""

import importlib.util
import io
from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("hfsx_fixture", ROOT / "scripts/inspect-hfsx-fixture.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class HFSXFixtureTests(unittest.TestCase):
    def setUp(self):
        self.size = 16 << 20
        self.data = bytearray(self.size)
        header = bytearray(512)
        struct.pack_into(">HHIII", header, 0, 0x4858, 5, 0x2100, 0x4846534A, 12)
        struct.pack_into(">III", header, 40, 4096, self.size//4096, self.size//4096-2060)
        struct.pack_into(">QII", header, 272, 8*4096, 8*4096, 8)
        struct.pack_into(">II", header, 288, 4, 8)
        self.data[1024:1536] = header
        self.data[-1024:-512] = header
        self.data[4*4096+8] = 1
        struct.pack_into(">H", self.data, 4*4096+10, 3)
        struct.pack_into(">H", self.data, 4*4096+14+18, 4096)
        self.data[4*4096+14+37] = 0xBC
        struct.pack_into(">I", self.data, 12*4096, 5)
        struct.pack_into(">QQ", self.data, 12*4096+36, 13*4096, 8 << 20)

    def inspect(self):
        return probe.inspect(io.BytesIO(self.data), self.size)

    def sync_header(self):
        self.data[-1024:-512] = self.data[1024:1536]

    def test_fresh_internal_journal_is_explicitly_not_initialized_or_flash_ready(self):
        result = self.inspect()
        self.assertEqual(result["status"], "FRESH_HFSX_GEOMETRY_WITH_JOURNAL_INIT_REQUIRED")
        self.assertTrue(result["binary_catalog_comparison"])
        self.assertTrue(result["primary_alternate_headers_match"])
        self.assertEqual(result["internal_journal_bytes"], 8 << 20)
        self.assertFalse(result["journal_initialized"])
        self.assertFalse(result["populated_root_exists"])
        self.assertEqual(result["flash_clearance"], "BLOCKED")

    def test_hfsplus_wrong_version_or_inconsistent_volume_flags_refuse(self):
        for field, value in (("signature", 0x482B), ("version", 4), ("attributes", 0x6100),
                             ("attributes", 0x0100), ("attributes", 0x2000)):
            with self.subTest(field=field, value=value):
                original = self.data[:]
                offset, fmt = {"signature": (1024, ">H"), "version": (1026, ">H"),
                               "attributes": (1028, ">I")}[field]
                struct.pack_into(fmt, self.data, offset, value)
                self.sync_header()
                with self.assertRaises(probe.FixtureError):
                    self.inspect()
                self.data = original

    def test_geometry_and_alternate_header_must_match_exact_raw_file(self):
        self.data[-1024] ^= 1
        with self.assertRaises(probe.FixtureError):
            self.inspect()
        self.sync_header()
        struct.pack_into(">I", self.data, 1024+44, self.size//4096+1)
        self.sync_header()
        with self.assertRaises(probe.FixtureError):
            self.inspect()

    def test_case_folding_catalog_cannot_claim_case_sensitive_hfsx(self):
        self.data[4*4096+14+37] = 0xCF
        with self.assertRaises(probe.FixtureError):
            self.inspect()

    def test_external_initialized_or_outside_journal_states_are_not_this_fresh_profile(self):
        for flags, offset, size in ((7, 13*4096, 8 << 20), (1, 13*4096, 8 << 20),
                                    (5, self.size-4096, 8 << 20), (5, 4*4096, 8 << 20)):
            with self.subTest(flags=flags, offset=offset):
                struct.pack_into(">I", self.data, 12*4096, flags)
                struct.pack_into(">QQ", self.data, 12*4096+36, offset, size)
                with self.assertRaises(probe.FixtureError):
                    self.inspect()

    def test_nonzero_uninitialized_journal_data_is_not_assumed_safe(self):
        self.data[13*4096] = 1
        with self.assertRaises(probe.FixtureError):
            self.inspect()

    def test_inspection_is_read_only_bounded_and_exposes_no_volume_identity(self):
        class Reader(io.BytesIO):
            def read(inner, length=-1):
                self.assertGreater(length, 0)
                self.assertLessEqual(length, 512)
                return super().read(length)
        reader = Reader(self.data)
        result = probe.inspect(reader, self.size)
        self.assertEqual(reader.getvalue(), self.data)
        self.assertNotIn("finder_info", result)
        self.assertNotIn("machine_serial", result)
        self.assertNotIn("volume_uuid", result)


if __name__ == "__main__":
    unittest.main()
