"""Separate empty 16-MiB root-journal profile; old inert profile unchanged."""
import importlib.util
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_journal", ROOT / "scripts/hfs-root-journal.py")
journal = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(journal)


class RootJournalTests(unittest.TestCase):
    def test_complete_header_has_real_empty_ring_geometry_and_checked_sequence(self):
        data = journal.build_header(16 << 20, 0x123456)
        self.assertEqual(len(data), 512)
        self.assertEqual(struct.unpack_from("<IIQQQI", data),
                         (0x4a4e4c78, 0x12345678, 512, 512, 16 << 20, 4096))
        self.assertEqual(journal.inspect_header(data, expected_sequence=0x123456),
                         {"journal_bytes": 16 << 20, "sequence": 0x123456, "empty": True})
        self.assertFalse(any(data[48:]))

    def test_no_old_profile_expansion_or_arbitrary_journal_size(self):
        for size in (True, 512 << 10, (16 << 20)-512, (16 << 20)+512, 64 << 20):
            with self.subTest(size=size), self.assertRaises(ValueError):
                journal.build_header(size, 1)

    def test_exact_nonzero_24_bit_sequence_bounds(self):
        for sequence in (1, (1 << 24)-1):
            self.assertEqual(journal.inspect_header(journal.build_header(16 << 20, sequence),
                                                    expected_sequence=sequence)["sequence"], sequence)
        for sequence in (True, 0, -1, 1 << 24, 1.0):
            with self.subTest(sequence=sequence), self.assertRaises(ValueError):
                journal.build_header(16 << 20, sequence)

    def test_corruption_nonempty_ring_and_padding_never_pass(self):
        good = journal.build_header(16 << 20, 7)
        for offset in (0, 4, 8, 16, 24, 32, 36, 40, 44, 48, 511):
            data = bytearray(good)
            data[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                journal.inspect_header(bytes(data), expected_sequence=7)
        for data in (b"", good[:-1], good+b"\0", bytearray(good), None):
            with self.subTest(type=type(data).__name__), self.assertRaises(ValueError):
                journal.inspect_header(data, expected_sequence=7)
        with self.assertRaises(ValueError):
            journal.inspect_header(good)
