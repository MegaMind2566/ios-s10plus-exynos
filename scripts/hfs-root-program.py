"""Compile accepted private source tables into bounded native HFS instructions.

No host paths from firmware names, image writes, payload copies or HFS CNIDs.
"""
import importlib.util
from pathlib import Path
import re
import struct

POLICY = "decoded-native-forks-inactive-attrs-parent-directory-v1"
MAX_ENTRIES, MAX_BYTES, NONE = 750000, 128 << 20, (1 << 32)-1
HEADER = struct.Struct(">8s6I5Q")
NODE = struct.Struct(">IIQBBH3I4I3IHH4I")
RANGE = struct.Struct(">IIQQ32s")
COMPONENTS = {"OS": 1, "SystemOS": 2, "AppOS": 3}
RESOURCE, DECMPFS, SYMLINK = "com.apple.ResourceFork", "com.apple.decmpfs", "com.apple.fs.symlink"


def _module(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


names, times = _module("hfs-ascii-names"), _module("hfs-time-projection")


def check(condition, code):
    if not condition:
        raise ValueError("hfs_root_program_"+code)


def uint(value, maximum=NONE):
    check(type(value) is int and 0 <= value <= maximum, "integer_refused")
    return value


def identity(row):
    check(isinstance(row, dict) and type(row.get("component")) is str
          and row["component"] in COMPONENTS, "component_refused")
    inode = uint(row.get("inode"), (1 << 60)-1)
    check(inode > 0, "source_inode_refused")
    return row["component"], inode


def metadata_projection(row):
    uid, gid = uint(row.get("uid")), uint(row.get("gid"))
    mode, flags = uint(row.get("posix_mode"), 65535), uint(row.get("bsd_flags"))
    kind = mode >> 12
    internal = uint(row.get("apfs_internal_flags"), (1 << 64)-1)
    xfields = uint(row.get("xfield_type_bits"), (1 << 64)-1)
    check(kind in (4, 8, 10) and flags in (0, 32) and internal in (32768, 278528, 294912)
          and not xfields & ~272 and row.get("finder_info_hex") == ""
          and uint(row.get("protection_class_raw")) == 0
          and uint(row.get("dstream_crypto_id_raw"), (1 << 64)-1) == 0,
          "unsupported_metadata_refused")
    seconds = times.project([row.get(field) for field in
                             ("create_ns", "mod_ns", "change_ns", "access_ns")],
                            policy=times.POLICY)["hfs_seconds"]
    return [mode, uid, gid, flags, *seconds, flags & ~32]


def compile_program(*, nodes, metadata, data, attributes, blob_sizes, policy=None,
                    max_entries=MAX_ENTRIES):
    check(type(policy) is str and policy == POLICY, "explicit_policy_required")
    check(type(max_entries) is int and 0 < max_entries <= MAX_ENTRIES, "budget_refused")
    check(isinstance(blob_sizes, (list, tuple)) and len(blob_sizes) == 5, "blob_list_refused")
    sizes = [uint(size, 64 << 30) for size in blob_sizes]
    check(sizes[1]+sizes[2] <= 8 << 30 and sizes[3] <= MAX_BYTES and sizes[4] <= 16 << 20,
          "blob_budget_refused")
    stats, projections = {}, {}
    for row in metadata:
        key = identity(row)
        check(key not in stats and len(stats) < max_entries, "stat_duplicate_or_budget_refused")
        projections[key] = metadata_projection(row)
        stats[key] = row

    ranges, coverage, files, attrs = [], [[] for _ in sizes], {}, {}

    def add_range(row, allowed_blobs, maximum):
        blob = uint(row.get("blob"), 4)
        offset, length = uint(row.get("offset"), 64 << 30), uint(row.get("size_bytes"), maximum)
        digest = row.get("sha256")
        check(blob in allowed_blobs and offset <= sizes[blob] and length <= sizes[blob]-offset
              and type(digest) is str and re.fullmatch("[0-9a-f]{64}", digest) is not None,
              "value_range_or_hash_refused")
        check(len(ranges) < MAX_ENTRIES, "value_budget_refused")
        index = len(ranges)
        ranges.append((blob, 0, offset, length, bytes.fromhex(digest)))
        coverage[blob].append((offset, length))
        return index

    for row in data:
        key = identity(row)
        check(key not in files, "duplicate_data_refused")
        files[key] = add_range(row, (0,), 16 << 30)
    for row in attributes:
        key, name = identity(row), row.get("name")
        check(type(name) is str and name in (RESOURCE, DECMPFS, SYMLINK),
              "attribute_name_refused")
        by_name = attrs.setdefault(key, {})
        check(name not in by_name, "duplicate_attribute_refused")
        if name == RESOURCE:
            index = add_range(row, (1, 2), 512 << 20)
        else:
            check(row.get("size_bytes") != 0, "empty_inline_attribute_refused")
            index = add_range(row, (3, 4) if name == DECMPFS else (3,), 65535)
        by_name[name] = index
    for blob, spans in enumerate(coverage):
        end = 0
        for offset, length in sorted(spans):
            check(offset == end, "source_gap_or_overlap_refused")
            end += length
        check(end == sizes[blob], "source_coverage_refused")

    paths, source_keys, regular, encoded, originals, arena = {}, set(), {}, [], [], bytearray()
    generated_count = 0

    def string(value, terminated=False):
        check(len(arena)+len(value)+terminated <= MAX_BYTES, "string_budget_refused")
        offset = len(arena)
        arena.extend(value)
        if terminated:
            arena.append(0)
        return offset

    for row in nodes:
        check(isinstance(row, dict) and len(encoded) < max_entries, "node_budget_or_shape_refused")
        path, kind = names._layout.checked_path(row.get("path")), row.get("kind")
        check(type(kind) is int and kind in (4, 8, 10) and path not in paths, "node_kind_or_duplicate_refused")
        index = len(encoded)
        parent_path, _, leaf = path.rpartition("/")
        if path == "/":
            check(not paths and kind == 4 and row.get("component") == "OS", "root_refused")
            parent, name_offset, name_length = NONE, NONE, 0
        else:
            parent_path = parent_path or "/"
            check(parent_path in paths and encoded[paths[parent_path]][4] == 4, "parent_refused")
            parent = paths[parent_path]
            names.project(leaf)
            name_offset, name_length = string(leaf.encode("ascii"), True), len(leaf)
        generated = row.get("component") is None
        if generated:
            check(path == "/private/preboot/Cryptexes" and kind == 4 and row.get("inode") == 0
                  and row.get("metadata_required") is True and parent != NONE
                  and encoded[parent][3] == COMPONENTS["OS"] and encoded[parent][-1] == 0,
                  "generated_directory_refused")
            inode, component, projected, key = 0, 0, encoded[parent][5:14], None
            check(projected[3] == 0, "generated_parent_flags_refused")
            generated_count += 1
        else:
            key = identity(row)
            check(key in projections, "stat_missing")
            projected = projections[key]
            inode, component = key[1], COMPONENTS[key[0]]
            check(projected[0] >> 12 == kind, "stat_kind_mismatch")
            source_keys.add(key)
        target_offset, target_length = NONE, 0
        data_ref = fork_ref = attr_ref = NONE
        if kind == 8:
            check(key in files, "data_missing")
            data_ref = files[key]
            check(uint(row.get("size_bytes"), 16 << 30) == ranges[data_ref][3], "file_size_mismatch")
            regular.setdefault(key, []).append(index)
        if kind == 10:
            target = row.get("link_target")
            check(type(target) is str and "\0" not in target, "symlink_refused")
            target = target.encode("utf-8")
            check(0 < len(target) <= 4096, "symlink_size_refused")
            target_offset, target_length = string(target), len(target)
        if key in attrs:
            fork_ref = attrs[key].get(RESOURCE, NONE)
            attr_ref = attrs[key].get(DECMPFS if kind == 8 else SYMLINK, NONE)
            if kind == 10 and attr_ref != NONE:
                check(ranges[attr_ref][3] in (target_length, target_length+1), "symlink_raw_size_mismatch")
        record = [parent, index, inode, component, kind, *projected,
                  name_offset, target_offset, name_length, target_length,
                  data_ref, fork_ref, attr_ref, int(generated)]
        encoded.append(record)
        originals.append(row)
        paths[path] = index
    check("/" in paths and source_keys == stats.keys() and set(files) == set(regular)
          and set(attrs) <= source_keys, "source_set_mismatch")
    for key, row in stats.items():
        by_name, kind = attrs.get(key, {}), projections[key][0] >> 12
        allowed = (RESOURCE, DECMPFS) if kind == 8 else ((SYMLINK,) if kind == 10 else ())
        counts = [uint(row.get(field), maximum) for field, maximum in
                  (("xattr_count", 64), ("compression_xattr_count", 1), ("resource_fork_count", 1))]
        check(set(by_name) <= set(allowed) and counts == [len(by_name), int(DECMPFS in by_name),
                                                        int(RESOURCE in by_name)]
              and bool(projections[key][3] & 32) == (DECMPFS in by_name)
              and bool(row["apfs_internal_flags"] & 16384) == (RESOURCE in by_name)
              and bool(row["apfs_internal_flags"] & 262144) == (DECMPFS in by_name),
              "attribute_count_or_representation_mismatch")
    for key, members in regular.items():
        canonical = min(members, key=lambda member: originals[member]["path"])
        for member in members:
            expected = None if member == canonical else originals[canonical]["path"]
            check(originals[member].get("alias_of") == expected, "source_alias_mismatch")
            encoded[member][1] = canonical
    total = HEADER.size+NODE.size*len(encoded)+RANGE.size*len(ranges)+len(arena)
    check(total <= MAX_BYTES, "program_byte_budget_refused")
    binary = bytearray(HEADER.pack(b"B2LHFS01", NODE.size, RANGE.size, len(encoded),
                                   len(ranges), len(arena), 1, *sizes))
    for record in encoded:
        binary.extend(NODE.pack(*record))
    for record in ranges:
        binary.extend(RANGE.pack(*record))
    binary.extend(arena)
    return bytes(binary), {
        "status": "NATIVE_ROOT_PROGRAM_COMPILED_READBACK_PENDING", "policy": POLICY,
        "nodes": len(encoded), "source_inodes": len(stats), "ranges": len(ranges),
        "string_bytes": len(arena), "program_bytes": total,
        "unique_regular_files": len(files), "ordinary_bytes": sizes[0],
        "raw_attribute_values": sum(map(len, attrs.values())),
        "resource_fork_bytes": sizes[1]+sizes[2],
        "native_hardlink_groups": sum(len(members) > 1 for members in regular.values()),
        "regular_hardlink_aliases": sum(len(members)-1 for members in regular.values()),
        "compression_flag_conversions": sum(bool(item[3] & 32) for item in projections.values()),
        "generated_parent_metadata_inheritances": generated_count,
        "populated_iOS_root_exists": False, "phone_access": False, "flash_clearance": "BLOCKED",
    }
