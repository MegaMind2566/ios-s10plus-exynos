#!/usr/bin/env python3
"""Read-only, no-export inspection of two files from the fixed iOS 27 input."""

import base64
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import plistlib
import struct
import subprocess
import tarfile
import urllib.parse
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("ios27_build_tools", ROOT / "scripts/kernel-build-probe.py")
build = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build)
IPSW_URL = "https://updates.cdn-apple.com/2026FallFCS/22a2de9b-5ef9-44b7-9ace-62f861167fd8/iPhone12,1_27.2_24B119_Restore.ipsw"
RESTORE_SIZE = 10977446442
PREFIX_SHA256 = "2ae9d042038dfd28dfd00657e50de19b5b667b0b4b629c22220b0dd14ebc8122"
TOOL_URL = "https://github.com/blacktop/ipsw/releases/download/v3.1.758/ipsw_3.1.758_macOS_arm64.tar.gz"
TOOL_SIZE = 38739555
TOOL_SHA256 = "82e994644123e88eb1f036d3f34bd08156916c3cd56f420c469f40c662be7a3a"
TOOL_FILES = {
    "ipsw": "cc69a0bd27c0fd06b93dd249dbc2576a06566504224296b8d19fc8bcfd46cf53",
    "LICENSE": "1be9aa3150025004e57f170ce29dab4825b41dc0f05414eb7751411517a6ef6e",
}


def check(condition, code):
    if not condition:
        raise build.ProbeError(code)


def fcs_url(prefix):
    check(12 <= len(prefix) <= 65548, "aea_metadata_invalid")
    magic, profile, length = struct.unpack_from("<4sII", prefix)
    check(magic == b"AEA1" and profile == 1 and length == len(prefix) - 12, "aea_metadata_invalid")
    values, at = {}, 12
    while at < len(prefix):
        check(at + 4 <= len(prefix), "aea_metadata_invalid")
        size = struct.unpack_from("<I", prefix, at)[0]
        check(5 <= size <= len(prefix) - at, "aea_metadata_invalid")
        key, separator, value = prefix[at+4:at+size].partition(b"\0")
        check(separator and 0 < len(key) <= 128 and key not in values and len(values) < 32,
              "aea_metadata_invalid")
        values[key], at = value, at + size
    try:
        url = values[b"com.apple.wkms.fcs-key-url"].decode("ascii")
    except (KeyError, UnicodeError):
        raise build.ProbeError("fcs_url_refused") from None
    return checked_fcs_url(url)


def checked_fcs_url(url):
    try:
        parsed = urllib.parse.urlsplit(url)
        name = parsed.path.removeprefix("/fcs-keys/")
        decoded = base64.b64decode(name, altchars=b"-_", validate=True)
        check(parsed.scheme == "https" and parsed.netloc == "wkms-public.apple.com"
              and url == "https://wkms-public.apple.com" + parsed.path
              and not parsed.query and not parsed.fragment and parsed.path == "/fcs-keys/" + name
              and len(decoded) == 32 and base64.urlsafe_b64encode(decoded).decode() == name,
              "fcs_url_refused")
        return url
    except (ValueError, UnicodeError):
        raise build.ProbeError("fcs_url_refused") from None


def unpack_tool(data, output):
    check(len(data) == TOOL_SIZE and hashlib.sha256(data).hexdigest() == TOOL_SHA256,
          "ipsw_archive_mismatch")
    selected, total = {}, 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for index, item in enumerate(archive):
            total += item.size
            path = PurePosixPath(item.name)
            check(index < 512 and item.isfile() and 0 <= item.size <= 128 * 1024**2
                  and total <= 128 * 1024**2 and not path.is_absolute()
                  and ".." not in path.parts, "ipsw_archive_entry_invalid")
            if item.name in TOOL_FILES:
                check(item.name not in selected, "ipsw_archive_entry_invalid")
                with archive.extractfile(item) as stream:
                    selected[item.name] = stream.read(item.size + 1)
                check(len(selected[item.name]) == item.size, "ipsw_archive_entry_invalid")
    check(set(selected) == set(TOOL_FILES), "ipsw_archive_entry_invalid")
    check(all(hashlib.sha256(selected[name]).hexdigest() == digest for name, digest in TOOL_FILES.items()),
          "ipsw_extracted_digest_mismatch")
    check(not output.exists() and not output.is_symlink(), "output_exists")
    output.mkdir(parents=True, mode=0o700)
    for name, value in selected.items():
        (output / name).write_bytes(value)
    (output / "ipsw").chmod(0o700)
    return output / "ipsw"


def extract_command(tool, output):
    return [
        str(tool), "--config", str(output / "config.yml"), "--config-quiet", "--no-color",
        "extract", "--remote", "--files", "--ranged", "--ranged-dmg", "fs",
        "--device", "iPhone12,1",
        "--pattern", r"^/?(System/Library/CoreServices/SystemVersion\.plist|sbin/launchd)$",
        "--pem-db", str(output / "keys.json"), "--output", str(output / "raw"), IPSW_URL,
    ]


def inspect_files(output):
    check(output.is_dir() and not output.is_symlink(), "extracted_files_missing")
    expected = ("System/Library/CoreServices/SystemVersion.plist", "sbin/launchd")
    files, count = {}, 0
    for path in output.rglob("*"):
        count += 1
        check(count <= 256 and not path.is_symlink()
              and path.resolve().is_relative_to(output.resolve()), "unexpected_extracted_files")
        if path.is_dir():
            continue
        matches = [name for name in expected if path.parts[-len(Path(name).parts):] == Path(name).parts]
        check(path.is_file() and len(matches) == 1 and matches[0] not in files,
              "unexpected_extracted_files")
        limit = 65536 if matches[0].endswith(".plist") else 8 * 1024**2
        check(0 < path.stat().st_size <= limit, "extracted_file_size_invalid")
        with path.open("rb") as stream:
            data = stream.read(limit + 1)
        check(len(data) == path.stat().st_size and len(data) <= limit, "extracted_file_size_invalid")
        files[matches[0]] = data
    check(set(files) == set(expected), "extracted_files_missing")
    version_data = files[expected[0]]
    check(b"<!ENTITY" not in version_data, "ios27_version_invalid")
    version = plistlib.loads(version_data)
    check(isinstance(version, dict) and version.get("ProductVersion") == "27.2"
          and version.get("ProductBuildVersion") == "24B119", "ios27_version_mismatch")
    program = files[expected[1]]
    check(len(program) >= 32, "launchd_header_invalid")
    magic, cpu, subtype, kind, commands, command_size, flags, reserved = struct.unpack_from("<8I", program)
    check(magic == 0xFEEDFACF and cpu == 0x100000C and subtype & 0xFFFFFF in (0, 2)
          and kind == 2 and 0 < commands <= 4096 and commands * 8 <= command_size <= len(program) - 32,
          "launchd_header_invalid")
    return {
        "product_version": version["ProductVersion"], "product_build": version["ProductBuildVersion"],
        "system_version_bytes": len(version_data),
        "system_version_sha256": hashlib.sha256(version_data).hexdigest(),
        "launchd_bytes": len(program), "launchd_sha256": hashlib.sha256(program).hexdigest(),
        "launchd_cpu_subtype": "ARM64E" if subtype & 0xFFFFFF == 2 else "ARM64_ALL",
        "launchd_execution": "NOT_RUN", "abi_compatibility": "NOT_CHECKED", "flash_clearance": "BLOCKED",
    }


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise build.ProbeError("apple_redirect_refused")


class FcsRedirect(urllib.request.HTTPRedirectHandler):
    """Only the observed one-hop Apple FCS migration; never an archive redirect."""

    def __init__(self, original):
        self.original = checked_fcs_url(original)
        self.final_url = original
        self.redirect_hops = 0

    def redirect_request(self, request, file, code, message, headers, new_url):
        expected = "https://fcs-keys-pub-prod.cdn-apple.com" + urllib.parse.urlsplit(self.original).path
        check(self.redirect_hops == 0 and code == 301 and request.full_url == self.original
              and request.get_method() == "GET" and new_url == expected, "fcs_redirect_refused")
        self.redirect_hops, self.final_url = 1, expected
        return super().redirect_request(request, file, code, message, headers, expected)


def apple_opener():
    return urllib.request.build_opener(NoRedirect(), urllib.request.ProxyHandler({}))


def fetch_prefix():
    request = urllib.request.Request(IPSW_URL, headers={
        "Range": "bytes=71-2218", "Accept-Encoding": "identity",
    })
    with apple_opener().open(request, timeout=30) as response:
        check(response.status == 206 and response.geturl() == IPSW_URL
              and response.headers.get("Content-Range") == f"bytes 71-2218/{RESTORE_SIZE}"
              and response.headers.get("Content-Encoding", "identity") == "identity",
              "invalid_prefix_range_response")
        data = response.read(2149)
    check(len(data) == 2148 and hashlib.sha256(data).hexdigest() == PREFIX_SHA256,
          "aea_prefix_digest_mismatch")
    return data


def fetch_public_restore_key(url, output):
    redirect = FcsRedirect(url)
    opener = urllib.request.build_opener(redirect, urllib.request.ProxyHandler({}))
    with opener.open(url, timeout=30) as response:
        check(response.status == 200 and response.geturl() == redirect.final_url, "fcs_response_invalid")
        data = response.read(8193)
    check(0 < len(data) <= 8192 and data.startswith(b"-----BEGIN PRIVATE KEY-----")
          and data.rstrip().endswith(b"-----END PRIVATE KEY-----"), "fcs_response_invalid")
    name = urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]
    with (output / "keys.json").open("x", encoding="utf-8") as stream:
        json.dump({name: base64.b64encode(data).decode()}, stream)
    (output / "keys.json").chmod(0o600)
    (output / "public-restore-key-source.json").write_text(json.dumps({
        "https_host": urllib.parse.urlsplit(redirect.final_url).hostname,
        "redirect_hops": redirect.redirect_hops,
    }) + "\n")
    return hashlib.sha256(data).hexdigest()


def run_extract(tool, output, env):
    def file_limit():
        # Darwin-only execution after host preflight. Bound every written file,
        # including a misleadingly large APFS file or unexpectedly verbose log.
        import resource
        resource.setrlimit(resource.RLIMIT_FSIZE, (16 * 1024**2, 16 * 1024**2))

    try:
        with (output / "ranged-extract.log").open("xb") as log:
            result = subprocess.run(
                extract_command(tool, output), stdin=subprocess.DEVNULL, stdout=log,
                stderr=subprocess.STDOUT, env=env, timeout=300, shell=False,
                preexec_fn=file_limit,
            )
        (output / "native-command.json").write_text(json.dumps({"exit_status": result.returncode}) + "\n")
        check(result.returncode == 0, "ranged_extract_failed")
    except (OSError, subprocess.SubprocessError):
        raise build.ProbeError("ranged_extract_unavailable") from None
    return result.returncode


def collect(output):
    if not build.host.collect()["metadata_checks_passed"]:
        return {"status": "FAILED", "error": "host_preflight_failed", "kernel_build": "NOT_RUN"}
    output = Path(output)
    check(not output.is_symlink(), "invalid_or_existing_output")
    output = output.resolve()
    check(output.is_relative_to(ROOT / "out") and output != ROOT / "out" and not output.exists(),
          "invalid_or_existing_output")
    output.mkdir(parents=True, mode=0o700)
    report = {
        "status": "FAILED", "scope": "two-fixed-ios27-files-ranged-read-only",
        "ipsw_tool_version": "3.1.758", "ipsw_tool_source": "b7c78d3da084aaab765a526bbda30dc6785eec20",
        "binary_or_key_exported": False, "owner_age_identity_in_runner": False,
        "full_archive_verified": False, "apfs_seal_verified": False,
        "filesystem_mounted": False, "licence_accepted": False,
        "kernel_build": "NOT_RUN", "ios_runtime": "NOT_RUN", "phone_access": False,
        "flash_clearance": "BLOCKED",
    }
    try:
        report["phase"] = "fixed_aea_prefix"
        prefix = fetch_prefix()
        (output / "os.aea-prefix").write_bytes(prefix)
        url = fcs_url(prefix)
        report["phase"] = "public_restore_key"
        report["public_restore_key_sha256"] = fetch_public_restore_key(url, output)
        report["public_restore_key_source"] = json.loads((output / "public-restore-key-source.json").read_text())
        report["phase"] = "verified_ipsw_tool"
        with urllib.request.urlopen(TOOL_URL, timeout=60) as response:
            data = response.read(TOOL_SIZE + 1)
        tool = unpack_tool(data, output / "tool")
        for directory in ("home", "tmp"):
            (output / directory).mkdir(mode=0o700)
        (output / "config.yml").write_text("{}\n")
        env = {
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "HOME": str(output / "home"),
            "TMPDIR": str(output / "tmp") + "/", "LANG": "C", "LC_ALL": "C",
            "NO_COLOR": "1", "CLICOLOR": "0", "TERM": "dumb",
        }
        report["phase"] = "ranged_extract"
        report["ranged_extract_exit_status"] = run_extract(tool, output, env)
        report["phase"] = "actual_file_checks"
        report["actual_files"] = inspect_files(output / "raw")
        check(build.kdk.file_digest(tool) == TOOL_FILES["ipsw"], "ipsw_binary_changed")
        report["status"] = "READ_ONLY_INPUT_FILES_CHECKED"
    except build.ProbeError as error:
        report["error"] = str(error)
    except (OSError, ValueError, tarfile.TarError, plistlib.InvalidFileException):
        report["error"] = "input_probe_io_or_format_error"
    native = output / "native-command.json"
    if native.is_file():
        report["ranged_extract_exit_status"] = json.loads(native.read_text())["exit_status"]
    log = output / "ranged-extract.log"
    if log.is_file():
        with log.open("rb") as stream:
            stream.seek(max(0, stream.seek(0, 2) - 65536))
            tail = stream.read(65536)
        patterns = {
            "unsupported_zip_storage": b"ranged extraction requires a stored ZIP member",
            "invalid_aea_root_authentication": b"invalid root header HMAC",
            "invalid_aea_segment": b"invalid segment",
            "invalid_http_range": b"invalid HTTP range response",
            "apfs_reader_rejected": b"ranged APFS",
            "unexpected_eof": b"unexpected EOF",
            "key_resolution_failed": b"resolve AEA key",
        }
        report["native_diagnostic_categories"] = sorted(key for key, value in patterns.items() if value in tail)
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main(argv=None):
    parser = build.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = collect(parser.parse_args(argv).output)
    except build.ProbeError as error:
        report = {"status": "FAILED", "error": str(error)}
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "input_probe_io_error"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "READ_ONLY_INPUT_FILES_CHECKED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
