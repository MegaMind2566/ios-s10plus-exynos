#!/usr/bin/env python3
"""Compose a private root namespace plan; never create a filesystem or copy data."""
from collections import deque

MAX_ENTRIES = 750000
COMPONENTS = ("OS", "SystemOS", "AppOS")
MOUNTS = {"SystemOS": "/private/preboot/Cryptexes/OS",
          "AppOS": "/private/preboot/Cryptexes/App"}


class PlanError(ValueError):
    """Fixed errors only: do not expose private paths or inode identifiers."""


def check(condition, code):
    if not condition:
        raise PlanError(code)


def string_bytes(value):
    check(isinstance(value, str), "root_layout_string_refused")
    try:
        return len(value.encode("utf-8"))
    except UnicodeError:
        raise PlanError("root_layout_string_refused") from None


def checked_path(value):
    check(0 < string_bytes(value) <= 4096 and value.startswith("/") and "\0" not in value,
          "root_layout_path_refused")
    parts = value[1:].split("/") if value != "/" else []
    check(len(parts) <= 64 and all(part not in ("", ".", "..") and string_bytes(part) <= 255
                                  for part in parts), "root_layout_path_refused")
    return value


def physical_nodes(component, records, max_entries):
    nodes, identities = {}, {}
    for record in records:
        check(isinstance(record, dict), "root_layout_record_refused")
        path = checked_path(record.get("path"))
        inode, kind = record.get("inode"), record.get("kind")
        check(type(inode) is int and 0 < inode < 1 << 60 and type(kind) is int and kind in (4, 8, 10),
              "root_layout_inode_or_kind_refused")
        check(len(nodes) < max_entries, "root_layout_entry_budget_refused")
        check(path not in nodes, "root_layout_duplicate_path")
        parent = path.rpartition("/")[0] or "/"
        check((path == "/" and not nodes and kind == 4) or
              (path != "/" and parent in nodes and nodes[parent]["kind"] == 4),
              "root_layout_physical_parent_refused")
        node = {"component": component, "inode": inode, "kind": kind}
        if kind == 8:
            size = record.get("size_bytes", 0)
            check(type(size) is int and 0 <= size <= 16 * 1024**3, "root_layout_file_size_refused")
            node["size_bytes"] = size
        if kind == 10:
            target = record.get("link_target")
            check(0 < string_bytes(target) <= 4096 and "\0" not in target, "root_layout_symlink_refused")
            node["link_target"] = target
        identity = {key: value for key, value in node.items() if key != "component"}
        check(inode not in identities or (kind != 4 and identities[inode] == identity),
              "root_layout_inode_conflict")
        identities[inode], nodes[path] = identity, node
    check("/" in nodes, "root_layout_root_missing")
    return nodes


def resolve_image_path(nodes, path):
    """Resolve image links lexically, without consulting the host filesystem."""
    parts, done, links = deque(checked_path(path)[1:].split("/")), [], 0
    while parts:
        part = parts.popleft()
        if part in ("", "."):
            continue
        if part == "..":
            check(bool(done), "root_layout_symlink_escape")
            done.pop()
            continue
        candidate = "/" + "/".join([*done, part])
        check(string_bytes(candidate) <= 4096, "root_layout_path_refused")
        node = nodes.get(candidate)
        if node and node["kind"] == 10:
            links += 1
            check(links <= 40, "root_layout_symlink_cycle")
            target = node["link_target"]
            if target.startswith("/"):
                done = []
            parts.extendleft(reversed(target.split("/")))
            continue
        check(not parts or node is None or node["kind"] == 4, "root_layout_file_parent_refused")
        done.append(part)
    return "/" + "/".join(done)


def compose(inventories, *, max_entries=MAX_ENTRIES):
    check(set(inventories) == set(COMPONENTS) and type(max_entries) is int
          and 0 < max_entries <= MAX_ENTRIES, "root_layout_inputs_refused")
    sources = {name: physical_nodes(name, inventories[name], max_entries) for name in COMPONENTS}
    nodes = {path: dict(node) for path, node in sources["OS"].items()}
    required = []

    def add(path, node):
        checked_path(path)
        check(path not in nodes, "root_layout_destination_conflict")
        check(len(nodes) < max_entries, "root_layout_entry_budget_refused")
        parent = path.rpartition("/")[0] or "/"
        check(parent in nodes and nodes[parent]["kind"] == 4, "root_layout_parent_missing")
        nodes[path] = dict(node)

    for anchor in ("/private", "/private/preboot"):
        check(anchor in nodes and nodes[anchor]["kind"] == 4, "root_layout_anchor_refused")
    container = "/private/preboot/Cryptexes"
    if container not in nodes:
        add(container, {"kind": 4, "component": None, "inode": 0, "metadata_required": True})
        required.append(container)
    check(nodes[container]["kind"] == 4, "root_layout_anchor_refused")
    for component, prefix in MOUNTS.items():
        for path, node in sources[component].items():
            add(prefix + (path if path != "/" else ""), node)

    fallbacks = 0
    for component in MOUNTS:
        for path, node in sources[component].items():
            if path == "/":
                continue
            # Preserve even broken OS-root symlinks, never replace them.
            if node["kind"] != 4 and path in nodes and nodes[path]["kind"] == 10:
                continue
            destination = resolve_image_path(nodes, path)
            if destination in nodes:
                check(node["kind"] != 4 or nodes[destination]["kind"] == 4,
                      "root_layout_directory_conflict")
                continue
            add(destination, node)
            fallbacks += 1

    canonical, unique_bytes, aliases = {}, 0, 0
    for path in sorted(nodes):
        node = nodes[path]
        if node["kind"] != 8:
            continue
        identity = (node["component"], node["inode"])
        if identity in canonical:
            node["alias_of"] = canonical[identity]
            aliases += 1
        else:
            canonical[identity] = path
            unique_bytes += node["size_bytes"]
            check(unique_bytes <= 64 * 1024**3, "root_layout_payload_budget_refused")
    return nodes, {
        "entries": len(nodes), "fallback_entries_added": fallbacks,
        "regular_hardlink_aliases": aliases, "unique_regular_files": len(canonical),
        "unique_regular_logical_bytes": unique_bytes, "required_directory_metadata": required,
        "ownership_metadata_complete": False, "xattr_metadata_complete": False,
        "all_file_contents_hashed": False, "copy_fidelity_verified": False,
        "populated_root_exists": False, "flash_clearance": "BLOCKED",
    }
