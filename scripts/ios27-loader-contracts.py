#!/usr/bin/env python3
"""Pure bounded metadata inspection; never execute or rewrite an Apple input."""

import hashlib
import plistlib
import struct


# Owner-approved project parser budget, not an iOS or binary-plist format limit.
MAX_CACHE_OBJECTS = 100000


class ContractError(ValueError):
    def __init__(self, code, observations=None):
        super().__init__(code)
        self.observations = observations or {}


def check(condition, code, observations=None):
    if not condition:
        raise ContractError(code, observations)


def command_string(command, header_bytes):
    check(len(command) >= header_bytes, "macho_string_invalid")
    offset = struct.unpack_from("<I", command, 8)[0]
    check(header_bytes <= offset < len(command), "macho_string_invalid")
    end = command.find(b"\0", offset)
    check(offset < end <= offset + 1024, "macho_string_invalid")
    value = command[offset:end]
    check(all(32 <= byte < 127 for byte in value), "macho_string_invalid")
    return value


def version_string(value):
    return f"{value >> 16}.{value >> 8 & 255}.{value & 255}"


def inspect_macho(data, kind):
    check(kind in ("launchd", "dyld") and 32 <= len(data) <= 8 * 1024**2, "macho_header_invalid")
    magic, cpu, subtype, file_type, count, size, flags, reserved = struct.unpack_from("<8I", data)
    check(magic == 0xFEEDFACF and cpu == 0x100000C and subtype & 0xFFFFFF in (0, 2)
          and file_type == (2 if kind == "launchd" else 7)
          and 0 < count <= 4096 and count * 8 <= size <= len(data) - 32, "macho_header_invalid")
    segments, special, builds = [], {}, []
    dylibs, links_system, unixthreads = 0, False, 0
    at, end = 32, 32 + size
    for _ in range(count):
        check(at + 8 <= end, "macho_command_invalid")
        command, length = struct.unpack_from("<2I", data, at)
        check(8 <= length <= end - at and length % 8 == 0, "macho_command_invalid")
        raw = data[at:at+length]
        if command == 0x19:  # LC_SEGMENT_64, followed by section_64 entries.
            check(length >= 72, "macho_segment_invalid")
            _, _, name, vm, vm_size, offset, file_size, maximum, protection, sections, _ = \
                struct.unpack_from("<2I16s4Q4I", raw)
            check(sections <= 256 and length == 72 + 80 * sections
                  and vm_size <= 2**64 - 1 - vm and file_size <= vm_size
                  and offset <= len(data) and file_size <= len(data) - offset,
                  "macho_segment_invalid")
            segments.append((name.rstrip(b"\0"), vm, vm+vm_size, offset, offset+file_size, protection))
        elif command == 0x32:  # LC_BUILD_VERSION
            check(length >= 24, "macho_build_version_invalid")
            platform, minimum, sdk, tools = struct.unpack_from("<4I", raw, 8)
            check(platform == 2 and minimum > 0 and tools <= 64 and length == 24 + tools * 8,
                  "macho_build_version_invalid")
            builds.append((platform, minimum, sdk))
        elif command in (0xE, 0xF, 0x1D, 0x80000028, 0x80000034):
            check(command not in special, "macho_duplicate_command")
            if command in (0xE, 0xF):
                check(command_string(raw, 12) == b"/usr/lib/dyld", "macho_dylinker_invalid")
                special[command] = True
            elif command == 0x80000028:
                check(length == 24 and kind == "launchd", "macho_entry_invalid")
                special[command] = struct.unpack_from("<Q", raw, 8)[0]
            else:
                check(length == 16, "macho_linkedit_invalid")
                offset, blob_size = struct.unpack_from("<2I", raw, 8)
                check(0 < blob_size <= len(data) and offset <= len(data) - blob_size,
                      "macho_linkedit_invalid")
                special[command] = blob_size
        elif command in (0xC, 0x80000018, 0x8000001F, 0x80000023):
            links_system |= command_string(raw, 24) == b"/usr/lib/libSystem.B.dylib"
            dylibs += 1
        elif command == 0x5:  # LC_UNIXTHREAD; state is not decoded by this inspector.
            check(length >= 16, "macho_command_invalid")
            unixthreads += 1
        at += length
    check(at == end and 0 < len(segments) <= 64 and len(builds) == 1, "macho_table_invalid")
    check(len({segment[0] for segment in segments}) == len(segments), "macho_segment_invalid")
    for start, finish in ((1, 2), (3, 4)):
        spans = sorted((s[start], s[finish]) for s in segments if s[finish] > s[start])
        check(all(left[1] <= right[0] for left, right in zip(spans, spans[1:])), "macho_segment_overlap")
    check((0xE in special) == (kind == "launchd") and (0xF in special) == (kind == "dyld"),
          "macho_dylinker_invalid")
    if kind == "launchd":
        entry = special.get(0x80000028)
        check(entry is not None and any(s[0] == b"__TEXT" and s[5] & 4
                                       and s[3] <= entry < s[4] for s in segments), "macho_entry_invalid")
    return {
        "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "file_type": file_type, "cpu_subtype": "ARM64E" if subtype & 0xFFFFFF == 2 else "ARM64_ALL",
        "load_command_count": count, "load_command_bytes": size, "segment_count": len(segments),
        "platform": builds[0][0], "minimum_os": version_string(builds[0][1]),
        "sdk": version_string(builds[0][2]), "loads_expected_dyld": 0xE in special,
        "dylib_load_count": dylibs, "links_libSystem": links_system,
        "chained_fixups_present": 0x80000034 in special,
        "code_signature_bytes": special.get(0x1D, 0), "signature_verified": False,
        "unixthread_command_count": unixthreads, "thread_state_decoded": False,
        "execution": "NOT_RUN", "abi_compatibility": "NOT_CHECKED", "flash_clearance": "BLOCKED",
    }


def inspect_launch_cache(data):
    check(40 <= len(data) <= 4 * 1024**2 and data.startswith(b"bplist00"),
          "launch_cache_header_invalid")
    offset_size, ref_size, objects, top, table = struct.unpack_from(">6xBB3Q", data, len(data)-32)
    observed = {
        "file_bytes": len(data), "offset_integer_bytes": offset_size, "reference_integer_bytes": ref_size,
        "object_count": objects, "root_object_index": top, "offset_table_offset": table,
        "offset_width_valid": offset_size in (1, 2, 4, 8),
        "reference_width_valid": ref_size in (1, 2, 4, 8),
        "object_count_within_ceiling": 0 < objects <= MAX_CACHE_OBJECTS,
        "root_index_valid": 0 <= top < objects, "table_start_within_file": 8 <= table <= len(data)-32,
        "entries_fit_before_trailer": objects * offset_size <= len(data)-32-table,
    }
    check(offset_size in (1, 2, 4, 8) and ref_size in (1, 2, 4, 8)
          and 0 <= top < objects <= MAX_CACHE_OBJECTS and 8 <= table <= len(data)-32
          and objects * offset_size <= len(data)-32-table, "launch_cache_table_invalid", observed)
    try:
        cache = plistlib.loads(data, fmt=plistlib.FMT_BINARY)
    except (ValueError, OverflowError, RecursionError, plistlib.InvalidFileException):
        raise ContractError("launch_cache_parse_failed") from None
    pending, visited = [(cache, 0)], 0
    while pending:
        value, depth = pending.pop()
        visited += 1
        check(depth <= 32 and visited <= 100000, "launch_cache_structure_invalid")
        if isinstance(value, dict):
            check(all(isinstance(key, str) and 0 < len(key) <= 1024 and "\0" not in key for key in value),
                  "launch_cache_structure_invalid")
            pending.extend((child, depth+1) for child in value.values())
        elif isinstance(value, list):
            pending.extend((child, depth+1) for child in value)
    check(isinstance(cache, dict), "launch_cache_structure_invalid")
    daemons, agents = cache.get("LaunchDaemons"), cache.get("LaunchAgents", {})
    check(isinstance(daemons, dict) and 0 < len(daemons) <= 4096
          and isinstance(agents, dict) and len(agents) <= 4096
          and all(isinstance(job, dict) for job in (*daemons.values(), *agents.values())),
          "launch_cache_structure_invalid")
    check("/System/Library/LaunchDaemons/dev.b2l.system-app-bootstrap-v2.plist" not in daemons,
          "launch_cache_owned_job_present")
    return {
        "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
        "declared_object_count": objects, "daemon_count": len(daemons), "agent_count": len(agents),
        "modified": False, "signature_verified": False, "handoff_compatibility": "NOT_CHECKED",
        "flash_clearance": "BLOCKED",
    }
