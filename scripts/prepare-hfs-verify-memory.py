#!/usr/bin/env python3
"""Transform only the hash-pinned private HFS verifier's allocation ownership."""
import hashlib
import re

SOURCE_SHA256 = "c99436effd830264b02c64f794b5bd51612b9919d3fcf97fd34469eb935df6fa"


class RepairError(ValueError):
    pass


def once(source, old, new):
    if source.count(old) != 1:
        raise RepairError("verifier_source_anchor_refused")
    return source.replace(old, new)


def transform(source):
    if hashlib.sha256(source.encode("utf-8")).hexdigest() != SOURCE_SHA256:
        raise RepairError("verifier_source_digest_refused")
    if "hfs-verify-memory.h" in source or "HfsVerifyMemory" in source:
        raise RepairError("verifier_source_already_repaired")
    original_predicates = re.findall(r"require\([\s\S]*?\);", source)
    source = once(source, "#include <unistd.h>\n",
                  '#include <unistd.h>\n#include "hfs-verify-memory.h"\n')
    source = once(source, "size_t nitems;\n} Check;",
                  "size_t nitems;\n    HfsVerifyMemory allocations;\n} Check;")
    root = "Check *c = calloc(1, sizeof(Check));"
    source = once(source, root, "HFS_ROOT_CONTEXT_ALLOCATION")
    source = once(source, "    free(c);\n", "HFS_ROOT_CONTEXT_RELEASE\n")
    for function, expected in (("malloc", 3), ("calloc", 3), ("realloc", 3), ("free", 16)):
        pattern = rf"\b{function}\("
        if len(re.findall(pattern, source)) != expected:
            raise RepairError("verifier_allocation_shape_refused")
        source = re.sub(pattern, f"hfs_verify_memory_{function}(&c->allocations, ", source)
    source = once(source, "HFS_ROOT_CONTEXT_ALLOCATION", root)
    source = once(source, "HFS_ROOT_CONTEXT_RELEASE\n",
                  "    hfs_verify_memory_cleanup(&c->allocations);\n    free(c);\n")
    if re.findall(r"require\([\s\S]*?\);", source) != original_predicates:
        raise RepairError("verifier_predicates_changed")
    return source
