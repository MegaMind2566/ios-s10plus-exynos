#!/usr/bin/env python3
"""Change only catalog-vector growth in the exact ownership-repaired verifier."""
import hashlib
import re

SOURCE_SHA256 = "4a3fefe1b71779d1a16ee4430e8346f7ae93f1fb1478b9efd16f02d1490f40f5"


class RepairError(ValueError):
    pass


def transform(source):
    if hashlib.sha256(source.encode("utf-8")).hexdigest() != SOURCE_SHA256:
        raise RepairError("verifier_array_source_digest_refused")
    if "hfs-verify-array.h" in source or "item_capacity" in source:
        raise RepairError("verifier_array_source_already_repaired")
    predicates = re.findall(r"require\([\s\S]*?\);", source)
    changes = (
        ('#include "hfs-verify-memory.h"', '#include "hfs-verify-array.h"'),
        ("size_t nitems;", "size_t nitems, item_capacity;"),
        ("c->items = hfs_verify_memory_realloc(&c->allocations, c->items, (c->nitems + 1) * sizeof(Item));",
         "c->items = hfs_verify_array_append(&c->allocations, c->items,\n"
         "                &c->item_capacity, c->nitems, sizeof(Item));"),
    )
    for before, after in changes:
        if source.count(before) != 1:
            raise RepairError("verifier_array_source_anchor_refused")
        source = source.replace(before, after, 1)
    if re.findall(r"require\([\s\S]*?\);", source) != predicates:
        raise RepairError("verifier_array_predicates_changed")
    return source
