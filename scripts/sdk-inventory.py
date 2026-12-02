#!/usr/bin/env python3
"""Inventory selected Xcode SDK provider metadata; never install/build/flash."""

import importlib.util
import json
from pathlib import Path
import re


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


host = load("sdk_host_preflight", "macos-preflight.py")
kdk = load("sdk_command_boundary", "inspect-kdk.py")


def inventory(root):
    libraries = []
    for path in sorted(root.rglob("libcc_kext.*")):
        relative = path.relative_to(root).as_posix()
        if (not path.is_file() or not path.resolve().is_relative_to(root.resolve())
                or re.fullmatch(r"[A-Za-z0-9_./+-]{1,512}", relative) is None
                or path.suffix not in (".a", ".tbd") or len(libraries) >= 64):
            raise kdk.InspectionError("invalid_sdk_library_path")
        entry = {
            "path": relative, "bytes": path.stat().st_size, "sha256": kdk.file_digest(path),
            "kind": "static-archive" if path.suffix == ".a" else "text-stub",
        }
        if path.suffix == ".a":
            arches = kdk.run(["/usr/bin/lipo", "-archs", str(path)], "sdk_lipo").decode("ascii").split()
            if (not arches or len(set(arches)) != len(arches)
                    or not set(arches) <= {"x86_64", "x86_64h", "arm64", "arm64e"}):
                raise kdk.InspectionError("invalid_architectures")
            entry["architectures"] = arches
        libraries.append(entry)
    header = root / "usr/include/TargetConditionals.h"
    return {
        "libraries": libraries,
        "generic_arm64_archive_found": any(
            item["kind"] == "static-archive" and "arm64" in item["architectures"]
            for item in libraries
        ),
        "target_conditionals_present": header.is_file(),
    }


def collect():
    report = {
        "status": "FAILED", "build_clearance": "BLOCKED", "licence_clearance": False,
        "kernel_build": "NOT_RUN", "phone_access": False,
    }
    preflight = host.collect()
    if not preflight["metadata_checks_passed"]:
        report["error"] = "host_preflight_failed"
        return report
    report["xcode"] = preflight["xcode"]
    report["sdks"] = {}
    developer = Path(host.DEVELOPER_DIR).resolve()
    for name in ("macosx", "iphoneos"):
        raw = kdk.run(["/usr/bin/xcrun", "--sdk", name, "--show-sdk-path"], "sdk_path")
        root = Path(raw.decode("utf-8").strip())
        if (len(raw) > 4096 or not root.is_absolute() or not root.is_dir()
                or not root.name.endswith(".sdk") or not root.resolve().is_relative_to(developer)):
            raise kdk.InspectionError("invalid_sdk_root")
        report["sdks"][name] = {
            "version": preflight["sdks"][name], **inventory(root),
        }
    report["status"] = "INSPECTED"
    return report


def main():
    try:
        report = collect()
    except kdk.InspectionError as error:
        report = {"status": "FAILED", "error": str(error), "build_clearance": "BLOCKED"}
    except (OSError, UnicodeError):
        report = {"status": "FAILED", "error": "sdk_inventory_io_error", "build_clearance": "BLOCKED"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "INSPECTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
