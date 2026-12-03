#!/usr/bin/env python3
"""Prepare a separate matched diagnostic-root kernel; never build/enable/flash."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import struct

ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


spawn = load("root_spawn_parent", "prepare-ios27-spawn.py")
base = spawn.geometry.base
contracts = load("root_helper_contracts", "ios27-loader-contracts.py")
PROFILE = "ios27-experimental-diagnostic-root"
PERSONA_SHA256 = "e73d88c178ed5061ff9ca64cc2564f58072aeee2b1594e1fca7d39310831dbe2"
EXEC_CACHE_SHA256 = "0466632f41090bbf50b15b1988e9c65061cccd8b92fbbc7148cc64eb5ef4ee52"
DETACHED_SHA256 = "f2b9a59f85f071e5585e3b63978ef97397513119e924449bbb5042eccb92c47c"
CORE_SHA256 = "fe2e58bbb96d965faf5a2da1c346bd8e545259a57d693af9c8604d2514756779"
CACHE_SHA256 = "ec0c259f4ab010b662efac29a6bde7902b13a6164af9db21987a4fbd65631670"
JOB_SHA256 = "38222fb2f034d6cac65135c7c001823953e045e599a54edd676f41d7f78c62c9"
EXTENSION_DATA_SHA256 = "0156ba24e4a16f82d56d57f1bcc0554ee2f6b6adb5fe689fe4024d0c74c87cdd"
EXTENSION_CD_SHA256 = "c0b7e06ef5aca0ba94c9b2d97f8a84ea77c2815744770fd5f982778555ee082f"


class RootProfileError(ValueError):
    pass


def check(condition, code):
    if not condition:
        raise RootProfileError(code)


def source_text(source, expected):
    check(type(source) is bytes and hashlib.sha256(source).hexdigest() == expected, "source_identity_mismatch")
    try:
        return source.decode("utf-8")
    except UnicodeError:
        raise RootProfileError("source_encoding_refused") from None


def replace_once(source, old, new):
    check(source.count(old) == 1, "source_anchor_mismatch")
    return source.replace(old, new, 1)


def transform_persona(source):
    text = source_text(source, PERSONA_SHA256)
    return replace_once(text, '#include "b2l_userspace_seed.h"',
                        '#include "b2l-ios27-root-bootstrap.h"').encode("utf-8")


def transform_exec_cache(source):
    text = source_text(source, EXEC_CACHE_SHA256)
    return replace_once(text, '"/private/var/db/b2l-launchd-bootstrap-v3.plist"',
                        '"/private/var/db/b2l-ios27-launchd-cache.plist"').encode("utf-8")


def digest_array(digest):
    check(type(digest) is str and re.fullmatch("[0-9a-f]{64}", digest), "digest_shape_refused")
    return "{"+",".join("0x"+digest[i:i+2] for i in range(0, 64, 2))+"}"


def transform_detached(source):
    text = source_text(source, DETACHED_SHA256)
    start = "static const struct { size_t bytes; uint8_t sha256[32]; } b2l_detached_pins[] = {\n"
    end = "};\nstatic const uint8_t b2l_extension_plist_sha256[32] = "
    check(text.count(start) == text.count(end) == 1, "detached_pin_anchor_mismatch")
    first, last = text.index(start), text.index(end)
    check(first < last, "detached_pin_anchor_mismatch")
    text = text[:first]+start+"    {980, "+digest_array(EXTENSION_CD_SHA256)+"},\n"+text[last:]
    prefix = "static const uint8_t b2l_extension_plist_sha256[32] = "
    first = text.index(prefix)+len(prefix)
    last = text.index(";\n", first)
    return (text[:first]+digest_array(EXTENSION_DATA_SHA256)+text[last:]).encode("utf-8")


def profile_header():
    return replace_once(base.PROFILE_HEADER, "#define B2L_WITH_USERSPACE_BOOTSTRAP 0",
                        "#define B2L_WITH_USERSPACE_BOOTSTRAP 1").replace(
                            "Generated kernel-only preparation profile",
                            "Generated explicit iOS27 diagnostic-root preparation profile")


def pin_header(helper_bytes, helper_sha256):
    check(type(helper_bytes) is int and 32 <= helper_bytes <= 512 << 10, "helper_size_refused")
    roles = ((helper_bytes, "0755", helper_sha256), (761, "0644", JOB_SHA256),
             (2534094, "0644", CACHE_SHA256))
    return ("/* Generated hash metadata only; no executable or Apple cache payload. */\n"
            "static const b2l_boot27_pin b2l_boot27_pins[3] = {\n"+
            "".join("    {"+str(size)+", "+mode+", "+digest_array(digest)+"},\n"
                    for size, mode, digest in roles)+"};\n")


def helper_metadata(path, expected):
    path = Path(path)
    digest_array(expected)
    check(path.is_file() and not path.is_symlink() and 32 <= path.stat().st_size <= 512 << 10,
          "helper_file_refused")
    data = path.read_bytes()
    check(32 <= len(data) <= 512 << 10 and hashlib.sha256(data).hexdigest() == expected,
          "helper_identity_mismatch")
    try:
        result = contracts.inspect_macho(data, "launchd")
    except contracts.ContractError:
        raise RootProfileError("helper_loading_contract_refused") from None
    check(struct.unpack_from("<I", data, 8)[0] == 0x80000002 and result["minimum_os"] == "27.0.0"
          and result["code_signature_bytes"] > 0 and result["links_libSystem"], "helper_loading_contract_refused")
    return result


def adapt_prepared(output, report, helper, helper_sha256):
    """Adapt only the fresh parent just prepared by this caller, never resume it."""
    output = Path(output)
    check(report.get("status") == "PREPARED" and report.get("profile") == spawn.PROFILE
          and report.get("patch_count") == 59 and output.is_dir() and not output.is_symlink(),
          "fresh_parent_profile_required")
    report.update(status="ADAPTING_MATCHED_ROOT", profile=PROFILE, parent_profile=spawn.PROFILE)
    base.write_receipt(output, report)
    try:
        metadata = helper_metadata(helper, helper_sha256)
        core = ROOT / "scripts/b2l-bootstrap27-core.h"
        check(core.is_file() and not core.is_symlink() and hashlib.sha256(core.read_bytes()).hexdigest() == CORE_SHA256,
              "core_source_identity_mismatch")
        kernel = output / "xnu"
        changed = {}
        for name, transform in (("b2l_persona_seed.c", transform_persona),
                                ("b2l_exec_bootstrap_cache.h", transform_exec_cache),
                                ("b2l_amfi_detached.h", transform_detached)):
            path = kernel / "bsd/kern" / name
            check(path.is_file() and not path.is_symlink(), "prepared_source_refused")
            value = transform(path.read_bytes())
            path.write_bytes(value)
            changed[path.relative_to(kernel).as_posix()] = hashlib.sha256(value).hexdigest()
        header = kernel / "bsd/kern" / base.PROFILE_HEADER_NAME
        check(header.read_bytes() == base.PROFILE_HEADER.encode("utf-8"), "parent_profile_header_mismatch")
        header.write_bytes(profile_header().encode("utf-8"))
        changed[header.relative_to(kernel).as_posix()] = hashlib.sha256(header.read_bytes()).hexdigest()
        for name in ("b2l-bootstrap27-core.h", "b2l-ios27-root-bootstrap.h", "b2l-ios27-bootstrap-pins.h"):
            path = kernel / "bsd/kern" / name
            value = (pin_header(metadata["bytes"], helper_sha256).encode("utf-8")
                     if name.endswith("-pins.h") else (ROOT / "scripts" / name).read_bytes())
            with path.open("xb") as target:
                check(target.write(value) == len(value), "new_header_short_write")
            changed[path.relative_to(kernel).as_posix()] = hashlib.sha256(value).hexdigest()
        report["profile_files"].update(changed)
        for name, digest in changed.items():
            if name in report.get("copied_files", {}):
                report["copied_files"][name] = digest
        report["root_bootstrap"] = {
            "preinstalled_files_required": True, "readonly_hash_admission": True,
            "helper": metadata, "job_bytes": 761, "job_sha256": JOB_SHA256,
            "cache_bytes": 2534094, "cache_sha256": CACHE_SHA256,
            "extension_data_sha256": EXTENSION_DATA_SHA256, "extension_cd_sha256": EXTENSION_CD_SHA256,
            "Apple_cache_uploaded": False, "native_migration_invoked": False,
            "old_profiles_unchanged": True, "kernel_runtime": "NOT_RUN",
        }
        report["root_preparer_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        check(helper_metadata(helper, helper_sha256) == metadata, "helper_changed")
        report["status"] = "PREPARED"
    except (RootProfileError, spawn.SpawnPreparationError, base.PreparationError, OSError, UnicodeError) as error:
        code = str(error) if not isinstance(error, (OSError, UnicodeError)) else "root_preparation_io_error"
        report.update(status="FAILED", error=code)
        base.write_receipt(output, report)
        raise RootProfileError(code) from None
    base.write_receipt(output, report)
    return report


def prepare(port_source, xnu_source, output, helper, helper_sha256):
    output = Path(output)
    check(not output.exists() and not output.is_symlink(), "output_exists")
    helper_metadata(helper, helper_sha256)
    core = ROOT / "scripts/b2l-bootstrap27-core.h"
    check(core.is_file() and not core.is_symlink() and hashlib.sha256(core.read_bytes()).hexdigest() == CORE_SHA256,
          "core_source_identity_mismatch")
    try:
        parent = spawn.prepare(port_source, xnu_source, output)
    except spawn.SpawnPreparationError as error:
        raise RootProfileError(str(error)) from None
    return adapt_prepared(output, parent, helper, helper_sha256)


def main(argv=None):
    parser = base.Parser(description=__doc__)
    for name in ("port-source", "xnu-source", "output", "helper"):
        parser.add_argument("--"+name, required=True, type=Path)
    parser.add_argument("--helper-sha256", required=True)
    try:
        args = parser.parse_args(argv)
        report = prepare(args.port_source, args.xnu_source, args.output, args.helper, args.helper_sha256)
    except (RootProfileError, base.PreparationError, OSError, ValueError):
        report = {"status": "FAILED", "error": "root_preparation_refused"}
    print(json.dumps({key: report[key] for key in ("status", "profile", "patch_count", "root_bootstrap",
                                                  "kernel_build", "phone_access", "error") if key in report},
                     sort_keys=True))
    return 0 if report["status"] == "PREPARED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
