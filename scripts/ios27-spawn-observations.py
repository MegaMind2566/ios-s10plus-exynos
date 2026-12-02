#!/usr/bin/env python3
"""Strict metadata-only contracts for the fixed spawn-function experiment."""

import hashlib
import re
import struct


TARGETS = (
    "_posix_spawnattr_init", "_posix_spawn", "_posix_spawnattr_set_use_sec_transition_shims_np",
    "_posix_spawnattr_set_crash_count_np", "_posix_spawnattr_set_kqworklooplimit_ext",
    "_posix_spawnattr_set_conclavememlimit_ext", "_posix_spawnattr_set_launch_type_np",
)
CONTROL_WORDS = (0xf9400008, 0xb900b501, 0x29168901, 0x79015501, 0x3902c102,
                 0x52802001, 0xd2a00243, 0x3d800501, 0xd65f03c0)


class SpawnError(ValueError):
    pass


def check(condition, code):
    if not condition:
        raise SpawnError(code)


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def verify_control_object(data):
    """Verify native assembler output, without linking or executing the control."""
    code = "spawn_assembler_control_refused"
    check(32 <= len(data) <= 65536, code)
    magic, cpu, subtype, kind, count, size, _, _ = struct.unpack_from("<8I", data)
    check((magic, cpu, subtype, kind) == (0xfeedfacf, 0x100000c, 0, 1)
          and 0 < count <= 16 and size <= 4096 and 32+size <= len(data), code)
    position, controls = 32, []
    for _ in range(count):
        check(position+8 <= 32+size, code)
        cmd, length = struct.unpack_from("<II", data, position)
        check(length >= 8 and length % 8 == 0 and length <= 32+size-position, code)
        if cmd == 0x19:
            check(length >= 72, code)
            sections = struct.unpack_from("<I", data, position+64)[0]
            check(sections <= 16 and length == 72+sections*80, code)
            for index in range(sections):
                section = position+72+index*80
                if data[section:section+16].rstrip(b"\0") == b"__text":
                    check(data[section+16:section+32].rstrip(b"\0") == b"__TEXT", code)
                    span, offset = struct.unpack_from("<Q", data, section+40)[0], struct.unpack_from("<I", data, section+48)[0]
                    check(span == 4*len(CONTROL_WORDS) and offset <= len(data) and span <= len(data)-offset, code)
                    controls.append(bytes(data[offset:offset+span]))
        position += length
    expected = struct.pack("<" + "I"*len(CONTROL_WORDS), *CONTROL_WORDS)
    check(position == 32+size and controls == [expected], code)
    return {"instruction_words": len(CONTROL_WORDS), "text_sha256": hashlib.sha256(expected).hexdigest(),
            "object_sha256": hashlib.sha256(data).hexdigest(), "executed": False}


def validate_report(report):
    code = "spawn_report_invalid"
    keys = {"image_count", "mach_o_commands_sha256", "function_starts_sha256", "exports_sha256",
            "function_starts_count", "function_bytes_read", "functions", "control_flow_verified",
            "new_field_semantics_verified", "kernel_abi_modified", "apple_code_executed"}
    check(isinstance(report, dict) and set(report) == keys, code)
    check(integer(report["image_count"], 1, 8192) and integer(report["function_starts_count"], 1, 262144), code)
    check(all(digest(report[key]) for key in ("mach_o_commands_sha256", "function_starts_sha256", "exports_sha256")), code)
    check(all(report[key] is False for key in ("control_flow_verified", "new_field_semantics_verified",
                                               "kernel_abi_modified", "apple_code_executed")), code)
    functions = report["functions"]
    check(isinstance(functions, list) and len(functions) == len(TARGETS), code)
    total = 0
    for symbol, function in zip(TARGETS, functions):
        check(isinstance(function, dict) and set(function) == {
            "symbol", "bytes", "sha256", "vm_offset_from_image", "memory", "constants", "other_instruction_words"}, code)
        check(function["symbol"] == symbol and integer(function["bytes"], 4, 4096)
              and function["bytes"] % 4 == 0 and digest(function["sha256"])
              and integer(function["vm_offset_from_image"], 0, 7 << 30), code)
        words = function["bytes"] // 4
        memory, constants = function["memory"], function["constants"]
        check(isinstance(memory, list) and len(memory) <= 128 and isinstance(constants, list) and len(constants) <= 64, code)
        memory_words, constant_words = {}, set()
        for fact in memory:
            check(isinstance(fact, dict) and set(fact) == {"word", "load", "base", "register", "width", "offset"}, code)
            check(integer(fact["word"], 0, words-1) and type(fact["load"]) is bool
                  and integer(fact["base"], 0, 31) and integer(fact["register"], 0, 31)
                  and type(fact["width"]) is int and fact["width"] in (1, 2, 4, 8)
                  and integer(fact["offset"], -512, 32760) and fact["offset"] % fact["width"] == 0, code)
            previous = memory_words.setdefault(fact["word"], [])
            check(len(previous) < 2, code)
            if previous:
                first = previous[0]
                check(all(first[key] == fact[key] for key in ("load", "base", "width"))
                      and fact["offset"] == first["offset"]+first["width"], code)
            previous.append(fact)
        for fact in constants:
            check(isinstance(fact, dict) and set(fact) == {"word", "register", "width", "value"}, code)
            check(integer(fact["word"], 0, words-1) and integer(fact["register"], 0, 31)
                  and type(fact["width"]) is int and fact["width"] in (4, 8)
                  and integer(fact["value"], 0, (1 << (fact["width"]*8))-1)
                  and fact["word"] not in constant_words and fact["word"] not in memory_words, code)
            constant_words.add(fact["word"])
        check(integer(function["other_instruction_words"], 0, words)
              and function["other_instruction_words"] == words-len(memory_words)-len(constant_words), code)
        total += function["bytes"]
    check(integer(report["function_bytes_read"], 4, len(TARGETS)*4096) and report["function_bytes_read"] == total, code)
    return report
