#!/usr/bin/env python3
"""Build a pinned sparse reader for cache geometry and bounded spawn research."""

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile
import urllib.request


ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


input_probe = load("cache_input_probe", "ios27-input-probe.py")
geometry = load("cache_geometry", "inspect-dyld-cache.py")
spawn_contract = load("cache_spawn_contract", "ios27-spawn-observations.py")
check = input_probe.check
GO_URL = "https://go.dev/dl/go1.27.4.darwin-arm64.tar.gz"
GO_SIZE = 68231011
GO_SHA256 = "91a44a2b8a716600ad94a4f143e156116620db8828086a6e3602291be9bd0bb4"
IPSW_SOURCE = "b7c78d3da084aaab765a526bbda30dc6785eec20"
APFS_READER_SHA256 = "531b73b203a582e235875b335bc076ff83d211847275445bcc6ca1e60ad7b3a9"
SYSTEMOS_OFFSET = 8184688763
SYSTEMOS_PREFIX_SHA256 = "9348e73864d9f5970992a8750b8043ff8015de537d8dc04b5e903b9ca74a3e85"
HELPER_FILES = (
    "cache-prefix-transport.go", "cache-prefix-transport_test.go",
    "cache-prefix-files.go", "cache-prefix-files_test.go", "cache-prefix-main.go",
    "cache-family-metadata.go", "cache-family-metadata_test.go", "cache-family-probe.go",
    "cache-spawn-reader.go", "cache-spawn-reader_test.go",
    "cache-spawn-macho.go", "cache-spawn-macho_test.go",
    "cache-spawn-symbols.go", "cache-spawn-symbols_test.go",
    "cache-spawn-operands.go", "cache-spawn-operands_test.go", "cache-spawn-probe.go", "cache-spawn-probe_test.go",
    "cache-spawn-catalog.go", "cache-spawn-catalog_test.go",
)
PHASES = {"arguments", "archive_ranges", "systemos_envelope", "aea_authentication",
          "systemos_apfs", "physical_cache_lookup", "cache_prefix", "cache_family_metadata",
          "spawn_function_metadata"}
HELPER_ERRORS = {
    "arguments_refused", "archive_request_refused", "archive_response_refused",
    "archive_read_budget_exceeded", "systemos_layout_refused", "systemos_prefix_mismatch",
    "restore_key_file_refused", "physical_cache_missing", "physical_cache_path_ambiguous",
    "physical_cache_type_refused", "cache_file_size_refused", "prefix_output_exists_or_unavailable",
    "prefix_write_failed", "reader_panicked", "aea_authentication_refused", "apfs_layout_refused",
    "reader_or_io_failed",
    "family_main_prefix_mismatch", "family_table_refused", "family_directory_refused",
    "family_member_missing_or_ambiguous", "family_header_refused", "family_suffix_refused",
    "family_suffix_or_identity_refused", "family_member_header_refused", "family_member_table_refused",
    "family_member_mapping_refused", "family_slide_extent_refused", "family_member_mapping_overlap",
    "family_slide_header_refused", "family_member_vm_offset_refused", "family_global_mapping_overlap",
    "spawn_read_extent_refused", "spawn_vm_mapping_refused", "spawn_image_table_refused",
    "spawn_image_missing_or_ambiguous", "spawn_macho_commands_refused", "spawn_linkedit_extent_refused",
    "spawn_install_identity_refused", "spawn_uleb_refused", "spawn_export_trie_refused",
    "spawn_export_flags_refused", "spawn_export_missing", "spawn_function_starts_refused",
    "spawn_export_not_function_start", "spawn_function_budget_refused", "spawn_operand_budget_refused",
    "spawn_setter_catalog_refused", "spawn_setter_read_budget_refused",
}


def unpack_go(data, output):
    check(len(data) == GO_SIZE and hashlib.sha256(data).hexdigest() == GO_SHA256, "go_sdk_digest_mismatch")
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
            entries = archive.getmembers()
            check(0 < len(entries) <= 40000, "go_sdk_archive_invalid")
            total, names = 0, set()
            for entry in entries:
                path = PurePosixPath(entry.name)
                total += entry.size
                check(path.parts and path.parts[0] == "go" and not path.is_absolute()
                      and ".." not in path.parts and "\\" not in entry.name and ":" not in entry.name
                      and entry.name not in names and (entry.isfile() or entry.isdir())
                      and 0 <= entry.size <= 128*1024**2 and total <= 512*1024**2, "go_sdk_archive_invalid")
                names.add(entry.name)
            check({"go/bin/go", "go/LICENSE", "go/PATENTS"} <= names, "go_sdk_archive_invalid")
            check(not output.exists() and not output.is_symlink(), "go_sdk_output_exists")
            output.mkdir(parents=True, mode=0o700)
            for entry in entries:
                target = output.joinpath(*PurePosixPath(entry.name).parts)
                if entry.isdir():
                    target.mkdir(parents=True, exist_ok=True, mode=0o700)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    with archive.extractfile(entry) as source, target.open("xb") as destination:
                        shutil.copyfileobj(source, destination, 1024**2)
                    check(target.stat().st_size == entry.size, "go_sdk_entry_truncated")
                    target.chmod(0o600 | (entry.mode & 0o100))
    except tarfile.TarError:
        raise input_probe.build.ProbeError("go_sdk_archive_invalid") from None
    return output / "go/bin/go"


def command_environment(output, go):
    return {
        "PATH": str(go.parent) + ":/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": str(output / "home"), "TMPDIR": str(output / "tmp") + "/",
        "LANG": "C", "LC_ALL": "C", "DEVELOPER_DIR": input_probe.build.host.DEVELOPER_DIR,
        "GOENV": "off", "GOTOOLCHAIN": "local", "GOWORK": "off",
        "GOCACHE": str(output / "go-cache"), "GOMODCACHE": str(output / "go-modules"),
        "GOPATH": str(output / "go-path"), "GOPROXY": "https://proxy.golang.org",
        "GOSUMDB": "sum.golang.org", "GOVCS": "*:off",
        "CGO_ENABLED": "1", "CC": "/usr/bin/clang",
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_TERMINAL_PROMPT": "0", "BASH_ENV": os.devnull, "ENV": os.devnull,
    }


def fetch_systemos_prefix():
    end = SYSTEMOS_OFFSET + 2171
    request = urllib.request.Request(input_probe.IPSW_URL, headers={
        "Range": f"bytes={SYSTEMOS_OFFSET}-{end}", "Accept-Encoding": "identity",
    })
    with input_probe.apple_opener().open(request, timeout=30) as response:
        check(response.status == 206 and response.geturl() == input_probe.IPSW_URL
              and response.headers.get("Content-Range") == f"bytes {SYSTEMOS_OFFSET}-{end}/{input_probe.RESTORE_SIZE}"
              and response.headers.get("Content-Encoding", "identity") == "identity",
              "systemos_prefix_response_invalid")
        data = response.read(2173)
    check(len(data) == 2172 and hashlib.sha256(data).hexdigest() == SYSTEMOS_PREFIX_SHA256,
          "systemos_prefix_digest_mismatch")
    return data


def validate_family_report(report):
    keys = {
        "subcache_members_verified", "mapping_count", "slide_region_count", "header_bytes_read",
        "header_set_sha256", "uuid_membership_verified", "global_mapping_nonoverlap", "maximum_mapped_end",
        "fits_seven_gib_all_slides", "baseline_slide_formats_present", "slide_versions", "slide_page_bytes",
        "all_payloads_verified", "signatures_verified", "kernel_runtime",
    }
    check(isinstance(report, dict) and set(report) == keys, "family_report_invalid")
    for key, low, high in (
        ("subcache_members_verified", 79, 79), ("mapping_count", 80, 80*(65536//32)),
        ("slide_region_count", 0, 80*(65536//32)), ("header_bytes_read", 80*456, 80*65536),
        ("maximum_mapped_end", 0x180000000, 13012090880),
    ):
        check(type(report[key]) is int and low <= report[key] <= high, "family_report_invalid")
    check(isinstance(report["header_set_sha256"], str)
          and re.fullmatch(r"[0-9a-f]{64}", report["header_set_sha256"])
          and report["uuid_membership_verified"] is True and report["global_mapping_nonoverlap"] is True
          and type(report["fits_seven_gib_all_slides"]) is bool
          and type(report["baseline_slide_formats_present"]) is bool
          and report["all_payloads_verified"] is False and report["signatures_verified"] is False
          and report["kernel_runtime"] == "NOT_RUN", "family_report_invalid")
    for key, maximum in (("slide_versions", 2**32-1), ("slide_page_bytes", 65536)):
        values = report[key]
        check(isinstance(values, list) and len(values) <= report["slide_region_count"]
              and all(type(value) is int and 0 < value <= maximum for value in values)
              and len(set(values)) == len(values), "family_report_invalid")
    return report


def validate_helper_report(report, family=False, spawn=False):
    allowed = {"status", "phase", "binary_or_key_exported", "full_cache_read", "range_requests",
               "fetched_bytes", "image_format", "path_variant", "prefix", "error"}
    if family or spawn:
        allowed.add("family")
        allowed.add("family_observation")
    if spawn:
        allowed.update(("spawn", "spawn_observation"))
    check(isinstance(report, dict) and set(report) <= allowed
          and isinstance(report.get("phase"), str) and report["phase"] in PHASES
          and report.get("binary_or_key_exported") is False and report.get("full_cache_read") is False,
          "helper_report_invalid")
    for key, maximum in (("range_requests", 1024), ("fetched_bytes", 256*1024**2)):
        if key in report:
            check(type(report[key]) is int and 0 <= report[key] <= maximum, "helper_report_invalid")
    if "image_format" in report:
        check(report["image_format"] in ("naked_apfs", "udif_apfs"), "helper_report_invalid")
    if "path_variant" in report:
        check(type(report["path_variant"]) is int and report["path_variant"] in (0, 1), "helper_report_invalid")
    if "error" in report:
        check(isinstance(report["error"], str) and report["error"] in HELPER_ERRORS, "helper_report_invalid")
    if "family" in report:
        validate_family_report(report["family"])
    if "spawn" in report:
        try:
            spawn_contract.validate_report(report["spawn"])
            check("setter_catalog" in report["spawn"], "spawn_catalog_missing")
        except spawn_contract.SpawnError as error:
            raise input_probe.build.ProbeError(str(error)) from None
    if "spawn_observation" in report:
        observed = report["spawn_observation"]
        bounds = {"image_count": (0, 2**32-1), "target_index": (0, len(spawn_contract.TARGETS)-1),
                  "function_starts_bytes": (1, 1 << 20), "exports_bytes": (1, 1 << 20),
                  "setter_export_count": (1, 96), "setter_index": (0, 95), "setter_bytes_read": (0, 128 << 10)}
        check(isinstance(observed, dict) and 0 < len(observed) <= len(bounds)
              and set(observed) <= set(bounds), "spawn_observation_invalid")
        for key, value in observed.items():
            check(type(value) is int and bounds[key][0] <= value <= bounds[key][1], "spawn_observation_invalid")
    if "family_observation" in report:
        observed = report["family_observation"]
        keys = {"table_offset", "entry_count", "entry_bytes", "prefix_bytes", "file_bytes",
                "table_fits_prefix", "table_fits_file"}
        check(isinstance(observed, dict) and set(observed) == keys, "family_observation_invalid")
        for key, low, high in (("table_offset", 0, 2**32-1), ("entry_count", 79, 79),
                               ("entry_bytes", 56, 56), ("prefix_bytes", 65536, 65536),
                               ("file_bytes", 802816, 802816)):
            check(type(observed[key]) is int and low <= observed[key] <= high, "family_observation_invalid")
        check(type(observed["table_fits_prefix"]) is bool and type(observed["table_fits_file"]) is bool,
              "family_observation_invalid")
    if "prefix" in report:
        prefix = report["prefix"]
        check(isinstance(prefix, dict) and set(prefix) == {"file_bytes", "prefix_bytes", "prefix_sha256"}
              and type(prefix["file_bytes"]) is int and 65536 <= prefix["file_bytes"] <= 16*1024**3
              and type(prefix["prefix_bytes"]) is int and prefix["prefix_bytes"] == 65536
              and isinstance(prefix["prefix_sha256"], str)
              and re.fullmatch(r"[0-9a-f]{64}", prefix["prefix_sha256"]), "helper_report_invalid")
    if report.get("status") == "FAILED":
        check(report.get("error") in HELPER_ERRORS, "helper_report_invalid")
    else:
        check(report.get("status") == "READ_ONLY_CACHE_PREFIX_READ" and report["phase"] == "cache_prefix"
              and {"prefix", "path_variant", "image_format", "range_requests", "fetched_bytes"} <= set(report)
              and "error" not in report and report["range_requests"] > 0 and report["fetched_bytes"] >= 2172,
              "helper_report_invalid")
        check(not (family or spawn) or "family" in report, "family_report_missing")
        check(not spawn or "spawn" in report, "spawn_report_missing")
    return report


def run_command(output, env, args, phase, report, *, cwd=None, timeout=300, allow_failure=False):
    report["phase"] = phase
    log = output / (phase + ".log")
    try:
        with log.open("xb") as stream:
            result = subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                    stdout=stream, stderr=subprocess.STDOUT, timeout=timeout, shell=False)
    except (OSError, subprocess.SubprocessError):
        raise input_probe.build.ProbeError(phase + "_unavailable") from None
    entry = {"phase": phase, "exit_status": result.returncode}
    if result.returncode:
        with log.open("rb") as stream:
            stream.seek(max(0, stream.seek(0, 2)-65536))
            tail = stream.read(65536)
        entry["diagnostics"] = input_probe.build.diagnostics(tail)
        categories = {
            "go_api_undefined": b"undefined:", "go_api_field": b"has no field or method",
            "go_module_sum": b"missing go.sum entry", "go_module_update": b"updates to go.mod needed",
            "go_version_required": b"requires go", "cgo_toolchain": b"cgo:",
            "module_cache_modified": b"has been modified",
        }
        entry["go_diagnostic_categories"] = sorted(name for name, pattern in categories.items() if pattern in tail)
    report["commands"].append(entry)
    check(allow_failure or result.returncode == 0, phase + "_failed")
    return result.returncode, log


def collect(output, family=False, spawn=False):
    if not input_probe.build.host.collect()["metadata_checks_passed"]:
        return {"status": "FAILED", "error": "host_preflight_failed"}
    output = Path(output)
    if output.is_symlink():
        return {"status": "FAILED", "error": "invalid_or_existing_output"}
    output = output.resolve()
    if not output.is_relative_to(ROOT / "out") or output == ROOT / "out" or output.exists():
        return {"status": "FAILED", "error": "invalid_or_existing_output"}
    output.mkdir(parents=True, mode=0o700)
    report = {
        "status": "FAILED",
        "scope": ("fixed-systemos-spawn-function-observations" if spawn else
                  "fixed-systemos-cache-family-metadata" if family else "fixed-systemos-main-cache-prefix-only"),
        "commands": [],
        "ipsw_source": IPSW_SOURCE, "go_version": "1.27.4", "go_apfs_version": "1.0.33",
        "go_apfs_source": "7276edc9498844cb9bc19708372f50b6af5983b8",
        "binary_or_key_exported": False, "owner_age_identity_in_runner": False,
        "full_cache_verified": False, "apfs_seal_verified": False, "filesystem_mounted": False,
        "kernel_modified": False, "ios_runtime": "NOT_RUN", "phone_access": False,
        "licence_clearance": "NOT_CLAIMED", "flash_clearance": "BLOCKED",
    }
    try:
        report["phase"] = "systemos_prefix"
        prefix = fetch_systemos_prefix()
        report["phase"] = "public_restore_key"
        report["public_restore_key_sha256"] = input_probe.fetch_public_restore_key(input_probe.fcs_url(prefix), output)
        report["public_restore_key_source"] = json.loads((output / "public-restore-key-source.json").read_text())
        report["phase"] = "go_toolchain"
        with urllib.request.urlopen(GO_URL, timeout=60) as response:
            archive = response.read(GO_SIZE+1)
        go = unpack_go(archive, output / "sdk")
        del archive
        go_digest = input_probe.build.kdk.file_digest(go)
        check(go_digest == "d4f87582b3289f95d5913feeda16a0682e6ec9ac37b48a600b32b00fb58b1b81",
              "go_executable_digest_mismatch")
        for directory in ("home", "tmp", "go-cache", "go-modules", "go-path", "empty-template"):
            (output / directory).mkdir(mode=0o700)
        env = command_environment(output, go)
        if spawn:
            for name, fixture, words in (
                ("operand", "spawn-operands.s", spawn_contract.CONTROL_WORDS),
                ("leaf", "spawn-leaf-control.s", spawn_contract.LEAF_CONTROL_WORDS),
            ):
                control = output / (name+"-control.o")
                run_command(output, env, ["/usr/bin/xcrun", "clang", "-target", "arm64-apple-macos11",
                                         "-c", "-x", "assembler", str(ROOT / "tests/fixtures" / fixture),
                                         "-o", str(control)], name+"_assembler_control", report)
                check(control.is_file() and not control.is_symlink() and control.stat().st_size <= 65536,
                      "spawn_assembler_control_refused")
                report[name+"_assembler_control"] = spawn_contract.verify_control_object(control.read_bytes(), words)
        run_command(output, env, [str(go), "telemetry", "off"], "go_telemetry_off", report)
        _, log = run_command(output, env, [str(go), "env", "GOTELEMETRY"], "go_telemetry_check", report)
        check(log.read_bytes().strip() == b"off", "go_telemetry_not_disabled")
        _, log = run_command(output, env, [str(go), "version"], "go_version", report)
        check(log.read_bytes().strip() == b"go version go1.27.4 darwin/arm64", "go_version_mismatch")
        source = output / "ipsw"
        git = ["/usr/bin/git", "-c", "core.hooksPath=" + os.devnull, "-c", "core.autocrlf=false",
               "-c", "credential.helper="]
        run_command(output, env, git + ["init", "-q", "--template=" + str(output / "empty-template"), str(source)],
                    "source_init", report)
        run_command(output, env, git + ["-C", str(source), "fetch", "-q", "--depth", "1",
                                      "https://github.com/blacktop/ipsw.git", IPSW_SOURCE],
                    "source_fetch", report, timeout=600)
        run_command(output, env, git + ["-C", str(source), "checkout", "-q", "--detach", IPSW_SOURCE],
                    "source_checkout", report)
        check((source / ".git/HEAD").read_text().strip() == IPSW_SOURCE and (source / "LICENSE").is_file(),
              "ipsw_source_mismatch")
        module_hashes = {name: input_probe.build.kdk.file_digest(source / name) for name in ("go.mod", "go.sum")}
        helper_source = source / "cmd/b2l-cache-prefix"
        helper_source.mkdir()
        report["helper_source_sha256"] = {}
        for name in HELPER_FILES:
            incoming, target = ROOT / "scripts" / name, helper_source / name
            check(incoming.is_file() and not incoming.is_symlink(), "helper_source_invalid")
            data = incoming.read_bytes()
            with target.open("xb") as stream:
                stream.write(data)
            report["helper_source_sha256"][name] = hashlib.sha256(data).hexdigest()
        tests = ["cache-prefix-transport.go", "cache-prefix-transport_test.go",
                 "cache-prefix-files.go", "cache-prefix-files_test.go",
                 "cache-family-metadata.go", "cache-family-metadata_test.go"]
        tests += [name for name in HELPER_FILES if name.startswith("cache-spawn-")]
        _, log = run_command(output, env, [str(go), "test", "-mod=readonly", "-count=1", "-v", *tests],
                             "go_boundary_tests", report, cwd=helper_source, timeout=300)
        text = log.read_text()
        check(len(re.findall(r"^--- PASS: ", text, re.MULTILINE)) == 31 and "--- SKIP:" not in text,
              "go_test_count_mismatch")
        report["go_boundary_tests_passed"] = 31
        binary = output / "cache-prefix-reader"
        run_command(output, env, [str(go), "build", "-mod=readonly", "-buildvcs=false", "-trimpath",
                                 "-o", str(binary), "."], "go_helper_build", report, cwd=helper_source, timeout=600)
        run_command(output, env, [str(go), "mod", "verify"], "go_modules_verify", report, cwd=source)
        check(all(input_probe.build.kdk.file_digest(source / name) == digest for name, digest in module_hashes.items()),
              "module_pins_changed")
        library = output / "go-modules/github.com/blacktop/go-apfs@v1.0.33"
        check(input_probe.build.kdk.file_digest(library / "reader.go") == APFS_READER_SHA256
              and (library / "LICENSE").is_file(), "apfs_reader_pin_mismatch")
        report["helper_sha256"] = input_probe.build.kdk.file_digest(binary)
        arguments = [str(binary), str(output / "keys.json"), str(output / "prefix")]
        if spawn:
            arguments.append("spawn")
        elif family:
            arguments.append("family")
        code, log = run_command(output, env, arguments,
                                "sparse_cache_prefix", report, timeout=300, allow_failure=True)
        with log.open("rb") as stream:
            maximum = 256*1024 if spawn else 65536
            stream.seek(max(0, stream.seek(0, 2)-maximum))
            lines = stream.read(maximum).splitlines()
        candidates = [json.loads(line) for line in lines if line.startswith(b'{"')]
        check(len(candidates) == 1, "helper_report_missing")
        report["acquisition"] = validate_helper_report(candidates[0], family, spawn)
        check(code == 0 and report["acquisition"]["status"] == "READ_ONLY_CACHE_PREFIX_READ", "sparse_reader_failed")
        path = output / "prefix/cache-prefix.bin"
        check(path.is_file() and not path.is_symlink() and path.stat().st_size == 65536, "cache_prefix_file_invalid")
        data = path.read_bytes()
        receipt = report["acquisition"]["prefix"]
        check(hashlib.sha256(data).hexdigest() == receipt["prefix_sha256"], "cache_prefix_digest_mismatch")
        report["geometry"] = geometry.inspect(data, receipt["file_bytes"])
        check(input_probe.build.kdk.file_digest(go) == go_digest
              and input_probe.build.kdk.file_digest(binary) == report["helper_sha256"], "tool_bytes_changed")
        report["status"] = "READ_ONLY_SPAWN_FUNCTIONS_OBSERVED" if spawn else "READ_ONLY_CACHE_GEOMETRY_CHECKED"
    except spawn_contract.SpawnError as error:
        report["error"] = str(error)
    except (input_probe.build.ProbeError, geometry.CacheError) as error:
        report["error"] = str(error)
    except (OSError, ValueError):
        report["error"] = "cache_probe_io_or_format_error"
    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main(argv=None):
    parser = input_probe.build.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--family", action="store_true", help="Inspect member headers/slide metadata, never cache payloads.")
    modes.add_argument("--spawn", action="store_true", help="Observe only fixed bounded spawn functions; no code export.")
    try:
        args = parser.parse_args(argv)
        report = collect(args.output, args.family, args.spawn)
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "cache_probe_io_error"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] in ("READ_ONLY_CACHE_GEOMETRY_CHECKED", "READ_ONLY_SPAWN_FUNCTIONS_OBSERVED") else 1


if __name__ == "__main__":
    raise SystemExit(main())
