#!/usr/bin/env python3
"""Compile/sign/inspect an owned read-only iOS diagnostic; never execute it."""
import hashlib
import importlib.util
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("diagnostic_cache", ROOT / "scripts/ios27-cache-probe.py")
cache = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cache)


def collect(output):
    host = cache.input_probe.build.host
    if not host.collect()["metadata_checks_passed"]:
        return {"status": "FAILED", "error": "host_preflight_failed"}
    output = Path(output)
    if output.exists() or output.is_symlink() or output.resolve() == ROOT / "out" or not output.resolve().is_relative_to(ROOT / "out"):
        return {"status": "FAILED", "error": "invalid_or_existing_output"}
    output.mkdir(parents=True, mode=0o700)
    for name in ("home", "tmp"):
        (output / name).mkdir(mode=0o700)
    report = {"status": "FAILED", "scope": "owned-read-only-ios27-diagnostic-native-build",
              "commands": [], "executed": False, "native_migration_invoked": False,
              "binary_exported": False, "profile_enabled": False, "phone_access": False,
              "flash_clearance": "BLOCKED"}
    env = {"PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C", "LANG": "C",
           "DEVELOPER_DIR": host.DEVELOPER_DIR, "HOME": str(output / "home"),
           "TMPDIR": str(output / "tmp")+"/"}
    try:
        sdk_text = host.run_command(["/usr/bin/xcrun", "--sdk", "iphoneos", "--show-sdk-path"])
        cache.check(isinstance(sdk_text, str) and len(sdk_text) <= 1024, "diagnostic_sdk_unavailable")
        sdk = Path(sdk_text).resolve()
        cache.check(sdk.is_dir() and sdk.is_relative_to(Path(host.DEVELOPER_DIR).resolve()), "diagnostic_sdk_refused")
        names = ("ios27-runtime-diagnostic.m", "b2l-ios27-runtime-identity.h", "b2l-ios27-profile.h")
        report["source_sha256"] = {}
        for name in names:
            path = ROOT / "scripts" / name
            cache.check(path.is_file() and not path.is_symlink() and path.stat().st_size <= 16384, "diagnostic_source_refused")
            report["source_sha256"][name] = hashlib.sha256(path.read_bytes()).hexdigest()
        binary = output / "b2l-ios27-runtime-diagnostic"
        cache.run_command(output, env, ["/usr/bin/xcrun", "--sdk", "iphoneos", "clang",
            "-target", "arm64e-apple-ios27.0", "-isysroot", str(sdk), "-Os", "-fobjc-arc",
            "-Wall", "-Wextra", "-Werror", "-framework", "Foundation",
            str(ROOT / "scripts/ios27-runtime-diagnostic.m"), "-o", str(binary)],
            "diagnostic_compile", report, timeout=90)
        cache.run_command(output, env, ["/usr/bin/codesign", "--force", "--sign", "-",
            "--identifier", "dev.b2l.ios27-runtime-diagnostic", "--generate-entitlement-der",
            str(binary)], "diagnostic_sign", report, timeout=30)
        cache.run_command(output, env, ["/usr/bin/codesign", "--verify", str(binary)],
                          "diagnostic_verify", report, timeout=30)
        cache.check(binary.is_file() and not binary.is_symlink() and 32 <= binary.stat().st_size <= 512*1024,
                    "diagnostic_binary_refused")
        data = binary.read_bytes()
        cache.check(struct.unpack_from("<I", data, 8)[0] == 0x80000002, "diagnostic_arm64e_ABI_required")
        # This existing parser's 'launchd' mode selects the MH_EXECUTE/LC_MAIN
        # loading shape; the inspected file is our diagnostic, not Apple's launchd.
        contract = cache.input_probe.contracts.inspect_macho(data, "launchd")
        cache.check(contract["minimum_os"] == "27.0.0" and contract["code_signature_bytes"] > 0
                    and contract["links_libSystem"], "diagnostic_loading_contract_refused")
        report["loading_contract"] = contract
        for name, digest in report["source_sha256"].items():
            cache.check(hashlib.sha256((ROOT / "scripts" / name).read_bytes()).hexdigest() == digest,
                        "diagnostic_source_changed")
        report["status"] = "OWNED_IOS27_DIAGNOSTIC_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED"
    except (cache.input_probe.build.ProbeError, cache.input_probe.contracts.ContractError) as error:
        report["error"] = str(error)
    except (OSError, ValueError, struct.error):
        report["error"] = "diagnostic_build_io_error"
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    return report


def main(argv=None):
    parser = cache.input_probe.build.Parser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    report = collect(parser.parse_args(argv).output)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "OWNED_IOS27_DIAGNOSTIC_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
