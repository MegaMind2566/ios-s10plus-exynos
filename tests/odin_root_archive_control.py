"""Linux real-lib control; no handset, filesystem mount or proprietary input."""
import hashlib
import importlib.util
import io
from pathlib import Path
import struct
import unittest

SPEC = importlib.util.spec_from_file_location(
    "odin_root_archive", Path(__file__).resolve().parents[1] / "scripts/odin-root-archive.py")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class RootArchiveControl(unittest.TestCase):
    def setUp(self):
        self.payload = bytes(range(251)) * 6000 + b"\0" * (2 << 20)
        self.digest = hashlib.sha256(self.payload).hexdigest()

    def archive(self, **options):
        output = io.BytesIO()
        MODULE.pack(io.BytesIO(self.payload), len(self.payload), self.digest, output, **options)
        return output.getvalue()

    def test_real_roundtrip_and_stock_frame_flags(self):
        data = self.archive()
        self.assertEqual(MODULE.verify(io.BytesIO(data), len(self.payload), self.digest),
                         {"decoded_bytes": len(self.payload), "decoded_sha256": self.digest})
        self.assertEqual(data[512:518], b"\x04\x22\x4d\x18\x6c\x60")
        self.assertEqual(struct.unpack_from("<Q", data, 518)[0], len(self.payload))
        self.assertEqual(data[:16], b"userdata.img.lz4")

    def test_64_bit_content_size_in_actual_native_header(self):
        codec = MODULE.Codec()
        pieces = codec.encode(io.BytesIO(), 32 << 30)
        try:
            header = next(pieces)
            self.assertEqual(struct.unpack_from("<Q", header, 6)[0], 32 << 30)
        finally:
            pieces.close()

    def test_wrong_hash_and_short_source_refuse(self):
        for source, size, digest in [
                (self.payload, len(self.payload), "0" * 64),
                (self.payload[:-1], len(self.payload), self.digest)]:
            with self.assertRaises(ValueError):
                MODULE.pack(io.BytesIO(source), size, digest, io.BytesIO())

    def test_output_budget_and_invalid_limits_refuse(self):
        with self.assertRaises(ValueError):
            self.archive(compressed_limit=20)
        for size in [0, -1, True, (32 << 30)+1]:
            with self.assertRaises(ValueError):
                MODULE.pack(io.BytesIO(), size, self.digest, io.BytesIO())
        with self.assertRaises(ValueError):
            self.archive(compressed_limit=1 << 33)

    def test_corruption_truncation_extra_frame_and_padding_refuse(self):
        original = self.archive()
        for data in [original[:700], original+b"\0", original[:-1],
                     original[:520]+bytes([original[520] ^ 128])+original[521:],
                     original[:100]+b"X"+original[101:],
                     original[:-1]+b"X"]:
            with self.assertRaises((ValueError, OSError)):
                MODULE.verify(io.BytesIO(data), len(self.payload), self.digest)
        with self.assertRaises(ValueError):
            MODULE.verify(io.BytesIO(original), len(self.payload), "0" * 64)


if __name__ == "__main__":
    unittest.main()
