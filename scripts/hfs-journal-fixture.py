#!/usr/bin/env python3
"""Pure bytes for one narrow inert HFS journal control; no filesystem writes.

Format source: Apple HFS 124b970fd5390f1c2cd6f985478616a04f6eeb1f,
core/hfs_journal.{c,h} and lib_fsck_hfs/fsck_journal.{c,h}.
Not a general journal parser, image initializer or recovery implementation.
"""
import struct


class JournalError(ValueError):
    """Fixed errors only; never disclose image paths, identities or bytes."""


def check(condition, code):
    if not condition:
        raise JournalError(code)


def checksum(data):
    check(isinstance(data, (bytes, bytearray)) and len(data) <= 1 << 20,
          "journal_checksum_input_refused")
    value = 0
    for byte in data:
        value = ((value << 8) ^ (value + byte)) & 0xFFFFFFFF
    return value ^ 0xFFFFFFFF


def geometry(size, sequence):
    check(type(size) is int and 256 << 10 <= size <= 1 << 20 and size % 512 == 0,
          "journal_fixture_size_refused")
    check(type(sequence) is int and 0 < sequence < 1 << 24,
          "journal_fixture_sequence_refused")


def build(journal_bytes, sequence, writes=()):
    """Construct an empty ring or one checked, non-wrapping, <=2-write control."""
    geometry(journal_bytes, sequence)
    check(isinstance(writes, (list, tuple)) and len(writes) <= 2,
          "journal_fixture_write_budget_refused")
    entries, seen = [], set()
    for item in writes:
        check(isinstance(item, (list, tuple)) and len(item) == 2,
              "journal_fixture_write_refused")
        offset, data = item
        check(type(offset) is int and 512 <= offset < 1 << 63 and offset % 512 == 0
              and type(data) is bytes and len(data) == 512 and offset not in seen,
              "journal_fixture_write_refused")
        seen.add(offset)
        entries.append((offset, data))
    ring = bytearray(journal_bytes)
    end = 512
    if entries:
        transaction = bytearray(4096 + 512*len(entries))
        struct.pack_into("<HHIIIQII", transaction, 0,
                         255, len(entries)+1, len(transaction), 0, 3, 0, 0, sequence)
        for index, (offset, data) in enumerate(entries, 1):
            struct.pack_into("<QII", transaction, 16+16*index, offset//512, 512, checksum(data))
            transaction[4096+512*(index-1):4096+512*index] = data
        struct.pack_into("<I", transaction, 8, checksum(transaction[:32]))
        end += len(transaction)
        ring[512:end] = transaction
    struct.pack_into("<IIQQQIIII", ring, 0, 0x4A4E4C78, 0x12345678,
                     512, end, journal_bytes, 4096, 0, 512, sequence)
    struct.pack_into("<I", ring, 36, checksum(ring[:44]))
    return bytes(ring)


def inspect(data, *, image_bytes, journal_offset):
    """Return checked byte-offset writes; refuse every profile not generated above."""
    check(type(data) is bytes and 256 << 10 <= len(data) <= 1 << 20,
          "journal_fixture_input_refused")
    check(type(image_bytes) is int and image_bytes == 64 << 20
          and type(journal_offset) is int and journal_offset >= 1536
          and journal_offset % 512 == 0
          and journal_offset+len(data) <= image_bytes-1024,
          "journal_fixture_image_geometry_refused")
    magic, endian, start, end, size, block_list, supplied, sector, sequence = struct.unpack_from(
        "<IIQQQIIII", data)
    geometry(size, sequence)
    check(magic == 0x4A4E4C78 and endian == 0x12345678
          and size == len(data) and block_list == 4096 and sector == 512
          and start == 512 and end in (512, 512+4096+512, 512+4096+1024),
          "journal_fixture_header_refused")
    header = bytearray(data[:512])
    header[36:40] = bytes(4)
    check(checksum(header[:44]) == supplied and not any(header[48:]),
          "journal_fixture_header_checksum_or_padding_refused")
    check(not any(data[end:]), "journal_fixture_stale_ring_refused")
    if start == end:
        return []
    transaction = data[start:end]
    maximum, count, used, supplied, flags, pseudo, pseudo_size, txn_sequence = struct.unpack_from(
        "<HHIIIQII", transaction)
    check(maximum == 255 and 2 <= count <= 3 and used == len(transaction)
          and used == 4096+512*(count-1) and flags == 3
          and pseudo == pseudo_size == 0 and txn_sequence == sequence,
          "journal_fixture_transaction_geometry_refused")
    header = bytearray(transaction[:32])
    header[8:12] = bytes(4)
    check(checksum(header) == supplied, "journal_fixture_block_list_checksum_refused")
    check(not any(transaction[16+16*count:4096]),
          "journal_fixture_descriptor_padding_refused")
    writes, seen = [], set()
    for index in range(1, count):
        block, length, supplied = struct.unpack_from("<QII", transaction, 16+16*index)
        offset = block*512
        check(length == 512 and 512 <= offset <= image_bytes-512 and offset not in seen
              and not (offset < journal_offset+len(data) and journal_offset < offset+512),
              "journal_fixture_target_refused")
        payload = transaction[4096+512*(index-1):4096+512*index]
        check(len(payload) == 512 and checksum(payload) == supplied,
              "journal_fixture_payload_checksum_refused")
        writes.append((offset, payload))
        seen.add(offset)
    return writes
