"""Pure empty 16-MiB root-journal header; not a replay engine or file writer.

The original inert profile remains unchanged. The caller must independently
verify the complete zero ring, persist/read back this header, then update the JIB.
The pinned checksum excludes sequence; bind that separately to an expected value.
"""
import importlib.util
from pathlib import Path
import struct

JOURNAL_BYTES = 16 << 20
_spec = importlib.util.spec_from_file_location(
    "inert_journal_bytes", Path(__file__).with_name("hfs-journal-fixture.py"))
_inert = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_inert)


def sequence(value):
    if type(value) is not int or not 0 < value < 1 << 24:
        raise ValueError("root_journal_sequence_refused")
    return value


def build_header(journal_bytes, expected_sequence):
    if type(journal_bytes) is not int or journal_bytes != JOURNAL_BYTES:
        raise ValueError("root_journal_exact_profile_required")
    value = sequence(expected_sequence)
    header = bytearray(512)
    struct.pack_into("<IIQQQIIII", header, 0,
                     0x4a4e4c78, 0x12345678, 512, 512, JOURNAL_BYTES, 4096, 0, 512, value)
    struct.pack_into("<I", header, 36, _inert.checksum(header[:44]))
    return bytes(header)


def inspect_header(data, *, expected_sequence=None):
    value = sequence(expected_sequence)
    if type(data) is not bytes or len(data) != 512:
        raise ValueError("root_journal_header_shape_refused")
    magic, endian, start, end, size, block_list, supplied, sector, actual = struct.unpack_from(
        "<IIQQQIIII", data)
    if ((magic, endian, start, end, size, block_list, sector, actual) !=
            (0x4a4e4c78, 0x12345678, 512, 512, JOURNAL_BYTES, 4096, 512, value)
            or any(data[48:])):
        raise ValueError("root_journal_header_geometry_refused")
    header = bytearray(data[:44])
    header[36:40] = bytes(4)
    if _inert.checksum(header) != supplied:
        raise ValueError("root_journal_header_checksum_refused")
    return {"journal_bytes": JOURNAL_BYTES, "sequence": actual, "empty": True}
