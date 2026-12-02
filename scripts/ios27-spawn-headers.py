#!/usr/bin/env python3
"""Read fixed installed SDK header metadata, never source text or Apple code."""

import hashlib
import importlib.util
import json
from pathlib import Path
import re

SPEC = importlib.util.spec_from_file_location("spawn_header_sdk", Path(__file__).with_name("sdk-inventory.py"))
sdk = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sdk)
HEADER_CANDIDATES = (
    "usr/include/spawn.h", "usr/local/include/spawn_private.h",
    "usr/include/sys/spawn_internal.h", "usr/local/include/sys/spawn_internal.h",
    "System/Library/Frameworks/Kernel.framework/Headers/sys/spawn_internal.h",
    "System/Library/Frameworks/Kernel.framework/Versions/A/Headers/sys/spawn_internal.h",
    "System/Library/Frameworks/Kernel.framework/PrivateHeaders/sys/spawn_internal.h",
    "System/Library/Frameworks/Kernel.framework/Versions/A/PrivateHeaders/sys/spawn_internal.h",
)
TOKENS = (
    "posix_spawnattr_set_task_security_policy_np", "posix_spawnattr_set_use_sanitizers_np",
    "posix_spawnattr_set_shared_region_namespace_np", "posix_spawnattr_set_shared_region_config_np",
    "posix_spawn_task_security_policy_t", "psa_sec_flags", "psa_task_security_policy", "psa_use_sanitizers",
)


def inventory(root):
    base, result = root.resolve(), []
    for index, relative in enumerate(HEADER_CANDIDATES):
        path = root / relative
        if not path.resolve().is_relative_to(base):
            raise sdk.kdk.InspectionError("spawn_header_path_refused")
        entry = {"candidate_index": index, "present": path.exists()}
        result.append(entry)
        if not entry["present"]:
            continue
        if not path.is_file() or not 0 <= path.stat().st_size <= 128 << 10:
            raise sdk.kdk.InspectionError("spawn_header_size_or_type_refused")
        with path.open("rb") as stream:
            data = stream.read((128 << 10)+1)
        if len(data) > 128 << 10:
            raise sdk.kdk.InspectionError("spawn_header_size_or_type_refused")
        text = data.decode("utf-8")
        clean = re.sub(r"/\*.*?\*/|//[^\r\n]*", "", text, flags=re.DOTALL)
        entry.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest(),
                     token_presence={token: re.search(r"\b"+re.escape(token)+r"\b", clean) is not None for token in TOKENS})
        widths = {}
        for kind, field in re.findall(r"\b(uint8_t|uint16_t|uint32_t|bool)\s+(psa_sec_flags|psa_task_security_policy|psa_use_sanitizers)\s*;", clean):
            width = {"uint8_t": 1, "uint16_t": 2, "uint32_t": 4, "bool": 1}[kind]
            if field in widths and widths[field] != width:
                raise sdk.kdk.InspectionError("spawn_header_declaration_ambiguous")
            widths[field] = width
        constants = {}
        pattern = (r"\b(POSIX_SPAWN_(?:SECFLAG|TASK_SECURITY|TSP|SANITIZER)[A-Z0-9_]{0,96})"
                   r"(?:[ \t]*=[ \t]*|[ \t]+)(0[xX][0-9A-Fa-f]{1,8}|0|[1-9][0-9]{0,9})[uUlL]*"
                   r"(?=[ \t]*(?:[,;\r\n]|$))")
        for name, literal in re.findall(pattern, clean):
            value = int(literal, 16 if literal.lower().startswith("0x") else 10)
            if value > 2**32-1 or (name in constants and constants[name] != value):
                raise sdk.kdk.InspectionError("spawn_header_constant_refused")
            constants[name] = value
            if len(constants) > 64:
                raise sdk.kdk.InspectionError("spawn_header_constant_refused")
        entry["field_width_bytes"], entry["literal_policy_constants"] = widths, constants
    return result


def collect():
    report = {
        "status": "FAILED", "scope": "fixed-installed-sdk-spawn-header-metadata-only",
        "binary_or_source_exported": False, "sdk_modified": False, "kernel_modified": False,
        "apple_code_executed": False, "phone_access": False,
        "licence_clearance": "NOT_CLAIMED", "flash_clearance": "BLOCKED",
    }
    preflight = sdk.host.collect()
    if not preflight["metadata_checks_passed"]:
        report["error"] = "host_preflight_failed"
        return report
    developer = Path(sdk.host.DEVELOPER_DIR).resolve()
    report["xcode"], report["sdks"] = preflight["xcode"], {}
    for name in ("macosx", "iphoneos"):
        raw = sdk.kdk.run(["/usr/bin/xcrun", "--sdk", name, "--show-sdk-path"], "spawn_sdk_path")
        root = Path(raw.decode("utf-8").strip())
        if (len(raw) > 4096 or not root.is_absolute() or not root.is_dir()
                or not root.name.endswith(".sdk") or not root.resolve().is_relative_to(developer)):
            raise sdk.kdk.InspectionError("invalid_sdk_root")
        report["sdks"][name] = {"version": preflight["sdks"][name], "headers": inventory(root)}
    report["status"] = "INSPECTED"
    return report


def main():
    try:
        report = collect()
    except sdk.kdk.InspectionError as error:
        report = {"status": "FAILED", "error": str(error), "flash_clearance": "BLOCKED"}
    except (OSError, UnicodeError):
        report = {"status": "FAILED", "error": "spawn_header_io_error", "flash_clearance": "BLOCKED"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "INSPECTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
