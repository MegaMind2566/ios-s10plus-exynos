#!/usr/bin/env python3
"""Build only the guarded B2L spawn subset on the measured geometry derivative."""

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


geometry_build = load("spawn_parent_build", "ios27-geometry-build.py")
base = geometry_build.base
spawn = load("spawn_preparer", "prepare-ios27-spawn.py")


class SpawnExperiment(geometry_build.GeometryExperiment):
    def __init__(self, output):
        super().__init__(output)
        self.report.update(profile=spawn.PROFILE, geometry_only=False, spawn_adapter_subset_only=True,
                           full_modern_policy_implemented=False, ios27_userspace="NOT_PRESENT")

    def prepare_sources(self, sources):
        try:
            receipt = spawn.prepare(sources["port"], sources["xnu"], self.output / "prepared")
        except spawn.SpawnPreparationError as error:
            raise base.ProbeError(str(error)) from None
        self.report["geometry_adaptation"] = receipt["geometry_adaptation"]
        self.report["spawn_adaptation"] = receipt["spawn_adaptation"]
        for name, flags in (("b2l", ["-DARM64_BOARD_CONFIG_B2L=1"]), ("non-b2l", [])):
            self.run(["/usr/bin/xcrun", "clang", "-std=c11", "-Wall", "-Wextra", "-Werror",
                      "-fsyntax-only", *flags, str(self.output / "prepared" / (name+"-shared-region-macros.c"))],
                     "geometry_macros_"+name)
        binary = self.output / "spawn27-decoder-tests"
        self.run(["/usr/bin/xcrun", "clang", "-std=c11", "-O1", "-g", "-Wall", "-Wextra", "-Werror",
                  "-pedantic-errors", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                  "-fno-omit-frame-pointer", "-I", str(ROOT / "scripts"),
                  str(ROOT / "tests/fixtures/test-spawn27-decoder.c"), "-o", str(binary)],
                 "spawn_decoder_host_compile")
        original_env = dict(self.env)
        self.env.update(base.loader_sanitizer_environment())
        try:
            self.run([str(binary)], "spawn_decoder_host_test")
        finally:
            self.env.clear()
            self.env.update(original_env)
        self.report["spawn_decoder_host_test"] = {
            "original_fixture": True, "fatal_asan": True, "fatal_ubsan": True,
            "leak_detection": "NOT_RUN", "xnu_runtime": "NOT_RUN",
        }
        return receipt


def main(argv=None):
    parser = base.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = base.collect(parser.parse_args(argv).output, SpawnExperiment)
    except base.ProbeError as error:
        report = {"status": "FAILED", "error": str(error), "kernel_build": "NOT_RUN"}
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "spawn_build_io_error", "kernel_build": "NOT_RUN"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
