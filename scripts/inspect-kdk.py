#!/usr/bin/env python3
"""Authenticate/inventory one pinned KDK candidate; never install/build/flash."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import tempfile
import urllib.request
import xml.etree.ElementTree as ET


URL = (
    "https://github.com/dortania/KdkSupportPkg/releases/download/25F71/"
    "Kernel_Debug_Kit_26.5_build_25F71.dmg"
)
EXPECTED_BYTES = 1179313408
EXPECTED_SHA256 = "90ed319cd1ba6e23d1eefcee89fa1b10743f4cf60b85208ae52aa9f45543c7aa"
EXPECTED_ROOT = "KDK_26.5_25F71.kdk"


class InspectionError(Exception):
    """Fixed public failure code, never a path or raw command diagnostic."""

    def __init__(self, code, report=None):
        super().__init__(code)
        self.report = report


def file_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(args, phase, timeout=120):
    env = os.environ.copy()
    env.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin", LC_ALL="C")
    try:
        with tempfile.TemporaryFile() as output:
            process = subprocess.run(
                args, stdin=subprocess.DEVNULL, stdout=output,
                stderr=subprocess.DEVNULL, shell=False, timeout=timeout, env=env,
            )
            if process.returncode:
                raise InspectionError(phase + "_failed")
            output.seek(0)
            data = output.read(65537)
            if len(data) > 65536:
                raise InspectionError(phase + "_output_too_large")
            return data
    except (OSError, subprocess.TimeoutExpired):
        raise InspectionError(phase + "_unavailable") from None


def download(path):
    count = 0
    digest = hashlib.sha256()
    with urllib.request.urlopen(URL, timeout=30) as response, path.open("xb") as output:
        while chunk := response.read(1024 * 1024):
            count += len(chunk)
            if count > EXPECTED_BYTES:
                raise InspectionError("download_size_mismatch")
            output.write(chunk)
            digest.update(chunk)
    if count != EXPECTED_BYTES:
        raise InspectionError("download_size_mismatch")
    if digest.hexdigest() != EXPECTED_SHA256:
        raise InspectionError("download_digest_mismatch")


def require_apple_signature(text):
    statuses = [line.strip() for line in text.splitlines() if line.strip().startswith("Status:")]
    chain = re.findall(r"^\s*\d+\.\s*([^\r\n]+)", text, re.MULTILINE)
    expected_chain = [
        "Software Update", "Apple Software Update Certification Authority", "Apple Root CA",
    ]
    if (len(statuses) != 1
            or re.fullmatch(
                r"Status: (signed Apple Software|signed by a certificate trusted by (macOS|Mac OS X))",
                statuses[0]) is None
            or [name.strip() for name in chain] != expected_chain):
        raise InspectionError("signature_not_apple_trusted")


def signature_observation(text):
    """Keep bounded diagnostic categories, never raw native output or subjects."""
    statuses = [line.strip() for line in text.splitlines() if line.strip().startswith("Status:")]
    chain = re.findall(r"^\s*\d+\.\s*([^\r\n]+)", text, re.MULTILINE)
    expected = ["Software Update", "Apple Software Update Certification Authority", "Apple Root CA"]
    allowed_words = set((
        "Status signed by a certificate trusted macOS Mac OS X developer issued Apple for "
        "distribution package installation current user has since expired is not signature "
        "no the purpose of software Software valid"
    ).split())
    return {
        "status_count": len(statuses),
        "status_words": [
            word if word in allowed_words else "OTHER"
            for word in re.findall(r"[A-Za-z]+", " ".join(statuses))[:40]
        ],
        "chain_count": len(chain),
        "chain": [name.strip() if name.strip() in expected else "UNRECOGNIZED"
                  for name in chain[:8]],
        "expected_chain": [name.strip() for name in chain] == expected,
        "trusted_timestamp_mentioned": "Signed with a trusted timestamp on:" in text,
    }


def payload_root(package, name):
    rooted = package / "Payload/Library/Developer/KDKs" / EXPECTED_ROOT
    metadata = package / "PackageInfo"
    if metadata.exists():
        if not metadata.is_file() or metadata.is_symlink():
            raise InspectionError("invalid_package_metadata")
        with metadata.open("rb") as stream:
            data = stream.read(1048577)
        if len(data) > 1048576 or b"<!DOCTYPE" in data or b"<!ENTITY" in data:
            raise InspectionError("invalid_package_metadata")
        try:
            info = ET.fromstring(data)
        except ET.ParseError:
            raise InspectionError("invalid_package_metadata") from None
        if (info.tag != "pkg-info"
                or info.get("identifier") != "com.apple.pkg." + name.removesuffix(".pkg") + ".25F71"
                or info.get("install-location") != "/Library/Developer/KDKs/" + EXPECTED_ROOT):
            raise InspectionError("invalid_package_metadata")
        if not rooted.is_dir():
            return package / "Payload", "install-relative"
    return rooted, "fully-rooted"


def inventory(expanded):
    packages = ("KDK.pkg", "KDK_SDK.pkg")
    if any(not (expanded / name).is_dir() or (expanded / name).is_symlink()
           for name in packages):
        raise InspectionError("kdk_payloads_missing")
    locations = [payload_root(expanded / name, name) for name in packages]
    roots = [path for path, layout in locations]
    if not any(path.is_dir() for path in roots):
        raise InspectionError("kdk_version_layout_missing")
    libraries = []
    for package, root in zip(packages, roots):
        if not root.is_dir():
            continue
        if root.is_symlink() or not root.resolve().is_relative_to(expanded.resolve()):
            raise InspectionError("invalid_library_layout")
        for path in sorted(root.rglob("libcc_kext.a")):
            relative = path.relative_to(expanded).as_posix()
            if (not path.is_file() or path.is_symlink()
                    or not path.resolve().is_relative_to(root.resolve())
                    or re.fullmatch(r"[A-Za-z0-9_./+-]{1,512}", relative) is None
                    or len(libraries) >= 64):
                raise InspectionError("invalid_library_layout")
            try:
                arches = run(["/usr/bin/lipo", "-archs", str(path)], "lipo").decode("ascii").split()
            except UnicodeError:
                raise InspectionError("invalid_architectures") from None
            if (not arches or len(set(arches)) != len(arches)
                    or not set(arches) <= {"x86_64", "x86_64h", "arm64", "arm64e"}):
                raise InspectionError("invalid_architectures")
            libraries.append({
                "path": relative, "payload": package, "bytes": path.stat().st_size,
                "sha256": file_digest(path), "architectures": arches,
            })
    return {
        "payloads": list(packages), "expected_root": EXPECTED_ROOT,
        "payload_layouts": {name: layout for name, (path, layout) in zip(packages, locations)},
        "cc_kext_libraries": libraries,
        "generic_arm64_cc_kext_found": any("arm64" in item["architectures"] for item in libraries),
    }


def inspect(output):
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise InspectionError("requires_darwin_arm64")
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise InspectionError("output_exists")
    output.mkdir(parents=True)
    mount = output / "mount"
    mount.mkdir()
    report = {
        "schema_version": 1, "status": "INSPECTING",
        "source": "dortania/KdkSupportPkg release 25F71 mirror",
        "expected_dmg_bytes": EXPECTED_BYTES, "expected_dmg_sha256": EXPECTED_SHA256,
        "download_verified": False, "apple_installer_signature_verified": False,
        "unmounted": False, "licence_clearance": False, "build_clearance": "BLOCKED",
        "kernel_build": "NOT_RUN", "phone_access": False,
    }
    report_path = output / "inspection.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    attach_attempted = False
    error = None
    try:
        image = output / "candidate.dmg"
        download(image)
        report["download_verified"] = True
        attach_attempted = True
        run(["/usr/bin/hdiutil", "attach", "-readonly", "-nobrowse", "-noautoopen",
             "-mountpoint", str(mount), str(image)], "mount")
        package = mount / "KernelDebugKit.pkg"
        if not package.is_file() or package.is_symlink():
            raise InspectionError("installer_layout_missing")
        signature = run(["/usr/sbin/pkgutil", "--check-signature", str(package)], "signature")
        signature_text = signature.decode("utf-8")
        report["signature_observation"] = signature_observation(signature_text)
        require_apple_signature(signature_text)
        report["apple_installer_signature_verified"] = True
        report["installer_sha256"] = file_digest(package)
        expanded = output / "expanded"
        run(["/usr/sbin/pkgutil", "--expand-full", str(package), str(expanded)],
            "expand", timeout=300)
        report.update(inventory(expanded))
    except InspectionError as failure:
        error = str(failure)
    except (OSError, UnicodeError, ValueError):
        error = "inspection_io_error"
    finally:
        if attach_attempted:
            try:
                run(["/usr/bin/hdiutil", "detach", str(mount)], "unmount")
                report["unmounted"] = True
            except InspectionError:
                error = "unmount_failed"
        report["status"] = "FAILED" if error else "INSPECTED"
        if error:
            report["error"] = error
        report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    if error:
        raise InspectionError(error, report)
    return report


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise InspectionError("invalid_arguments")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = inspect(parser.parse_args(argv).output)
    except InspectionError as error:
        report = error.report or {
            "status": "FAILED", "error": str(error), "build_clearance": "BLOCKED"
        }
    except OSError:
        report = {"status": "FAILED", "error": "inspection_io_error", "build_clearance": "BLOCKED"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "INSPECTED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
