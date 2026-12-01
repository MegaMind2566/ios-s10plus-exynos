#!/usr/bin/env python3
"""Collect allowlisted macOS host metadata; never build or access a phone."""

import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile


DEVELOPER_DIR = "/Applications/Xcode_27.1.app/Contents/Developer"
REPORT_MARKER = "MACOS_PREFLIGHT_JSON="
VERSION = r"[0-9]{1,3}(?:\.[0-9]{1,3}){1,2}"
AUXILIARY_TOOLS = ("git", "make", "cmake", "ninja", "iasl", "llvm-lib", "llvm-rc", "lld-link")


def run_command(args):
    """Keep raw output off logs and out of RAM; accept at most 4096 bytes."""
    try:
        with tempfile.TemporaryFile() as output:
            result = subprocess.run(
                args, stdin=subprocess.DEVNULL, stdout=output,
                stderr=subprocess.DEVNULL, shell=False, timeout=10,
            )
            if result.returncode:
                return None
            output.seek(0)
            data = output.read(4097)
        if len(data) > 4096:
            return None
        return data.decode("utf-8").strip()
    except (OSError, subprocess.TimeoutExpired, UnicodeError):
        return None


def collect():
    report = {
        "schema_version": 1,
        "scope": "metadata_only",
        "metadata_checks_passed": False,
        "errors": [],
        "build_clearance": "BLOCKED",
        "kernel_build": "NOT_RUN",
        "firmware_build": "NOT_RUN",
        "image_readback": "NOT_RUN",
        "ios_runtime": "NOT_RUN",
        "phone_access": False,
    }
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        report["errors"].append("unsupported_host")
        return report
    report["host"] = {"os": "Darwin", "architecture": "arm64"}
    if os.environ.get("DEVELOPER_DIR") != DEVELOPER_DIR:
        report["errors"].append("xcode_selection_required")
        return report

    def probe(name, args, pattern):
        text = run_command(args)
        match = re.fullmatch(pattern, text.strip()) if text is not None else None
        if not match:
            report["errors"].append(name + "_unavailable_or_invalid")
        return match

    os_version = probe("os_version", ["/usr/bin/sw_vers", "-productVersion"], VERSION)
    if os_version:
        report["host"]["version"] = os_version[0]
    xcode = probe(
        "xcode", ["/usr/bin/xcodebuild", "-version"],
        rf"Xcode ({VERSION})\nBuild version ([0-9]{{1,3}}[A-Z][0-9]{{1,8}}[a-z]?)",
    )
    if not xcode:
        return report
    report["xcode"] = {"version": xcode[1], "build": xcode[2]}
    if xcode[1] != "27.1":
        report["errors"].append("xcode_version_mismatch")
        return report

    report["sdks"] = {}
    for sdk in ("macosx", "iphoneos"):
        version = probe(
            sdk + "_sdk", ["/usr/bin/xcrun", "--sdk", sdk, "--show-sdk-version"], VERSION
        )
        if version:
            report["sdks"][sdk] = version[0]
    # Clang prints local installation paths on later lines: never retain them.
    clang_text = run_command(["/usr/bin/xcrun", "clang", "--version"])
    clang = re.fullmatch(
        rf"Apple clang version ({VERSION})(?: \([A-Za-z0-9_. -]{{1,128}}\))?",
        clang_text.splitlines()[0],
    ) if clang_text else None
    if clang:
        report["apple_clang_version"] = clang[1]
    else:
        report["errors"].append("apple_clang_unavailable_or_invalid")

    report["resources"] = {}
    for name, key in (("memory_bytes", "hw.memsize"), ("logical_cpus", "hw.logicalcpu")):
        number = probe(name, ["/usr/sbin/sysctl", "-n", key], r"[1-9][0-9]{0,18}")
        if number:
            report["resources"][name] = int(number[0])
    try:
        total, used, free = shutil.disk_usage(".")
        if not all(type(value) is int for value in (total, used, free)):
            raise ValueError
        if not (total > 0 and 0 <= used <= total and 0 <= free <= total):
            raise ValueError
        report["resources"].update(disk_total_bytes=total, disk_free_bytes=free)
    except (OSError, ValueError):
        report["errors"].append("disk_unavailable_or_invalid")
    report["tools_on_path"] = {
        tool: shutil.which(tool) is not None for tool in AUXILIARY_TOOLS
    }
    report["metadata_checks_passed"] = not report["errors"]
    return report


def render_summary(report):
    status = "PASS" if report["metadata_checks_passed"] else "FAIL"
    return (
        f"# macOS preflight - metadata only: {status}\n\n"
        "Build clearance: **BLOCKED**. Kernel/firmware build, image readback "
        "and iOS runtime: **NOT_RUN**. Phone access: **false**.\n\n"
        "Tool presence and host resources do not establish build readiness.\n\n"
        "```json\n" + json.dumps(report, indent=2, sort_keys=True) + "\n```\n"
    )


def main():
    report = collect()
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        try:
            with Path(summary).open("a", encoding="utf-8") as output:
                output.write(render_summary(report))
        except OSError:
            report["metadata_checks_passed"] = False
            report["errors"].append("summary_write_failed")
    print(REPORT_MARKER + json.dumps(report, sort_keys=True))
    return 0 if report["metadata_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
