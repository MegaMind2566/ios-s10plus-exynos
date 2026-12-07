#!/usr/bin/env python3
"""Build and encrypt exactly the matched kernel and original diagnostic helper."""
import json
import os
from pathlib import Path

import importlib.util

ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


build = load("matched_root_build", "ios27-root-build.py")
old = load("existing_private_delivery", "private-kernel-delivery.py")
build_inject = load("libb2l_inject_build", "build-libb2l-inject.py")


def validated_candidates(work, report, *, public_lockdown_state=False, ios27_swap_record=False,
                         ios27_hfs_attributes=False, ios27_software_edr=False, ios27_ufs_read_sync=False,
                         ios27_software_render=False, ios27_compositor_dvfs=False, ios27_ui_inject=False,
                         ios27_brightness_scale=False, ios27_bgra_scanout=False, ios27_native_edr_config=False):
    revisions = {name: pin for name, (_, pin) in build.base.SOURCES.items()}
    if (report.get("status") != "COMPLETED" or report.get("kernel_build") != "BUILT_LOADER_PARSE_CHECKED"
            or report.get("profile") != build.profile.PROFILE
            or report.get("baseline_inputs_unchanged") is not True
            or report.get("source_revisions") != revisions):
        raise build.base.ProbeError("matched_root_build_not_accepted")
    ios27_bgra_scanout = ios27_bgra_scanout or ios27_native_edr_config
    ios27_brightness_scale = ios27_brightness_scale or ios27_bgra_scanout
    if (ios27_brightness_scale and ios27_ui_inject) or (ios27_native_edr_config and ios27_software_edr):
        raise build.base.ProbeError("incompatible_display_variants")
    if ("bgra_scanout" in report) != ios27_bgra_scanout or (
            ios27_bgra_scanout and report["bgra_scanout"] != build.bgra_scanout_identity(linked=True)):
        raise build.base.ProbeError("matched_bgra_scanout_variant_mismatch")
    if ("brightness_scale" in report) != ios27_brightness_scale or (
            ios27_brightness_scale and report["brightness_scale"] != build.brightness_scale_identity(linked=True)):
        raise build.base.ProbeError("matched_brightness_scale_variant_mismatch")
    ios27_compositor_dvfs = ios27_compositor_dvfs or ios27_ui_inject or ios27_brightness_scale
    # The DVFS clock pin is layered on the software-render accelerator stand-in.
    ios27_software_render = ios27_software_render or ios27_compositor_dvfs
    # The software-render accelerator is layered on the full ufs-read-sync chain.
    ios27_ufs_read_sync = ios27_ufs_read_sync or ios27_software_render
    if ("software_render" in report) != ios27_software_render or (
            ios27_software_render and report["software_render"] != build.software_render_identity(linked=True)):
        raise build.base.ProbeError("matched_software_render_variant_mismatch")
    if ("dvfs" in report) != ios27_compositor_dvfs or (
            ios27_compositor_dvfs and report["dvfs"] != build.dvfs_identity(linked=True)):
        raise build.base.ProbeError("matched_compositor_dvfs_variant_mismatch")
    if ("ui_inject" in report) != ios27_ui_inject or (
            ios27_ui_inject and report["ui_inject"] != build.exec_inject_identity(linked=True)):
        raise build.base.ProbeError("matched_ui_inject_variant_mismatch")
    needs_edr = ios27_software_edr or ios27_ufs_read_sync
    needs_hfs = ios27_hfs_attributes or needs_edr
    needs_framebuffer = ios27_swap_record or needs_hfs
    needs_lockdown = public_lockdown_state or needs_framebuffer
    if ("public_lockdown_state" in report) != needs_lockdown or (
            needs_lockdown and report["public_lockdown_state"].get("linked_oids_checked") is not True):
        raise build.base.ProbeError("matched_lockdown_variant_mismatch")
    if ("framebuffer_swap" in report) != needs_framebuffer or (
            needs_framebuffer and report["framebuffer_swap"] != build.framebuffer_swap_identity()):
        raise build.base.ProbeError("matched_framebuffer_variant_mismatch")
    if needs_framebuffer and report.get("bearssl_source_url") != build.FRAMEBUFFER_BEARSSL_MIRROR:
        raise build.base.ProbeError("matched_bearssl_transport_mismatch")
    if ("hfs_attributes" in report) != needs_hfs or (
            needs_hfs and report["hfs_attributes"] != build.hfs_attributes_identity(linked=True)):
        raise build.base.ProbeError("matched_hfs_attributes_variant_mismatch")
    for key, wanted, identity in (
            ("software_edr", needs_edr and not ios27_native_edr_config, build.software_edr_identity),
            ("native_edr_config", ios27_native_edr_config, build.native_edr_config_identity)):
        if (key in report) != wanted or (wanted and report[key] != identity(linked=True)):
            raise build.base.ProbeError(f"matched_{key}_variant_mismatch")
    if ("ufs_read_sync" in report) != ios27_ufs_read_sync or (
            ios27_ufs_read_sync and report["ufs_read_sync"] != build.ufs_read_sync_identity()):
        raise build.base.ProbeError("matched_ufs_read_sync_variant_mismatch")
    kernel, metadata = build.base.kernel_output(work)
    if metadata != report.get("kernel_candidate"):
        raise build.base.ProbeError("matched_kernel_receipt_mismatch")
    diagnostic = report.get("diagnostic", {})
    if diagnostic.get("status") != "OWNED_IOS27_DIAGNOSTIC_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED":
        raise build.base.ProbeError("matched_diagnostic_not_accepted")
    helper = work / "diagnostic/b2l-ios27-runtime-diagnostic"
    expected = diagnostic.get("loading_contract", {}).get("sha256")
    actual = build.profile.helper_metadata(helper, expected)
    bootstrap = report.get("root_bootstrap", {})
    cache_sha256 = (build.SOFTWARE_EDR_CACHE_SHA256 if needs_edr and not ios27_native_edr_config
                    else build.profile.CACHE_SHA256)
    if (actual != diagnostic.get("loading_contract") or actual != bootstrap.get("helper")
            or bootstrap.get("cache_sha256") != cache_sha256
            or bootstrap.get("job_sha256") != build.profile.JOB_SHA256):
        raise build.base.ProbeError("matched_helper_or_cache_receipt_mismatch")
    if needs_lockdown and (actual["bytes"] != build.INSTALLED_HELPER_BYTES
                           or actual["sha256"] != build.INSTALLED_HELPER_SHA256):
        raise build.base.ProbeError("installed_helper_identity_mismatch")
    return kernel, metadata, helper, actual


def collect(output, public_recipient, *, public_lockdown_state=False, ios27_swap_record=False,
            ios27_hfs_attributes=False, ios27_software_edr=False, ios27_ufs_read_sync=False,
            ios27_software_render=False, ios27_compositor_dvfs=False, ios27_ui_inject=False,
            ios27_brightness_scale=False, ios27_bgra_scanout=False, ios27_native_edr_config=False):
    transfer = old.transfer
    transfer.recipient(public_recipient)
    if not build.base.host.collect()["metadata_checks_passed"]:
        return {"status": "FAILED", "error": "host_preflight_failed", "plaintext_exported": False}
    output = Path(output)
    if output.is_symlink() or output.exists() or output.resolve() == ROOT / "out" \
            or not output.resolve().is_relative_to(ROOT / "out"):
        raise build.base.ProbeError("invalid_or_existing_output")
    experiment = build.experiment_for(public_lockdown_state=public_lockdown_state,
                                      ios27_swap_record=ios27_swap_record,
                                      ios27_hfs_attributes=ios27_hfs_attributes,
                                      ios27_software_edr=ios27_software_edr,
                                      ios27_ufs_read_sync=ios27_ufs_read_sync,
                                      ios27_software_render=ios27_software_render,
                                      ios27_compositor_dvfs=ios27_compositor_dvfs,
                                      ios27_brightness_scale=ios27_brightness_scale,
                                      ios27_bgra_scanout=ios27_bgra_scanout,
                                      ios27_native_edr_config=ios27_native_edr_config,
                                      ios27_ui_inject=ios27_ui_inject)
    output.mkdir(parents=True, mode=0o700)
    age = old.prepare_age(output / "age-tool")
    old.verify_recipient(age, public_recipient, output)
    report = build.base.collect(output / "probe", experiment)
    if report["status"] != "COMPLETED":
        return {"status": "BUILD_FAILED", "build": report, "plaintext_exported": False}
    kernel, metadata, helper, helper_metadata = validated_candidates(
        output / "probe", report, public_lockdown_state=public_lockdown_state,
        ios27_swap_record=ios27_swap_record, ios27_hfs_attributes=ios27_hfs_attributes,
        ios27_software_edr=ios27_software_edr, ios27_ufs_read_sync=ios27_ufs_read_sync,
        ios27_software_render=ios27_software_render, ios27_compositor_dvfs=ios27_compositor_dvfs,
        ios27_ui_inject=ios27_ui_inject, ios27_brightness_scale=ios27_brightness_scale,
        ios27_bgra_scanout=ios27_bgra_scanout, ios27_native_edr_config=ios27_native_edr_config)
    if transfer.digest(age) != old.AGE_BINARY_SHA256:
        raise build.base.ProbeError("age_binary_changed")
    sealed = output / "sealed"
    encrypted_kernel = transfer.encrypt(kernel, metadata["sha256"], public_recipient, age, sealed)
    helper_cipher = sealed / "diagnostic.age"
    transfer.run_age(age, ["-e", "-r", public_recipient, "-o", str(helper_cipher), str(helper)],
                     sealed, "age_diagnostic_encrypt")
    transfer.checked_ciphertext(helper_cipher)
    if not helper_metadata["bytes"] < helper_cipher.stat().st_size <= helper_metadata["bytes"]+1048576:
        raise build.base.ProbeError("diagnostic_ciphertext_bounds_refused")
    transfer.checked_kernel(kernel, metadata["sha256"], metadata["bytes"])
    if build.profile.helper_metadata(helper, helper_metadata["sha256"]) != helper_metadata:
        raise build.base.ProbeError("diagnostic_source_changed")
    if transfer.digest(age) != old.AGE_BINARY_SHA256:
        raise build.base.ProbeError("age_binary_changed")
    # The UI-inject payload (libb2l-inject.dylib) is built and encrypted as a
    # third owned component only for the ui-inject variant; it is published to
    # /usr/local/libexec in the root image locally, after decryption.
    inject_encryption = None
    if ios27_ui_inject:
        inject_build = build_inject.collect(output / "inject-build")
        if inject_build.get("status") != "OWNED_LIBB2L_INJECT_COMPILED_SIGNED_INSPECTED_NOT_EXECUTED":
            return {"status": "BUILD_FAILED", "inject_build": inject_build, "plaintext_exported": False}
        dylib = output / "inject-build" / "libb2l-inject.dylib"
        inject_cipher = sealed / "inject.age"
        transfer.run_age(age, ["-e", "-r", public_recipient, "-o", str(inject_cipher), str(dylib)],
                         sealed, "age_inject_encrypt")
        transfer.checked_ciphertext(inject_cipher)
        if not inject_build["binary_bytes"] < inject_cipher.stat().st_size <= inject_build["binary_bytes"] + 1048576:
            raise build.base.ProbeError("inject_ciphertext_bounds_refused")
        if transfer.digest(age) != old.AGE_BINARY_SHA256:
            raise build.base.ProbeError("age_binary_changed")
        inject_encryption = {
            "plaintext_bytes": inject_build["binary_bytes"], "plaintext_sha256": inject_build["binary_sha256"],
            "ciphertext_bytes": inject_cipher.stat().st_size, "ciphertext_sha256": transfer.digest(inject_cipher),
            "install_name": build.EXEC_INJECT_DYLIB_PATH,
        }
    result = {
        "status": "ENCRYPTED_MATCHED_ROOT_COMPONENTS_READY", "build": report,
        "kernel_encryption": encrypted_kernel,
        "diagnostic_encryption": {
            "plaintext_bytes": helper_metadata["bytes"], "plaintext_sha256": helper_metadata["sha256"],
            "ciphertext_bytes": helper_cipher.stat().st_size, "ciphertext_sha256": transfer.digest(helper_cipher),
        },
        "inject_encryption": inject_encryption,
        "plaintext_exported": False, "private_identity_in_runner": False,
        "Apple_userspace_cache_uploaded": False, "phone_access": False,
        "ios_runtime": "NOT_RUN", "flash_clearance": "BLOCKED",
    }
    (output / "delivery.json").write_text(json.dumps(result, indent=2, sort_keys=True)+"\n",
                                        encoding="utf-8", newline="\n")
    return result


def main(argv=None):
    parser = build.base.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--public-lockdown-state", action="store_true")
    parser.add_argument("--ios27-swap-record", action="store_true")
    parser.add_argument("--ios27-hfs-attributes", action="store_true")
    parser.add_argument("--ios27-software-edr", action="store_true")
    parser.add_argument("--ios27-ufs-read-sync", action="store_true")
    parser.add_argument("--ios27-software-render", action="store_true")
    parser.add_argument("--ios27-compositor-dvfs", action="store_true")
    parser.add_argument("--ios27-brightness-scale", action="store_true")
    parser.add_argument("--ios27-bgra-scanout", action="store_true")
    parser.add_argument("--ios27-native-edr-config", action="store_true")
    parser.add_argument("--ios27-ui-inject", action="store_true")
    try:
        args = parser.parse_args(argv)
        result = collect(args.output, os.environ.get("AGE_RECIPIENT", ""),
                         public_lockdown_state=args.public_lockdown_state,
                         ios27_swap_record=args.ios27_swap_record,
                         ios27_hfs_attributes=args.ios27_hfs_attributes,
                         ios27_software_edr=args.ios27_software_edr,
                         ios27_ufs_read_sync=args.ios27_ufs_read_sync,
                         ios27_software_render=args.ios27_software_render,
                         ios27_compositor_dvfs=args.ios27_compositor_dvfs,
                         ios27_brightness_scale=args.ios27_brightness_scale,
                         ios27_bgra_scanout=args.ios27_bgra_scanout,
                         ios27_native_edr_config=args.ios27_native_edr_config,
                         ios27_ui_inject=args.ios27_ui_inject)
    except (build.base.ProbeError, old.probe.ProbeError, old.transfer.TransferError, OSError, ValueError):
        result = {"status": "FAILED", "error": "matched_delivery_refused", "plaintext_exported": False}
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "ENCRYPTED_MATCHED_ROOT_COMPONENTS_READY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
