#!/usr/bin/env python3
"""Planning-only HFSX names for the measured all-ASCII namespace; no writes."""
import importlib.util
from pathlib import Path


_spec = importlib.util.spec_from_file_location(
    "hfs_names_root_layout", Path(__file__).with_name("ios27-root-layout.py"))
_layout = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_layout)


class NameProjectionError(ValueError):
    """Fixed errors only: never disclose a private name or source identity."""


def check(condition, code):
    if not condition:
        raise NameProjectionError(code)


def project(name):
    """Return (POSIX-presentation, actual-catalog-key) UTF-16BE bytes.

    The pinned XNU utf8_decodestr(..., altslash=':') and the writer's
    catalogKeyWrite convert POSIX colon to catalog slash. Do not feed the
    actual-disk key into an importer expecting its in-memory POSIX name.
    """
    check(type(name) is str and name.isascii() and 0 < len(name) <= 255
          and name not in (".", "..") and "/" not in name and "\0" not in name,
          "hfs_ascii_name_profile_refused")
    return name.encode("utf-16-be"), name.replace(":", "/").encode("utf-16-be")


def audit(records, *, max_entries=_layout.MAX_ENTRIES):
    check(type(max_entries) is int and 0 < max_entries <= _layout.MAX_ENTRIES,
          "hfs_ascii_name_budget_refused")
    paths, keys = {}, set()
    leaf_count = colon_count = maximum = 0
    for record in records:
        check(isinstance(record, dict) and len(paths) < max_entries,
              "hfs_ascii_name_record_or_budget_refused")
        path, kind = _layout.checked_path(record.get("path")), record.get("kind")
        check(type(kind) is int and kind in (4, 8, 10) and path not in paths,
              "hfs_ascii_name_kind_or_duplicate_refused")
        parent, _, name = path.rpartition("/")
        if path == "/":
            check(not paths and kind == 4, "hfs_ascii_name_root_refused")
        else:
            check(paths.get(parent or "/") == 4, "hfs_ascii_name_parent_refused")
            _, disk = project(name)
            key = (parent or "/", disk)
            check(key not in keys, "hfs_ascii_name_projected_collision")
            keys.add(key)
            leaf_count += 1
            colon_count += ":" in name
            maximum = max(maximum, len(disk)//2)
        paths[path] = kind
    check("/" in paths, "hfs_ascii_name_root_refused")
    return {
        "entries": len(paths), "leaf_names": leaf_count, "colon_leaf_names": colon_count,
        "maximum_catalog_utf16_units": maximum, "projected_key_collisions": 0,
        "all_names_fit_measured_ascii_profile": True, "non_ascii_supported": False,
        "metadata_applied": False, "native_copier_verified": False, "flash_clearance": "BLOCKED",
    }
