#!/usr/bin/env python3
"""Inspect Clang's kernel runtime metadata; never stage, compile or flash."""

import importlib.util
import json
from pathlib import Path
import re


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


host = load("runtime_host_preflight", "macos-preflight.py")
kdk = load("runtime_command_boundary", "inspect-kdk.py")
archive = load("runtime_archive_headers", "runtime-archive.py")
# C names referenced by the pinned XNU's bsd/pgo/profile_runtime.c and OSKext.cpp.
REQUIRED_SYMBOLS = (
    "__llvm_profile_get_size_for_buffer", "__llvm_profile_write_buffer",
    "__llvm_profile_get_size_for_buffer_internal", "__llvm_profile_write_buffer_internal",
)
# LLVM 18.1.3 Darwin.cpp::AddCCKextLibArgs: ResourceDir/lib/darwin, not SDKROOT.
ARCHIVES = ("libclang_rt.cc_kext.a", "libclang_rt.cc_kext_ios.a")
# compiler-rt/cmake/builtin-config-ix.cmake also permits historical Darwin slices.
# Recognizing a slice is not selecting it: only exact arm64 qualifies below.
ARCHITECTURES = {
    "i386", "x86_64", "x86_64h", "armv7", "armv7s", "armv7k",
    "arm64", "arm64e", "arm64_32",
}


def resource_root(raw, developer):
    if len(raw) > 4096:
        raise kdk.InspectionError("invalid_resource_root")
    root = Path(raw.decode("utf-8").strip())
    parent = developer.resolve() / "Toolchains/XcodeDefault.xctoolchain/usr/lib/clang"
    if (not root.is_absolute() or not root.is_dir()
            or re.fullmatch(r"[0-9]{1,3}(?:\.[0-9]{1,3}){0,2}", root.name) is None
            or root.resolve().parent != parent.resolve()
            or not root.resolve().is_relative_to(developer.resolve())):
        raise kdk.InspectionError("invalid_resource_root")
    return root.resolve()


def inventory(root):
    libraries = []
    for name in ARCHIVES:
        path = root / "lib/darwin" / name
        if not path.exists() and not path.is_symlink():
            continue
        if (not path.is_file() or path.is_symlink()
                or not path.resolve().is_relative_to(root.resolve())
                or not 8 <= path.stat().st_size <= 67108864):
            raise kdk.InspectionError("invalid_runtime_archive")
        with path.open("rb") as stream:
            magic = stream.read(8)
        if magic != b"!<arch>\n" and magic[:4] not in (
                b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca",
                b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca"):
            raise kdk.InspectionError("invalid_runtime_archive")
        arches = kdk.run(["/usr/bin/lipo", "-archs", str(path)], "runtime_lipo").decode("ascii").split()
        if (not arches or len(set(arches)) != len(arches)
                or not set(arches) <= ARCHITECTURES):
            raise kdk.InspectionError("invalid_architectures", {
                "archive": name, "architecture_token_count": len(arches),
                "architecture_tokens": [
                    arch if arch in ARCHITECTURES else "UNRECOGNIZED" for arch in arches[:16]
                ],
            })
        entry = {
            "path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
            "sha256": kdk.file_digest(path), "architectures": arches,
        }
        if "arm64" in arches:
            with path.open("rb") as stream:
                data = stream.read(67108865)
            try:
                entry["member_headers"] = archive.inspect(data)
            except archive.ArchiveError as error:
                raise kdk.InspectionError(str(error), {"archive": name}) from None
            # -U excludes undefined symbols; -arch arm64 must not select arm64e.
            raw = kdk.run(
                ["/usr/bin/nm", "-arch", "arm64", "-g", "-U", "-j", str(path)], "runtime_nm",
            )
            symbols = set(line.strip() for line in raw.decode("ascii").splitlines())
            entry["required_symbols"] = {name: "_" + name in symbols for name in REQUIRED_SYMBOLS}
        libraries.append(entry)
    return {
        "libraries": libraries,
        "generic_arm64_profile_symbols_found": any(
            "arm64" in item["architectures"] and all(item["required_symbols"].values())
            for item in libraries
        ),
        "generic_arm64_member_headers_verified": any(
            "arm64" in item["architectures"] and item["member_headers"]["all_objects_arm64_all"]
            for item in libraries
        ),
    }


def collect():
    report = {
        "status": "FAILED", "build_clearance": "BLOCKED", "licence_clearance": False,
        "kernel_build": "NOT_RUN", "phone_access": False, "archive_staged": False,
    }
    preflight = host.collect()
    if not preflight["metadata_checks_passed"]:
        report["error"] = "host_preflight_failed"
        return report
    report.update(xcode=preflight["xcode"], apple_clang_version=preflight["apple_clang_version"])
    developer = Path(host.DEVELOPER_DIR).resolve()
    root = resource_root(
        kdk.run(["/usr/bin/xcrun", "clang", "--print-resource-dir"], "resource_dir"), developer,
    )
    report["resource_directory"] = root.relative_to(developer).as_posix()
    report.update(inventory(root))
    report["status"] = "INSPECTED"
    return report


def main():
    try:
        report = collect()
    except kdk.InspectionError as error:
        report = {"status": "FAILED", "error": str(error), "build_clearance": "BLOCKED"}
        if error.report is not None:
            report["observation"] = error.report
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "runtime_inventory_io_error", "build_clearance": "BLOCKED"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "INSPECTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
