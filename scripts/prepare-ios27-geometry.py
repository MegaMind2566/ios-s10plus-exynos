#!/usr/bin/env python3
"""Prepare an explicit B2L-only geometry derivative; never build or flash it."""

import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("geometry_base_preparer", ROOT / "scripts/prepare-kernel.py")
base = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(base)
PROFILE = "kernel-only-ios27-geometry"
REGION_BYTES = 7 * 1024**3
BASE_HEADER_SHA256 = "386b5a7d1c11f2b3a8a2cbb28b4ee5b2265e73d1be7bd3e6eb608007852d4d1f"
EVIDENCE_PATH = ROOT / "docs/evidence/2026-12-02-ios27-cache-native-01.json"
EVIDENCE_SHA256 = "5d418bebfd7c0900bd5e0ddd96a66db6dc349f301ad1dca8f6b76f85669c9dbf"
HEADER_PATH = "osfmk/mach/shared_region.h"
MARKER = "B2L_IOS27_SHARED_CACHE_GEOMETRY"
BASE_LINE = "#define SHARED_REGION_BASE_ARM64                0x180000000ULL\n"
SIZE_LINE = "#define SHARED_REGION_SIZE_ARM64                0x180000000ULL\n"
NESTING_LINE = "#define SHARED_REGION_NESTING_SIZE_ARM64        SHARED_REGION_SIZE_ARM64\n"


class GeometryError(Exception):
    """Fixed public diagnostic, never raw compiler/source data."""


def check(condition, code):
    if not condition:
        raise GeometryError(code)


def read_evidence(path=None):
    path = EVIDENCE_PATH if path is None else Path(path)
    check(path.is_file() and not path.is_symlink() and path.stat().st_size <= 16384, "geometry_evidence_mismatch")
    data = path.read_bytes()
    check(hashlib.sha256(data).hexdigest() == EVIDENCE_SHA256, "geometry_evidence_mismatch")
    record = json.loads(data)
    check(record["status"] == "READ_ONLY_CACHE_GEOMETRY_CHECKED" and record["run_id"] == 46950606288
          and record["shared_region_start"] == 0x180000000
          and record["required_region_bytes"] == record["shared_region_bytes"] + record["maximum_slide_bytes"]
          and 6*1024**3 < record["required_region_bytes"] <= REGION_BYTES, "geometry_evidence_mismatch")
    return record


def transform_shared_region(source):
    check(MARKER not in source, "shared_region_already_profiled")
    for anchor in (BASE_LINE, SIZE_LINE, NESTING_LINE):
        check(source.count(anchor) == 1, "shared_region_anchor_mismatch")
    replacement = (
        "/* " + MARKER + ": measured cache/slide span; virtual space only. */\n"
        "#if defined(ARM64_BOARD_CONFIG_B2L)\n"
        "#define SHARED_REGION_SIZE_ARM64                0x1C0000000ULL\n"
        "#else\n" + SIZE_LINE + "#endif\n"
    )
    return source.replace(SIZE_LINE, replacement, 1)


def macro_probes(source):
    start = source.find(BASE_LINE)
    end = source.find("#define SHARED_REGION_NESTING_MIN_ARM64", start)
    check(start >= 0 and end > start and MARKER in source[start:end], "shared_region_probe_anchor_mismatch")
    block = source[start:end]
    return {
        name: block + (
            f'\n_Static_assert(SHARED_REGION_BASE_ARM64 == 0x180000000ULL, "base changed");\n'
            f'_Static_assert(SHARED_REGION_SIZE_ARM64 == 0x{size:X}ULL, "wrong region size");\n'
            '_Static_assert(SHARED_REGION_NESTING_SIZE_ARM64 == SHARED_REGION_SIZE_ARM64, "nesting mismatch");\n'
            "int main(void) { return 0; }\n"
        )
        for name, size in (("b2l", REGION_BYTES), ("non-b2l", 6*1024**3))
    }


def prepare(port_source, xnu_source, output):
    output = Path(output)
    check(not output.exists() and not output.is_symlink(), "output_exists")
    evidence = read_evidence()
    report = None
    try:
        report = base.prepare(port_source, xnu_source, output, "kernel-only")
        report.update(profile=PROFILE, base_profile="kernel-only", status="ADAPTING_GEOMETRY")
        base.write_receipt(output, report)
        path = output / "xnu" / HEADER_PATH
        check(path.is_file() and not path.is_symlink()
              and path.resolve().is_relative_to((output / "xnu").resolve()), "shared_region_source_mismatch")
        original = path.read_bytes()
        check(hashlib.sha256(original).hexdigest() == BASE_HEADER_SHA256, "shared_region_source_mismatch")
        changed = transform_shared_region(original.decode("utf-8"))
        path.write_text(changed, encoding="utf-8", newline="\n")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        report["profile_files"][HEADER_PATH] = digest
        if HEADER_PATH in report.get("copied_files", {}):
            report["copied_files"][HEADER_PATH] = digest
        report["geometry_preparer_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        report["geometry_adaptation"] = {
            "evidence_run_id": evidence["run_id"], "evidence_sha256": EVIDENCE_SHA256,
            "cache_prefix_sha256": evidence["prefix_sha256"], "base_region_bytes": 6*1024**3,
            "selected_region_bytes": REGION_BYTES, "required_region_bytes": evidence["required_region_bytes"],
            "advertised_span_margin_bytes": REGION_BYTES-evidence["required_region_bytes"],
            "b2l_only": True, "non_b2l_region_unchanged": True, "physical_ram_allocation": False,
            "source_header_before_sha256": BASE_HEADER_SHA256, "source_header_after_sha256": digest,
            "kernel_runtime": "NOT_RUN",
        }
        for name, text in macro_probes(changed).items():
            (output / (name + "-shared-region-macros.c")).write_text(text, encoding="utf-8", newline="\n")
        report["status"] = "PREPARED"
    except (GeometryError, base.PreparationError, OSError, UnicodeError) as error:
        code = str(error) if isinstance(error, (GeometryError, base.PreparationError)) else "geometry_preparation_io_error"
        if report is not None:
            report.update(status="FAILED", error=code)
            base.write_receipt(output, report)
        raise GeometryError(code) from None
    base.write_receipt(output, report)
    return report


def main(argv=None):
    parser = base.Parser(description=__doc__)
    for name in ("port-source", "xnu-source", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    try:
        args = parser.parse_args(argv)
        report = prepare(args.port_source, args.xnu_source, args.output)
    except (GeometryError, base.PreparationError) as error:
        report = {"status": "FAILED", "error": str(error)}
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "geometry_preparation_io_error"}
    print(json.dumps({key: report[key] for key in ("status", "profile", "patch_count", "geometry_adaptation",
                                                  "kernel_build", "phone_access", "error") if key in report},
                     sort_keys=True))
    return 0 if report["status"] == "PREPARED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
