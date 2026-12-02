#!/usr/bin/env python3
"""Inspect only an ARM64e iOS 27.2 cache prefix, not its unread payloads."""

import hashlib
import struct


BASELINE_REGION_START = 0x180000000
BASELINE_REGION_BYTES = 0x180000000
PREFIX_BYTES = 65536
UINT64_MAX = 2**64 - 1


class CacheError(ValueError):
    pass


def check(condition, code):
    if not condition:
        raise CacheError(code)


def extent(start, size):
    check(0 <= start <= UINT64_MAX and 0 <= size <= UINT64_MAX - start, "cache_extent_overflow")
    return start + size


def inspect(prefix, file_bytes):
    check(456 <= len(prefix) <= PREFIX_BYTES and type(file_bytes) is int
          and len(prefix) <= file_bytes <= 16 * 1024**3, "cache_prefix_invalid")
    check(prefix[:16] == b"dyld_v1  arm64e".ljust(16, b"\0"), "cache_magic_invalid")
    mapping_offset, mapping_count = struct.unpack_from("<2I", prefix, 16)
    signature_offset, signature_bytes = struct.unpack_from("<2Q", prefix, 40)
    platform, flags = struct.unpack_from("<2I", prefix, 216)
    region_start, region_size, max_slide = struct.unpack_from("<3Q", prefix, 224)
    os_version = struct.unpack_from("<I", prefix, 364)[0]
    subcache_count = struct.unpack_from("<I", prefix, 396)[0]
    check(platform == 2 and not flags & (1 << 9) and os_version == 0x1B0200, "cache_identity_invalid")
    check(region_size > 0 and region_start % 4096 == region_size % 4096 == max_slide % 4096 == 0,
          "cache_region_invalid")
    region_end = extent(region_start, region_size)
    slid_end = extent(region_end, max_slide)
    check(mapping_count > 0 and 456 <= mapping_offset <= len(prefix) and mapping_offset % 8 == 0
          and mapping_count <= (len(prefix)-mapping_offset) // 32, "cache_mapping_table_invalid")
    mappings = []
    for index in range(mapping_count):
        address, size, offset, maximum, protection = struct.unpack_from("<3Q2I", prefix, mapping_offset+index*32)
        end = extent(address, size)
        check(size > 0 and address % 4096 == size % 4096 == offset % 4096 == 0
              and region_start <= address < end <= region_end and offset <= file_bytes
              and size <= file_bytes-offset and maximum <= 7 and protection & ~maximum == 0,
              "cache_mapping_invalid")
        mappings.append((address, end, offset, offset+size))
    for start, finish in ((0, 1), (2, 3)):
        spans = sorted((mapping[start], mapping[finish]) for mapping in mappings)
        check(all(left[1] <= right[0] for left, right in zip(spans, spans[1:])), "cache_mapping_overlap")
    check(signature_offset <= file_bytes and signature_bytes <= file_bytes-signature_offset,
          "cache_signature_extent_invalid")
    baseline_end = BASELINE_REGION_START + BASELINE_REGION_BYTES
    needed = slid_end - region_start
    return {
        "status": "HEADER_GEOMETRY_CHECKED", "prefix_bytes": len(prefix),
        "prefix_sha256": hashlib.sha256(prefix).hexdigest(), "file_bytes": file_bytes,
        "mapping_count": mapping_count, "subcache_count": subcache_count,
        "minimum_os": "27.2.0", "shared_region_start": region_start,
        "shared_region_bytes": region_size, "maximum_slide_bytes": max_slide,
        "declared_set_end": region_end, "maximum_slid_end": slid_end,
        "main_file_mapped_end": max(mapping[3] for mapping in mappings),
        "baseline_region_start": BASELINE_REGION_START, "baseline_region_bytes": BASELINE_REGION_BYTES,
        "fits_baseline_unslid": BASELINE_REGION_START <= region_start and region_end <= baseline_end,
        "fits_baseline_all_slides": BASELINE_REGION_START <= region_start and slid_end <= baseline_end,
        "required_region_bytes": needed, "required_region_gib_ceiling": (needed + 1024**3-1) // 1024**3,
        "all_subcache_mappings_verified": False, "signature_verified": False,
        "full_cache_verified": False, "kernel_modified": False, "kernel_runtime": "NOT_RUN",
        "flash_clearance": "BLOCKED",
    }
