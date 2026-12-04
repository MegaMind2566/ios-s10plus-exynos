#!/usr/bin/env python3
"""Compile a matched diagnostic-root kernel/helper; no phone or binary export."""
import hashlib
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
LOCKDOWN_SOURCE_SHA256 = "9c04766eec41ae0ee8749ab698d605604f600ccb37f6d181e2d673f3fba04dcf"
INSTALLED_HELPER_BYTES = 69200
INSTALLED_HELPER_SHA256 = "70dd6dd0f12140981f129b8be9b2a66df70de24dd91befdb915d0ed3f83a6c7e"
FRAMEBUFFER_SWAP_PATH = "iokit/Kernel/arm/B2LFramebuffer.cpp"
FRAMEBUFFER_SWAP_ORIGINAL_SHA256 = "751d0682409199ee391593b475ea3358f52f63b4dff3b49b954339964a404735"
FRAMEBUFFER_SWAP_ADAPTED_SHA256 = "1f6a39792b33caa3a4e40bd0fc1db0fc54474f073ff2ca8c62d7b4d62637b2ca"
FRAMEBUFFER_BEARSSL_MIRROR = "https://github.com/status-im/BearSSL.git"


def transform_lockdown_mode(source):
    text = profile.source_text(source, LOCKDOWN_SOURCE_SHA256)
    anchor = "__startup_func\nvoid\nlockdown_mode_init(void)"
    declaration = """#if defined(ARM64_BOARD_CONFIG_B2L)
/* iOS 27 reads the existing state through a 64-bit sysctl. */
SYSCTL_PROC(_security_mac, OID_AUTO, lockdown_mode_state_public,
    CTLTYPE_QUAD | CTLFLAG_RD | CTLFLAG_LOCKED, &lockdown_mode_state, 0,
    sysctl_handle_int2quad, "Q", "Lockdown Mode state (64-bit)");
#endif

"""
    return profile.replace_once(text, anchor, declaration + anchor).encode("utf-8")


def transform_framebuffer_swap(source):
    text = profile.source_text(source, FRAMEBUFFER_SWAP_ORIGINAL_SHA256)
    size = "#define B2L_FB_SWAP_REC_SIZE          0x588\n"
    text = profile.replace_once(text, size, size + "#define B2L_FB_IOS27_SWAP_REC_SIZE    0x6e0\n")
    old = (
        "\t\tuint8_t rec[B2L_FB_SWAP_REC_SIZE];\n"
        "\t\tif (args->structureInputDescriptor != NULL ||\n"
        "\t\t    args->structureInput == NULL || args->structureInputSize != B2L_FB_SWAP_REC_SIZE) {"
    )
    new = """\t\tuint8_t rec[B2L_FB_SWAP_REC_SIZE];
\t\tconst bool ios27Record = args->structureInputSize == B2L_FB_IOS27_SWAP_REC_SIZE;
\t\tif (ios27Record && (args->scalarInputCount != 0 || args->scalarOutputCount != 0 ||
\t\t    args->structureOutputSize != 0 || args->structureOutputDescriptor != NULL ||
\t\t    args->structureOutputDescriptorSize != 0)) {
\t\t\treturn kIOReturnBadArgument;
\t\t}
\t\t/* 24B119 selector 5 uses the same four-layer CPU scanout fields
\t\t * in a larger in-band record. The blitter only consumes the
\t\t * common fields; retain its existing bounded snapshot. */
\t\tif (args->structureInputDescriptor != NULL || args->structureInput == NULL ||
\t\t    (!ios27Record && args->structureInputSize != B2L_FB_SWAP_REC_SIZE)) {"""
    return profile.replace_once(text, old, new).encode("utf-8")


def framebuffer_swap_identity():
    return {"original_sha256": FRAMEBUFFER_SWAP_ORIGINAL_SHA256,
            "prepared_sha256": FRAMEBUFFER_SWAP_ADAPTED_SHA256,
            "selector": 5, "old_record_bytes": 0x588, "ios27_record_bytes": 0x6e0}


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


class PublicLockdownExperiment(RootExperiment):
    def prepare_sources(self, sources):
        receipt = super().prepare_sources(sources)
        helper = receipt["root_bootstrap"]["helper"]
        if helper["bytes"] != INSTALLED_HELPER_BYTES or helper["sha256"] != INSTALLED_HELPER_SHA256:
            raise base.ProbeError("installed_helper_identity_mismatch")
        prepared = self.output / "prepared"
        relative = "bsd/kern/lockdown_mode.c"
        source = prepared / "xnu" / relative
        if not source.is_file() or source.resolve() != source:
            raise base.ProbeError("lockdown_source_file_refused")
        try:
            updated = transform_lockdown_mode(source.read_bytes())
        except profile.RootProfileError as error:
            raise base.ProbeError(str(error)) from None
        receipt["status"] = "ADAPTING_PUBLIC_LOCKDOWN_STATE"
        profile.base.write_receipt(prepared, receipt)
        source.write_bytes(updated)
        if source.read_bytes() != updated:
            raise base.ProbeError("lockdown_source_write_mismatch")
        digest = hashlib.sha256(updated).hexdigest()
        receipt["profile_files"][relative] = digest
        receipt["public_lockdown_state"] = {"original_sha256": LOCKDOWN_SOURCE_SHA256, "prepared_sha256": digest}
        receipt["status"] = "PREPARED"
        profile.base.write_receipt(prepared, receipt)
        self.report["public_lockdown_state"] = receipt["public_lockdown_state"]
        return receipt

    def compile(self, preflight):
        super().compile(preflight)
        self.report.update(kernel_build="MAKE_SUCCEEDED_INSPECTION_PENDING", phase="public_lockdown_oid_inspect")
        kernel = self.output / self.report["kernel_candidate"]["path"]
        data = kernel.read_bytes()
        for name in (b"lockdown_mode_state", b"lockdown_mode_state_public"):
            if b"\0_sysctl__security_mac_" + name + b"\0" not in data:
                raise base.ProbeError("linked_lockdown_oid_missing")
        self.report["public_lockdown_state"]["linked_oids_checked"] = True
        self.report["kernel_build"] = "BUILT_LOADER_PARSE_CHECKED"


class FramebufferSwapExperiment(PublicLockdownExperiment):
    def checkout(self, name):
        if name != "bearssl":
            return super().checkout(name)
        # The runner's upstream RPC failed twice. This mirror's pinned
        # commit and complete tree matched the official fetch byte for byte.
        source = super().checkout(name, source_url=FRAMEBUFFER_BEARSSL_MIRROR)
        self.report["bearssl_source_url"] = FRAMEBUFFER_BEARSSL_MIRROR
        return source

    def prepare_sources(self, sources):
        receipt = super().prepare_sources(sources)
        prepared = self.output / "prepared"
        source = prepared / "xnu" / FRAMEBUFFER_SWAP_PATH
        if not source.is_file() or source.resolve() != source:
            raise base.ProbeError("framebuffer_swap_source_file_refused")
        try:
            updated = transform_framebuffer_swap(source.read_bytes())
        except profile.RootProfileError as error:
            raise base.ProbeError(str(error)) from None
        digest = hashlib.sha256(updated).hexdigest()
        if digest != FRAMEBUFFER_SWAP_ADAPTED_SHA256:
            raise base.ProbeError("framebuffer_swap_host_identity_mismatch")
        receipt["status"] = "ADAPTING_FRAMEBUFFER_SWAP"
        profile.base.write_receipt(prepared, receipt)
        source.write_bytes(updated)
        if source.read_bytes() != updated:
            raise base.ProbeError("framebuffer_swap_source_write_mismatch")
        receipt["profile_files"][FRAMEBUFFER_SWAP_PATH] = digest
        receipt["framebuffer_swap"] = framebuffer_swap_identity()
        receipt["status"] = "PREPARED"
        profile.base.write_receipt(prepared, receipt)
        self.report["framebuffer_swap"] = receipt["framebuffer_swap"]
        return receipt


def experiment_for(*, public_lockdown_state=False, ios27_swap_record=False):
    if ios27_swap_record:
        return FramebufferSwapExperiment
    return PublicLockdownExperiment if public_lockdown_state else RootExperiment


def main(argv=None):
    parser = base.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--public-lockdown-state", action="store_true")
    parser.add_argument("--ios27-swap-record", action="store_true")
    try:
        args = parser.parse_args(argv)
        experiment = experiment_for(public_lockdown_state=args.public_lockdown_state,
                                    ios27_swap_record=args.ios27_swap_record)
        report = base.collect(args.output, experiment)
    except (base.ProbeError, OSError, ValueError):
        report = {"status": "FAILED", "error": "root_build_refused", "kernel_build": "NOT_RUN"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
