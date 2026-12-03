"""Original journal-byte controls, not firmware or a general recovery engine."""
import importlib.util
from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("journal_fixture", ROOT / "scripts/hfs-journal-fixture.py")
journal = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(journal)


class JournalFixtureTests(unittest.TestCase):
    def setUp(self):
        self.size = 64 << 20
        self.offset = 2 << 20
        self.sequence = 0x123456
        self.writes = [(1024, b"A"*512), (self.size-1024, b"B"*512)]

    def inspect(self, data):
        return journal.inspect(data, image_bytes=self.size, journal_offset=self.offset)

    def pending(self):
        return journal.build(512 << 10, self.sequence, self.writes)

    def test_exact_kernel_checksum_coverage_has_independent_fixed_vectors(self):
        self.assertEqual(journal.checksum(b""), 0xFFFFFFFF)
        self.assertEqual(journal.checksum(b"\x01\x02\x03"), 0xFFFEFDF9)

    def test_empty_header_contains_complete_geometry_and_real_checksum(self):
        data = journal.build(512 << 10, self.sequence)
        self.assertEqual(len(data), 512 << 10)
        self.assertEqual(struct.unpack_from("<IIQQQ", data),
                         (0x4A4E4C78, 0x12345678, 512, 512, len(data)))
        self.assertEqual(struct.unpack_from("<I", data, 32)[0], 4096)
        self.assertEqual(struct.unpack_from("<II", data, 40), (512, self.sequence))
        self.assertFalse(any(data[48:]))
        self.assertEqual(self.inspect(data), [])

    def test_nonempty_transaction_preserves_actual_bytes_and_byte_offsets(self):
        data = self.pending()
        self.assertEqual(struct.unpack_from("<HHII", data, 512)[:3], (255, 3, 5120))
        self.assertEqual(self.inspect(data), self.writes)
        self.assertEqual(struct.unpack_from("<Q", data, 528)[0], 0)  # non-data first descriptor
        self.assertEqual(data[512+4096:512+4096+512], b"A"*512)

    def test_header_and_block_list_checksums_and_payload_hashes_refuse_mutation(self):
        for offset in (0, 8, 24, 36, 512, 512+8, 512+4096, 512+4096+512):
            with self.subTest(offset=offset):
                data = bytearray(self.pending())
                data[offset] ^= 1
                with self.assertRaises(journal.JournalError):
                    self.inspect(bytes(data))

    def test_metadata_geometry_and_unsupported_profiles_fail_closed(self):
        for size in (True, 0, (256 << 10)-512, (1 << 20)+512, (512 << 10)+1):
            with self.subTest(size=size), self.assertRaises(journal.JournalError):
                journal.build(size, self.sequence)
        for sequence in (True, 0, 1 << 24):
            with self.subTest(sequence=sequence), self.assertRaises(journal.JournalError):
                journal.build(512 << 10, sequence)
        for writes in (self.writes*2, [(513, b"x"*512)], [(512, b"x"*511)],
                       [(1024, b"x"*512), (1024, b"y"*512)]):
            with self.subTest(writes_count=len(writes)), self.assertRaises(journal.JournalError):
                journal.build(512 << 10, self.sequence, writes)
        for size in (256 << 10, 1 << 20):
            self.assertEqual(self.inspect(journal.build(size, self.sequence)), [])

    def test_foreign_out_of_image_or_journal_overlapping_writes_refuse(self):
        for writes in ([(self.size, b"x"*512)], [(self.offset, b"x"*512)]):
            with self.subTest(offset=writes[0][0]), self.assertRaises(journal.JournalError):
                self.inspect(journal.build(512 << 10, self.sequence, writes))
        with self.assertRaises(journal.JournalError):
            journal.inspect(self.pending(), image_bytes=self.size, journal_offset=513)
        with self.assertRaises(journal.JournalError):
            journal.inspect(self.pending(), image_bytes=self.size, journal_offset=self.size-512)

    def test_header_only_flag_clear_or_stale_ring_never_establishes_initialization(self):
        with self.assertRaises(journal.JournalError):
            self.inspect(bytes(512 << 10))
        empty = bytearray(journal.build(512 << 10, self.sequence))
        empty[512] = 1
        with self.assertRaises(journal.JournalError):
            self.inspect(bytes(empty))
        with self.assertRaises(journal.JournalError):
            self.inspect(self.pending()[:-1])


if __name__ == "__main__":
    unittest.main()
