#!/usr/bin/env python3
"""Compile an original legacy flag control; compare hashes, never execute it."""

import json
from pathlib import Path

import importlib.util


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("security_control_cache", ROOT / "scripts/ios27-cache-probe.py")
cache = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cache)


def collect(output):
    if not cache.input_probe.build.host.collect()["metadata_checks_passed"]:
        return {"status": "FAILED", "error": "host_preflight_failed"}
    output = Path(output)
    if output.is_symlink() or output.exists():
        return {"status": "FAILED", "error": "invalid_or_existing_output"}
    output = output.resolve()
    if output == ROOT / "out" or not output.is_relative_to(ROOT / "out"):
        return {"status": "FAILED", "error": "invalid_or_existing_output"}
    output.mkdir(parents=True, mode=0o700)
    for name in ("home", "tmp"):
        (output / name).mkdir(mode=0o700)
    report = {
        "status": "FAILED", "scope": "original-security-wrapper-compile-equivalence-control",
        "commands": [], "binary_or_source_exported": False, "apple_code_executed": False,
        "kernel_modified": False, "phone_access": False, "flash_clearance": "BLOCKED",
        "modern_kernel_policy_bits_verified": False,
    }
    env = {
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "LC_ALL": "C", "LANG": "C",
        "DEVELOPER_DIR": cache.input_probe.build.host.DEVELOPER_DIR,
        "HOME": str(output / "home"), "TMPDIR": str(output / "tmp")+"/",
    }
    try:
        source = ROOT / "tests/fixtures/spawn-security-control.c"
        cache.check(source.is_file() and not source.is_symlink() and source.stat().st_size <= 4096,
                    "security_control_source_refused")
        report["original_source_sha256"] = cache.input_probe.build.kdk.file_digest(source)
        obj = output / "security-control.o"
        cache.run_command(output, env, [
            "/usr/bin/xcrun", "clang", "-target", "arm64-apple-macos11", "-std=c11",
            "-Os", "-ffreestanding", "-nostdinc", "-Wall", "-Wextra", "-Werror",
            "-c", str(source), "-o", str(obj),
        ], "security_control_compile", report, timeout=60)
        cache.check(obj.is_file() and not obj.is_symlink() and obj.stat().st_size <= 65536,
                    "security_control_object_refused")
        report["control"] = cache.spawn_contract.inspect_security_control_object(obj.read_bytes())
        cache.check(report["control"]["actual_wrapper_text_identical"], "security_control_not_byte_identical")
        cache.check(cache.input_probe.build.kdk.file_digest(source) == report["original_source_sha256"],
                    "security_control_source_changed")
        report["status"] = "ORIGINAL_CONTROL_TEXT_IDENTICAL"
    except (cache.input_probe.build.ProbeError, cache.spawn_contract.SpawnError) as error:
        report["error"] = str(error)
    except (OSError, ValueError):
        report["error"] = "security_control_io_error"
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    return report


def main(argv=None):
    parser = cache.input_probe.build.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = collect(parser.parse_args(argv).output)
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "security_control_io_error"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "ORIGINAL_CONTROL_TEXT_IDENTICAL" else 1


if __name__ == "__main__":
    raise SystemExit(main())
