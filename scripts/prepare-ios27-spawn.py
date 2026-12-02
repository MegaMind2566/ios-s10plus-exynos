#!/usr/bin/env python3
"""Prepare only the measured B2L guarded spawn derivative; never build/flash."""

import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spawn_geometry_parent", ROOT / "scripts/prepare-ios27-geometry.py")
geometry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(geometry)
PROFILE = "kernel-only-ios27-spawn-guarded"
MARKER = "B2L_IOS27_GUARDED_SPAWN"
EXEC_SHA256 = "d6f84539ea0a0e8723a27bee45ae51f4774b33426057d79ffca519d6b2b9d3ae"
OLD_HEADER_SHA256 = "9c7a4e919053b0991784784c2da71cba60b7366a5e279edca630df66896d5eb3"
EVIDENCE_DIRECTORY = ROOT / "docs/evidence"
EVIDENCE = {
    "leaf": ("2026-12-02-ios27-spawn-native-02.json", "f76975f7ea735f37df4e78c8496d22b1b92f66e5d8e9c6142d284ee2198d4273"),
    "control": ("2026-12-02-ios27-spawn-security-control-native-01.json", "06a9e433e1f44ef354315a6ee27d0cad5a543844d8de1160bbf13067db49159f"),
    "layout": ("2026-12-02-ios27-spawn-baseline-layout.json", "040f5e49d38baf0954e5609673a39675a109257eaea19ff9a45040fddd864829"),
    "decoder": ("2026-12-02-ios27-spawn-decoder.json", "ad0b0891f0c74f7afa1e7804f735c2f1048a2ae676fbe0c42e129ed0348bfd3b"),
}
INCLUDE = "#include <libkern/libkern.h>\n"
DECLARATION = "\tvm_size_t px_sa_offset = offsetof(struct _posix_spawnattr, psa_ports);\n"
COPY_CALL = "\t\t\tif ((error = copyin(px_args.attrp, &px_sa, px_sa_offset)) != 0) {\n"


class SpawnPreparationError(Exception):
    pass


def check(condition, code):
    if not condition:
        raise SpawnPreparationError(code)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_evidence():
    records = {}
    for key, (name, expected) in EVIDENCE.items():
        path = EVIDENCE_DIRECTORY / name
        check(path.is_file() and not path.is_symlink() and path.stat().st_size <= 16384
              and digest(path) == expected, "spawn_evidence_mismatch")
        records[key] = json.loads(path.read_bytes())
    leaf, control, layout, decoder = (records[key] for key in ("leaf", "control", "layout", "decoder"))
    check(leaf["run_id"] == 46979968597 and leaf["conclusion"] == "success" and leaf["leaf_patterns_verified"] == 19
          and control["run_id"] == 46984906788 and control["conclusion"] == "success"
          and control["control"]["actual_wrapper_text_identical"] is True
          and control["control"]["text_bytes"] == 60
          and layout["attribute_size_bytes"] == 248 and layout["field_offsets"]["psa_ports"] == 192
          and layout["header_sha256"] == OLD_HEADER_SHA256
          and decoder["fatal_asan_ubsan_host_tests_passed"] is True, "spawn_evidence_mismatch")
    template = ROOT / "scripts/b2l-spawn27.h"
    check(template.is_file() and not template.is_symlink() and template.stat().st_size <= 16384
          and digest(template) == decoder["header_sha256"], "spawn_decoder_source_mismatch")
    return records


def transform_exec(source):
    check(MARKER not in source, "spawn_source_already_profiled")
    check(source.count("px_sa_offset") == 2, "spawn_exec_anchor_mismatch")
    for anchor in (INCLUDE, DECLARATION, COPY_CALL):
        check(source.count(anchor) == 1, "spawn_exec_anchor_mismatch")
    source = source.replace(INCLUDE, INCLUDE + "/* "+MARKER+" */\n"
                            '#if defined(ARM64_BOARD_CONFIG_B2L)\n#include "b2l-spawn27.h"\n#endif\n', 1)
    source = source.replace(DECLARATION, "#if !defined(ARM64_BOARD_CONFIG_B2L)\n"+DECLARATION+"#endif\n", 1)
    replacement = (
        "#if defined(ARM64_BOARD_CONFIG_B2L)\n"
        "\t\t\tif ((error = b2l_spawn27_copyin(px_args.attrp, &px_sa, px_args.attr_size, is_64)) != 0) {\n"
        "#else\n"+COPY_CALL+"#endif\n"
    )
    return source.replace(COPY_CALL, replacement, 1)


def prepare(port_source, xnu_source, output):
    output = Path(output)
    check(not output.exists() and not output.is_symlink(), "output_exists")
    evidence = read_evidence()
    report = None
    try:
        report = geometry.prepare(port_source, xnu_source, output)
        report.update(profile=PROFILE, parent_profile=geometry.PROFILE, status="ADAPTING_SPAWN")
        geometry.base.write_receipt(output, report)
        kernel = output / "xnu"
        path, old_header = kernel / "bsd/kern/kern_exec.c", kernel / "bsd/sys/spawn_internal.h"
        for candidate, expected in ((path, EXEC_SHA256), (old_header, OLD_HEADER_SHA256)):
            check(candidate.is_file() and not candidate.is_symlink()
                  and candidate.resolve().is_relative_to(kernel.resolve()) and digest(candidate) == expected,
                  "spawn_prepared_source_mismatch")
        decoder = kernel / "bsd/kern/b2l-spawn27.h"
        check(not decoder.exists() and not decoder.is_symlink(), "spawn_decoder_output_exists")
        changed = transform_exec(path.read_text(encoding="utf-8"))
        path.write_text(changed, encoding="utf-8", newline="\n")
        with decoder.open("xb") as stream:
            stream.write((ROOT / "scripts/b2l-spawn27.h").read_bytes())
        for candidate in (path, decoder):
            relative = candidate.relative_to(kernel).as_posix()
            report["profile_files"][relative] = digest(candidate)
            if relative in report.get("copied_files", {}):
                report["copied_files"][relative] = digest(candidate)
        report["spawn_preparer_sha256"] = digest(Path(__file__))
        report["spawn_adaptation"] = {
            "evidence_sha256": {key: value[1] for key, value in EVIDENCE.items()},
            "source_exec_before_sha256": EXEC_SHA256, "source_exec_after_sha256": digest(path),
            "decoder_sha256": digest(decoder), "b2l_only": True, "wire_attribute_bytes": 256,
            "wire_prefix_read_bytes": 200, "legacy_attribute_bytes": 248, "legacy_prefix_bytes": 192,
            "legacy_and_32bit_copyin_preserved": True, "unknown_64bit_sizes_refused": True,
            "unknown_security_or_option_bits_refused": True, "nonzero_sanitizers_refused": True,
            "separate_descriptor_pointers_preserved": True, "full_modern_policy_implemented": False,
            "sanitizer_requests_implemented": False, "kernel_runtime": "NOT_RUN",
        }
        check(digest(decoder) == evidence["decoder"]["header_sha256"], "spawn_decoder_copy_mismatch")
        report["status"] = "PREPARED"
    except (SpawnPreparationError, geometry.GeometryError, geometry.base.PreparationError, OSError, UnicodeError) as error:
        code = str(error) if not isinstance(error, (OSError, UnicodeError)) else "spawn_preparation_io_error"
        if report is not None:
            report.update(status="FAILED", error=code)
            geometry.base.write_receipt(output, report)
        raise SpawnPreparationError(code) from None
    geometry.base.write_receipt(output, report)
    return report


def main(argv=None):
    parser = geometry.base.Parser(description=__doc__)
    for name in ("port-source", "xnu-source", "output"):
        parser.add_argument("--"+name, required=True, type=Path)
    try:
        args = parser.parse_args(argv)
        report = prepare(args.port_source, args.xnu_source, args.output)
    except (SpawnPreparationError, geometry.GeometryError, OSError, ValueError) as error:
        report = {"status": "FAILED", "error": str(error) if isinstance(error, SpawnPreparationError) else "spawn_preparation_error"}
    print(json.dumps({key: report[key] for key in ("status", "profile", "patch_count", "spawn_adaptation",
                                                  "kernel_build", "phone_access", "error") if key in report}, sort_keys=True))
    return 0 if report["status"] == "PREPARED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
