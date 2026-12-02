#!/usr/bin/env python3
"""Build only the explicit B2L geometry derivative with existing strict tooling."""

import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


base = load("geometry_kernel_build", "kernel-build-probe.py")
geometry = load("geometry_source_profile", "prepare-ios27-geometry.py")


class GeometryExperiment(base.Experiment):
    def __init__(self, output):
        super().__init__(output)
        self.report.update(profile=geometry.PROFILE, base_profile="kernel-only",
                           ios27_userspace="NOT_PRESENT", geometry_only=True)

    def prepare_sources(self, sources):
        try:
            receipt = geometry.prepare(sources["port"], sources["xnu"], self.output / "prepared")
        except geometry.GeometryError as error:
            raise base.ProbeError(str(error)) from None
        self.report["geometry_adaptation"] = receipt["geometry_adaptation"]
        for name, flags in (("b2l", ["-DARM64_BOARD_CONFIG_B2L=1"]), ("non-b2l", [])):
            self.run(["/usr/bin/xcrun", "clang", "-std=c11", "-Wall", "-Wextra", "-Werror",
                      "-fsyntax-only", *flags, str(self.output / "prepared" / (name+"-shared-region-macros.c"))],
                     "geometry_macros_" + name)
        return receipt


def main(argv=None):
    parser = base.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = base.collect(parser.parse_args(argv).output, GeometryExperiment)
    except base.ProbeError as error:
        report = {"status": "FAILED", "error": str(error), "kernel_build": "NOT_RUN"}
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "geometry_build_io_error", "kernel_build": "NOT_RUN"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
