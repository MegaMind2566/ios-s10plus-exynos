#!/usr/bin/env python3
"""Compile/sign/inspect the owned libb2l-inject.dylib payload; never execute it.

Mirrors scripts/ios27-diagnostic-build.py (the owned diagnostic helper): the
same arm64e / iOS 27 toolchain, ad-hoc code signing and Mach-O ABI inspection,
but produces a dynamic library (MH_DYLIB) with the install name the kernel's
b2l_exec_inject hook expects. Original code; no Apple binary is redistributed.
"""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("inject_cache", ROOT / "scripts/ios27-cache-probe.py")
cache = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cache)

INSTALL_NAME = "/usr/local/libexec/libb2l-inject.dylib"
SOURCE = "userland/libb2l-inject/libb2l-inject.c"


def collect(output):
    host = cache.input_probe.build.host
    if not host.collect()["metadata_checks_passed"]:
        return {"status": "FAILED", "error": "host_preflight_failed"}
    output = Path(output)
    if output.exists() or output.is_symlink() or output.resolve() == ROOT / "out" \
            or not output.resolve().is_relative_to(ROOT / "out"):
        return {"status": "FAILED", "error": "invalid_or_existing_output"}
    output.mkdir(parents=True, mode=0o700)
    for name in ("home", "tmp"):
        (output / name).mkdir(mode=0o700)
    report = {"status": "FAILED", "scope": "owned-libb2l-inject-payload-native-build",
              "commands": [], "executed": False, "binary_exported": False,
              "phone_access": False, "flash_clearance": "BLOCKED", "install_name": INSTALL_NAME}
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C", "LANG": "C",
           "DEVELOPER_DIR": host.DEVELOPER_DIR, "HOME": str(output / "home"),
           "TMPDIR": str(output / "tmp") + "/"}
    try:
        sdk_text = host.run_command(["/usr/bin/xcrun", "--sdk", "iphoneos", "--show-sdk-path"])
        cache.check(isinstance(sdk_text, str) and len(sdk_text) <= 1024, "inject_sdk_unavailable")
        sdk = Path(sdk_text).resolve()
        cache.check(sdk.is_dir() and sdk.is_relative_to(Path(host.DEVELOPER_DIR).resolve()), "inject_sdk_refused")
        source = ROOT / SOURCE
        cache.check(source.is_file() and not source.is_symlink() and source.stat().st_size <= 65536,
                    "inject_source_refused")
        report["source_sha256"] = {SOURCE: hashlib.sha256(source.read_bytes()).hexdigest()}
        binary = output / "libb2l-inject.dylib"
        cache.run_command(output, env, ["/usr/bin/xcrun", "--sdk", "iphoneos", "clang",
            "-target", "arm64e-apple-ios27.0", "-isysroot", str(sdk), "-dynamiclib",
            "-install_name", INSTALL_NAME, "-Os", "-Wall", "-Wextra", "-Werror",
            str(source), "-o", str(binary)], "inject_compile", report, timeout=90)
        cache.run_command(output, env, ["/usr/bin/codesign", "--force", "--sign", "-",
            "--identifier", "dev.b2l.libb2l-inject", "--generate-entitlement-der",
            str(binary)], "inject_sign", report, timeout=30)
        cache.run_command(output, env, ["/usr/bin/codesign", "--verify", str(binary)],
                          "inject_verify", report, timeout=30)
        cache.check(binary.is_file() and not binary.is_symlink() and 32 <= binary.stat().st_size <= 512 * 1024,
                    "inject_binary_refused")
        data = binary.read_bytes()
        cache.check(struct.unpack_from("<I", data, 0)[0] == 0xFEEDFACF, "inject_macho64_required")
        cache.check(struct.unpack_from("<I", data, 8)[0] == 0x80000002, "inject_arm64e_ABI_required")
        cache.check(struct.unpack_from("<I", data, 12)[0] == 0x6, "inject_mh_dylib_required")
        cache.check(hashlib.sha256(source.read_bytes()).hexdigest() == report["source_sha256"][SOURCE],
                    "inject_source_changed")
        report["binary_sha256"] = hashlib.sha256(data).hexdigest()
        report["binary_bytes"] = len(data)
        report["status"] = "OWNED_LIBB2L_INJECT_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED"
    except cache.input_probe.build.ProbeError as error:
        report["error"] = str(error)
    except (OSError, ValueError, struct.error):
        report["error"] = "inject_build_io_error"
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main(argv=None):
    parser = cache.input_probe.build.Parser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    report = collect(parser.parse_args(argv).output)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "OWNED_LIBB2L_INJECT_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
