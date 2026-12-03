#!/usr/bin/env python3
"""Compile a matched diagnostic-root kernel/helper; no phone or binary export."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


parent = load("root_guarded_build", "ios27-spawn-build.py")
base = parent.base
profile = load("root_source_profile", "prepare-ios27-root.py")
diagnostic = load("root_diagnostic_build", "ios27-diagnostic-build.py")


class RootExperiment(parent.SpawnExperiment):
    def __init__(self, output):
        super().__init__(output)
        self.report.update(profile=profile.PROFILE, geometry_only=False,
                           ios27_userspace="PREINSTALLED_LOCAL_ROOT_REQUIRED_NOT_UPLOADED",
                           readonly_diagnostic_bootstrap=True)

    def prepare_sources(self, sources):
        self.report["phase"] = "compile_matched_diagnostic"
        self.save()
        compiled = diagnostic.collect(self.output / "diagnostic")
        self.report["diagnostic"] = compiled
        if compiled.get("status") != "OWNED_IOS27_DIAGNOSTIC_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED":
            raise base.ProbeError("root_diagnostic_build_failed")
        # Preserve the parent's real source preparation, both geometry macro
        # controls and fatal native guarded-spawn tests; do not prepare twice.
        original = super().prepare_sources(sources)
        try:
            receipt = profile.adapt_prepared(self.output / "prepared", original,
                self.output / "diagnostic/b2l-ios27-runtime-diagnostic", compiled["loading_contract"]["sha256"])
        except profile.RootProfileError as error:
            raise base.ProbeError(str(error)) from None
        self.report["root_bootstrap"] = receipt["root_bootstrap"]
        return receipt


def main(argv=None):
    parser = base.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = base.collect(parser.parse_args(argv).output, RootExperiment)
    except (base.ProbeError, OSError, ValueError):
        report = {"status": "FAILED", "error": "root_build_refused", "kernel_build": "NOT_RUN"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
