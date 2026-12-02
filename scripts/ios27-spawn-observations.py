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
LEAF_CONTROL_WORDS = (0xb40000c0, 0xf9400008, 0xb4000088, 0x52800000,
                      0x29168901, 0xd65f03c0, 0x528002c0, 0xd65f03c0)
SECURITY_WRAPPER_SHA256 = "6b3d1d8f2a7a71ef76cff191627df15efa64824073ffbf163ded62be400466ab"


class SpawnError(ValueError):
    pass


def check(condition, code):
    if not condition:
        raise SpawnError(code)


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def digest(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _control_text(data):
    """Read only the bounded original control's __text, without executing it."""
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
                    check(0 < span <= 4096 and span % 4 == 0
                          and offset <= len(data) and span <= len(data)-offset, code)
                    controls.append(bytes(data[offset:offset+span]))
        position += length
    check(position == 32+size and len(controls) == 1, code)
    return controls[0]


def verify_control_object(data, words=CONTROL_WORDS):
    expected = struct.pack("<" + "I"*len(words), *words)
    check(_control_text(data) == expected, "spawn_assembler_control_refused")
    return {"instruction_words": len(words), "text_sha256": hashlib.sha256(expected).hexdigest(),
            "object_sha256": hashlib.sha256(data).hexdigest(), "executed": False}


def inspect_security_control_object(data):
    text = _control_text(data)
    digest = hashlib.sha256(text).hexdigest()
    return {
        "text_bytes": len(text), "text_sha256": digest, "object_sha256": hashlib.sha256(data).hexdigest(),
        "reference_wrapper_sha256": SECURITY_WRAPPER_SHA256,
        "actual_wrapper_text_identical": len(text) == 60 and digest == SECURITY_WRAPPER_SHA256,
        "modern_kernel_policy_bits_verified": False, "executed": False,
    }


def validate_report(report):
    code = "spawn_report_invalid"
    keys = {"image_count", "mach_o_commands_sha256", "function_starts_sha256", "exports_sha256",
            "function_starts_count", "function_bytes_read", "functions", "control_flow_verified",
            "new_field_semantics_verified", "kernel_abi_modified", "apple_code_executed"}
    check(isinstance(report, dict) and keys <= set(report) <= keys | {"setter_catalog"}, code)
    if "setter_catalog" in report:
        validate_catalog(report["setter_catalog"])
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
    if "setter_catalog" in report:
        check(total+report["setter_catalog"]["function_bytes_read"] <= 128 << 10, code)
    return report


def validate_catalog(report):
    code = "spawn_catalog_report_invalid"
    check(isinstance(report, dict) and set(report) == {
        "selected_prefix", "setter_count", "function_bytes_read", "leaf_patterns_verified",
        "new_field_semantics_verified", "setters"}, code)
    check(report["selected_prefix"] == "_posix_spawnattr_set"
          and integer(report["setter_count"], 1, 96) and report["new_field_semantics_verified"] is False, code)
    setters = report["setters"]
    check(isinstance(setters, list) and len(setters) == report["setter_count"], code)
    names, total, proved = [], 0, 0
    for setter in setters:
        check(isinstance(setter, dict) and set(setter) == {
            "symbol", "bytes", "sha256", "leaf_pattern_verified", "argument_stores"}, code)
        name, stores, verified = setter["symbol"], setter["argument_stores"], setter["leaf_pattern_verified"]
        check(isinstance(name, str) and len(name) <= 128 and re.fullmatch(r"_posix_spawnattr_set[A-Za-z0-9_]+", name)
              and integer(setter["bytes"], 4, 4096) and setter["bytes"] % 4 == 0
              and digest(setter["sha256"]) and type(verified) is bool and isinstance(stores, list), code)
        if verified:
            check(setter["bytes"] == 32 and 1 <= len(stores) <= 2, code)
        else:
            check(stores == [], code)
        for index, store in enumerate(stores):
            check(isinstance(store, dict) and set(store) == {"argument", "offset", "width"}, code)
            check(type(store["argument"]) is int and store["argument"] == index+1
                  and type(store["width"]) is int and store["width"] in (1, 2, 4, 8)
                  and integer(store["offset"], 0, 256-store["width"])
                  and store["offset"] % store["width"] == 0, code)
        if len(stores) == 2:
            check(stores[0]["width"] in (4, 8) and stores[1]["width"] == stores[0]["width"]
                  and stores[1]["offset"] == stores[0]["offset"]+stores[0]["width"], code)
        names.append(name)
        total += setter["bytes"]
        proved += int(verified)
    check(names == sorted(set(names)) and integer(report["function_bytes_read"], 4, 128 << 10)
          and report["function_bytes_read"] == total and integer(report["leaf_patterns_verified"], 0, len(setters))
          and report["leaf_patterns_verified"] == proved, code)
    return report
