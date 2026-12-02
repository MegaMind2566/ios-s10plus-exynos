#!/usr/bin/env python3
"""Bounded FAT32/BSD-ar member-header inspection; no extraction or execution."""

import hashlib
import re
import struct


ARM64 = 0x0100000C
PROFILES = (
    "InstrProfiling", "InstrProfilingBuffer", "InstrProfilingPlatformDarwin",
    "InstrProfilingWriter", "InstrProfilingInternal", "InstrProfilingVersionVar",
)


class ArchiveError(Exception):
    """Fixed diagnostic only; never archive names, bytes or paths."""


def arm64_slice(data):
    if not 8 <= len(data) <= 67108864:
        raise ArchiveError("invalid_archive_size")
    if data.startswith(b"!<arch>\n"):
        return data
    # Pinned XNU EXTERNAL_HEADERS/mach-o/fat.h: FAT32 headers are big-endian.
    if data[:4] != b"\xca\xfe\xba\xbe":
        raise ArchiveError("unsupported_archive_container")
    count = struct.unpack_from(">I", data, 4)[0]
    if not 1 <= count <= 16 or 8 + count * 20 > len(data):
        raise ArchiveError("invalid_fat_table")
    ranges, identities, selected = [], set(), []
    for index in range(count):
        cpu, subtype, offset, size, align = struct.unpack_from(">5I", data, 8 + index * 20)
        if ((cpu, subtype) in identities or offset < 8 + count * 20 or size < 8
                or offset + size > len(data) or align > 30 or offset % (1 << align)):
            raise ArchiveError("invalid_fat_slice")
        identities.add((cpu, subtype))
        if any(offset < end and start < offset + size for start, end in ranges):
            raise ArchiveError("overlapping_fat_slices")
        ranges.append((offset, offset + size))
        if cpu == ARM64 and subtype == 0:
            selected.append(data[offset:offset + size])
    if len(selected) != 1:
        raise ArchiveError("generic_arm64_slice_missing")
    return selected[0]


def check_object(body):
    # Pinned XNU loader.h: mach_header_64 / MH_MAGIC_64 / MH_OBJECT.
    if len(body) < 32:
        raise ArchiveError("truncated_macho_object")
    magic, cpu, subtype, kind, commands, command_bytes, flags, reserved = struct.unpack_from("<8I", body)
    if magic != 0xFEEDFACF or cpu != ARM64 or subtype != 0 or kind != 1:
        raise ArchiveError("not_generic_arm64_object")
    end = 32 + command_bytes
    if commands > 1024 or end > len(body) or commands * 8 > command_bytes:
        raise ArchiveError("invalid_macho_commands")
    cursor = 32
    for unused in range(commands):
        if cursor + 8 > end:
            raise ArchiveError("invalid_macho_commands")
        command, size = struct.unpack_from("<2I", body, cursor)
        if size < 8 or size % 8 or cursor + size > end:
            raise ArchiveError("invalid_macho_commands")
        cursor += size
    if cursor != end:
        raise ArchiveError("invalid_macho_commands")


def inspect(data):
    data = arm64_slice(data)
    if not data.startswith(b"!<arch>\n"):
        raise ArchiveError("selected_slice_not_archive")
    cursor, members, objects = 8, 0, 0
    index_present = False
    profiles = {name: False for name in PROFILES}
    while cursor < len(data):
        if members >= 4096 or cursor + 60 > len(data):
            raise ArchiveError("invalid_archive_member")
        header = data[cursor:cursor + 60]
        size_text = header[48:58].strip()
        if header[58:60] != b"`\n" or re.fullmatch(rb"[0-9]{1,10}", size_text) is None:
            raise ArchiveError("invalid_archive_member")
        size = int(size_text)
        start, end = cursor + 60, cursor + 60 + size
        if end > len(data):
            raise ArchiveError("truncated_archive_member")
        name = header[:16].rstrip(b" ")
        body = data[start:end]
        if name.startswith(b"#1/"):
            length = name[3:]
            if re.fullmatch(rb"[0-9]{1,3}", length) is None or not 1 <= int(length) <= min(256, size):
                raise ArchiveError("invalid_archive_name")
            length = int(length)
            name, body = body[:length].rstrip(b"\0"), body[length:]
        else:
            name = name.removesuffix(b"/")
        if name in (b"__.SYMDEF", b"__.SYMDEF SORTED", b"__.SYMDEF_64", b"__.SYMDEF_64 SORTED"):
            index_present = True
        else:
            if re.fullmatch(rb"[A-Za-z0-9_.$+-]{1,256}", name) is None:
                raise ArchiveError("invalid_archive_name")
            check_object(body)
            objects += 1
            for profile in PROFILES:
                if name in ((profile + ".o").encode(), (profile + ".c.o").encode()):
                    profiles[profile] = True
        members += 1
        cursor = end + (end % 2)
        if cursor > len(data) or (end % 2 and data[end:cursor] not in (b"\n", b"\0")):
            raise ArchiveError("invalid_archive_padding")
    if objects == 0:
        raise ArchiveError("archive_has_no_objects")
    return {
        "slice_sha256": hashlib.sha256(data).hexdigest(),
        "object_count": objects, "all_objects_arm64_all": True,
        "symbol_index_present": index_present, "profile_objects": profiles,
    }
