#!/usr/bin/env python3
"""Read a narrow fresh HFSX fixture profile; never initialize, repair or flash."""

import struct


class FixtureError(ValueError):
    pass


def check(condition, code):
    if not condition:
        raise FixtureError(code)


def inspect(stream, image_bytes):
    check(type(image_bytes) is int and 16 << 20 <= image_bytes <= 64 << 30,
          "fixture_image_size_refused")

    def read(offset, length):
        check(0 < length <= 512 and 0 <= offset <= image_bytes
              and length <= image_bytes-offset, "fixture_read_bounds_refused")
        stream.seek(offset)
        data = stream.read(length)
        check(len(data) == length, "fixture_short_read")
        return data

    header = read(1024, 512)
    check(header == read(image_bytes-1024, 512), "fixture_alternate_header_mismatch")
    signature, version, attributes, _, jib_block = struct.unpack_from(">HHIII", header)
    check(signature == 0x4858 and version == 5, "fixture_hfsx_signature_refused")
    check(attributes & 0x2100 == 0x2100 and attributes & 0xC880 == 0,
          "fixture_unmounted_journaled_state_refused")
    block_size, blocks, free_blocks = struct.unpack_from(">III", header, 40)
    check(512 <= block_size <= 1 << 20 and block_size & (block_size-1) == 0
          and blocks > 0 and free_blocks <= blocks
          and blocks*block_size == image_bytes, "fixture_raw_geometry_refused")
    catalog_size, _, catalog_blocks = struct.unpack_from(">QII", header, 272)
    catalog_start, catalog_extent_blocks = struct.unpack_from(">II", header, 288)
    check(catalog_start > 0 and catalog_extent_blocks == catalog_blocks > 0
          and not any(header[296:352]) and 512 <= catalog_size <= catalog_blocks*block_size
          and catalog_start+catalog_blocks <= blocks, "fixture_catalog_fork_refused")
    catalog_offset, catalog_end = catalog_start*block_size, (catalog_start+catalog_blocks)*block_size
    check(catalog_offset >= 1536 and catalog_end <= image_bytes-1024,
          "fixture_catalog_reserved_sector_overlap")
    catalog = read(catalog_offset, 512)
    node_size = struct.unpack_from(">H", catalog, 14+18)[0]
    check(catalog[8] == 1 and struct.unpack_from(">H", catalog, 10)[0] >= 1
          and 512 <= node_size <= 32768 and node_size & (node_size-1) == 0
          and node_size <= catalog_size and catalog[14+37] == 0xBC,
          "fixture_binary_catalog_comparison_refused")
    check(0 < jib_block < blocks, "fixture_journal_info_block_refused")
    jib_offset = jib_block*block_size
    check(jib_offset >= 1536 and jib_offset+block_size <= image_bytes-1024,
          "fixture_journal_info_reserved_sector_overlap")
    jib = read(jib_offset, 180)
    flags = struct.unpack_from(">I", jib)[0]
    journal_offset, journal_size = struct.unpack_from(">QQ", jib, 36)
    check(flags == 5, "fixture_fresh_uninitialized_internal_journal_required")
    check(journal_offset >= block_size and journal_offset % block_size == 0
          and 512 <= journal_size <= image_bytes and journal_size % 512 == 0
          and journal_offset+journal_size <= image_bytes-1024,
          "fixture_journal_extent_refused")
    journal_end, jib_end = journal_offset+journal_size, jib_offset+block_size
    overlaps = lambda a, b, c, d: a < d and c < b
    check(not overlaps(journal_offset, journal_end, jib_offset, jib_end)
          and not overlaps(journal_offset, journal_end, catalog_offset, catalog_end)
          and not overlaps(jib_offset, jib_end, catalog_offset, catalog_end),
          "fixture_journal_metadata_overlap")
    check(not any(read(journal_offset, 512)), "fixture_uninitialized_journal_first_sector_nonzero")
    return {
        "status": "FRESH_HFSX_GEOMETRY_WITH_JOURNAL_INIT_REQUIRED",
        "image_bytes": image_bytes, "block_bytes": block_size, "total_blocks": blocks,
        "free_blocks": free_blocks, "catalog_node_bytes": node_size,
        "binary_catalog_comparison": True, "primary_alternate_headers_match": True,
        "internal_journal_bytes": journal_size, "journal_info_flags": flags,
        "zero_journal_first_sector": True, "journal_initialized": False,
        "all_catalog_records_verified": False, "filesystem_mounted": False,
        "populated_root_exists": False, "phone_access": False, "flash_clearance": "BLOCKED",
    }
