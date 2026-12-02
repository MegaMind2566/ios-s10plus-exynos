#!/usr/bin/env python3
"""Diagnose sanitizer startup separately from a kernel build. No downloads."""

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("sanitizer_build_probe", ROOT / "scripts/kernel-build-probe.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
SMOKE = """#include <limits.h>
#include <stdlib.h>
int main(int argc, char **argv) {
    if (argc < 2) return 0;
    if (argv[1][0] == 'a') {
        volatile int *p = malloc(sizeof(int));
        if (!p) return 2;
        p[argc] = 7; /* Intentional ASan negative control, never production code. */
        free((void *)p);
    } else {
        volatile int value = INT_MAX;
        return value + 1; /* Intentional fatal UBSan negative control. */
    }
    return 0;
}
"""


def evaluate(phases):
    observed = {item["phase"]: item for item in phases}

    def succeeded(name):
        value = observed.get(name, {}).get("exit_status")
        return type(value) is int and value == 0

    def detected(name, category):
        item = observed.get(name, {})
        value = item.get("exit_status")
        return (type(value) is int and value != 0
                and category in item.get("diagnostics", {}).get("categories", []))

    return {
        "candidate_profile_clean_succeeded": succeeded("candidate_profile_clean"),
        "asan_ubsan_controls_passed": (succeeded("asan_ubsan_clean")
                                     and detected("asan_negative", "address_sanitizer")
                                     and detected("ubsan_negative", "sanitizer_error")),
        "leak_option_reported_unsupported": detected("candidate_profile_clean", "leak_detection_unsupported"),
        "leak_detection_effectiveness": "NOT_TESTED",
    }


def collect(output):
    preflight = probe.host.collect()
    if not preflight["metadata_checks_passed"]:
        return {"status": "FAILED", "error": "host_preflight_failed", "kernel_build": "NOT_RUN"}
    output = Path(output)
    if output.is_symlink():
        raise probe.ProbeError("invalid_or_existing_output")
    output = output.resolve()
    if not output.is_relative_to(ROOT / "out") or output == ROOT / "out" or output.exists():
        raise probe.ProbeError("invalid_or_existing_output")
    output.mkdir(parents=True)
    experiment = probe.Experiment(output)
    experiment.report["scope"] = "sanitizer-smoke-only"
    experiment.report["xcode"] = preflight["xcode"]
    source, binary = output / "smoke.c", output / "smoke"
    source.write_text(SMOKE, encoding="utf-8")
    try:
        experiment.run([
            "/usr/bin/xcrun", "clang", "-arch", "arm64", "-std=c11", "-O1", "-g",
            "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
            "-fno-sanitize-recover=all", "-fno-omit-frame-pointer",
            str(source), "-o", str(binary),
        ], "smoke_compile", timeout=60)
        experiment.env["UBSAN_OPTIONS"] = "halt_on_error=1:print_stacktrace=1"
        for name, argument, options in (
            ("candidate_profile_clean", [], "halt_on_error=1:detect_leaks=1"),
            ("asan_ubsan_clean", [], "halt_on_error=1"),
            ("asan_negative", ["a"], "halt_on_error=1"),
            ("ubsan_negative", ["u"], "halt_on_error=1"),
        ):
            experiment.env["ASAN_OPTIONS"] = options
            try:
                experiment.run([str(binary), *argument], name, timeout=15)
            except probe.ProbeError:
                # Expected negative controls still require a recognized diagnostic.
                # Missing commands, crashes or arbitrary exit 1 cannot pass.
                pass
        experiment.report.update(evaluate(experiment.report["phases"]))
        accepted = (experiment.report["candidate_profile_clean_succeeded"]
                    and experiment.report["asan_ubsan_controls_passed"])
        experiment.report["status"] = "SMOKE_PROFILE_CHECKED" if accepted else "SMOKE_PROFILE_REJECTED"
    except probe.ProbeError as error:
        experiment.report.update(status="FAILED", error=str(error))
    experiment.save()
    return experiment.report


def main(argv=None):
    parser = probe.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = collect(parser.parse_args(argv).output)
    except probe.ProbeError as error:
        report = {"status": "FAILED", "error": str(error), "kernel_build": "NOT_RUN"}
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "smoke_io_error", "kernel_build": "NOT_RUN"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "SMOKE_PROFILE_CHECKED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
