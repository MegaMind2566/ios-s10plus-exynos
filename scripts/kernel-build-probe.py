#!/usr/bin/env python3
"""Private-output, manual native kernel experiment. Never upload or flash."""

import argparse
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


prep = load("probe_preparation", "prepare-kernel.py")
runtime = load("probe_runtime", "runtime-inventory.py")
host, kdk = runtime.host, runtime.kdk
SOURCES = {
    "port": ("https://github.com/orhunnx/beyond2lte-ios.git", prep.PORT_REVISION),
    "xnu": ("https://github.com/apple-oss-distributions/xnu.git", prep.XNU_REVISION),
    "pthread": ("https://github.com/apple-oss-distributions/libpthread.git", "1f4f5265b319111142f1bf3a27d4484ef5a98314"),
    "hfs": ("https://github.com/apple-oss-distributions/hfs.git", "124b970fd5390f1c2cd6f985478616a04f6eeb1f"),
    "bearssl": ("https://www.bearssl.org/git/BearSSL", "7bea48e5e850ab4cafbe68d3765cdaba13a86d6f"),
    "availability": ("https://github.com/apple-oss-distributions/AvailabilityVersions.git", "149b1777f3e8c2133042d8e188f72e3adf6a7110"),
    "dispatch": ("https://github.com/apple-oss-distributions/libdispatch.git", "701f4d1a24ae9c6863901bbbb22624b7d1b87321"),
}
RUNTIME_SHA256 = "d26a96657e0f0ce3630e24c1f1a26d4194f85a84b90dc33b96f503a6eafb4c26"


class ProbeError(Exception):
    """Fixed public code, never a command, local path or raw diagnostic."""


def diagnostics(raw):
    text = raw.decode("utf-8", errors="replace")
    headers = set()
    for name in re.findall(r"fatal error: '([^'\r\n]{1,128})' file not found", text):
        if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_./+-]*\.h", name) and ".." not in name.split("/"):
            headers.add(name)
    patterns = {
        "undeclared_identifier": "use of undeclared identifier",
        "undefined_symbols": "Undefined symbols for architecture",
        "missing_file": "No such file or directory",
        "missing_tool": "unable to find utility",
        "unknown_argument": "unknown argument:",
        "unsupported_option": "unsupported option",
        "incompatible_type": "incompatible",
        "missing_make_target": "No rule to make target",
        "licence_requested": "license agreements",
        "sanitizer_error": "runtime error:",
        "address_sanitizer": "ERROR: AddressSanitizer:",
        "leak_detection_unsupported": "detect_leaks is not supported on this platform",
        "git_transport": "RPC failed",
        "git_shallow_unsupported": "does not support shallow capabilities",
        "git_revision_unavailable": "not our ref",
    }
    result = {
        "missing_headers": sorted(headers)[:16],
        "categories": sorted(name for name, pattern in patterns.items() if pattern in text),
    }
    codes = re.findall(r"^Rejected kernel: parser result (-[0-9]{1,2})$", text, re.MULTILINE)
    if len(codes) == 1 and -14 <= int(codes[0]) <= -1:
        result["loader_parser_result"] = int(codes[0])
    return result


def make_command(work, deps, merged, memory, target):
    if target not in ("installhdrs", "build") or type(memory) is not int or memory <= 0:
        raise ProbeError("invalid_make_target")
    return [
        "/usr/bin/make", "-j1", "SDKROOT=macosx", "KDKROOT=" + str(merged),
        "B2L_DEPSROOT=" + str(deps), "TARGET_CONFIGS=DEVELOPMENT ARM64 B2L",
        "PLATFORM=iPhoneOS", "PLATFORM_FOR_CONFIG=iPhoneOS", "SDKVERSION=26.5",
        "BTI_BUILD=0", "RC_DARWIN_KERNEL_VERSION=25.5.0", "BUILD_LTO=0",
        "BUILD_WERROR=0", "MEMORY_SIZE=" + str(memory), "SYSCTL_HW_PHYSICALCPU=1",
        "SYSCTL_HW_LOGICALCPU=1", "KERNEL_BUILDS_IN_PARALLEL=1", "MAKEJOBS=-j1",
        "OBJROOT=" + str(work / "build/obj"), "SYMROOT=" + str(work / "build/sym"),
        "DSTROOT=" + str(deps), target,
    ]


def stage_target_conditionals(sdk, deps):
    source = sdk / "usr/include/TargetConditionals.h"
    if not source.is_file():
        raise ProbeError("target_conditionals_missing")
    if not source.resolve().is_relative_to(sdk.resolve()) or not 1 <= source.stat().st_size <= 1048576:
        raise ProbeError("target_conditionals_invalid_source")
    target = deps / "usr/local/include/kernel/TargetConditionals.h"
    if target.is_symlink() or not target.parent.resolve().is_relative_to(deps.resolve()):
        raise ProbeError("target_conditionals_escaped_output")
    if target.exists() and (not target.is_file() or kdk.file_digest(target) != kdk.file_digest(source)):
        raise ProbeError("target_conditionals_conflict")
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        shutil.copyfile(source, target)
    digest = kdk.file_digest(source)
    if kdk.file_digest(target) != digest:
        raise ProbeError("target_conditionals_copy_mismatch")
    return {"bytes": target.stat().st_size, "sha256": digest,
            "source": "selected-macos-sdk", "destination": "usr/local/include/kernel/TargetConditionals.h"}


def kernel_output(work):
    # Pinned MakeInc.def uses "mach" for iPhoneOS; build outputs live in TARGET,
    # not the separately installed SYMROOT. Do not select an arbitrary glob match.
    kernel = work / "build/obj/DEVELOPMENT_ARM64_B2L/mach.development.b2l"
    if not kernel.is_file():
        raise ProbeError("kernel_build_output_missing")
    if kernel.is_symlink() or not kernel.resolve().is_relative_to(work.resolve()):
        raise ProbeError("kernel_build_output_escaped")
    if not 32 <= kernel.stat().st_size <= 268435456:
        raise ProbeError("kernel_build_output_invalid_size")
    with kernel.open("rb") as stream:
        header = stream.read(32)
    if len(header) != 32 or struct.unpack("<4I", header[:16]) != (0xFEEDFACF, 0x100000C, 0, 2):
        raise ProbeError("kernel_header_not_generic_arm64_execute")
    return kernel, {
        "path": kernel.relative_to(work).as_posix(), "bytes": kernel.stat().st_size,
        "sha256": kdk.file_digest(kernel),
    }


def loader_inspection(raw):
    match = re.fullmatch(
        rb"ARM64 XNU: ([0-9]{1,2}) segments, VA 0x([0-9a-f]{1,16})\.\."
        rb"0x([0-9a-f]{1,16}), entry 0x([0-9a-f]{1,16})\n?", raw,
    )
    if not match:
        raise ProbeError("loader_inspection_output_invalid")
    segments, base, end, entry = int(match[1]), int(match[2], 16), int(match[3], 16), int(match[4], 16)
    if not (1 <= segments <= 32 and 0xFFFF000000000000 <= base <= entry < end < 1 << 64):
        raise ProbeError("loader_inspection_output_invalid")
    return {"segments": segments, "virtual_base": base, "virtual_end": end, "entry": entry}


def loader_inspector_command(port, inspector):
    return [
        "/usr/bin/xcrun", "clang", "-arch", "arm64", "-std=c11",
        "-Wall", "-Wextra", "-Werror", "-fsanitize=address,undefined",
        "-fno-sanitize-recover=all", "-fno-omit-frame-pointer",
        str(port / "tests/inspect_kernel.c"), str(port / "uefi/XnuLoader/MachO.c"),
        "-o", str(inspector),
    ]


def loader_sanitizer_environment():
    # Native run 46872237386: Apple's leak option aborts even the clean control.
    # ASan and UBSan remain enabled/fatal; this is not a leak-check PASS.
    return {"ASAN_OPTIONS": "halt_on_error=1",
            "UBSAN_OPTIONS": "halt_on_error=1:print_stacktrace=1"}


def merge_payloads(roots, destination):
    if destination.exists() or destination.is_symlink():
        raise ProbeError("kdk_merge_output_exists")
    if len(roots) != 2 or any(not root.is_dir() or root.is_symlink() for root in roots):
        raise ProbeError("kdk_merge_roots_missing")
    destination.mkdir()
    count = 0
    for root in roots:
        for source in sorted(root.rglob("*")):
            count += 1
            if count > 250000:
                raise ProbeError("kdk_merge_too_large")
            target = destination / source.relative_to(root)
            if not target.parent.resolve().is_relative_to(destination.resolve()):
                raise ProbeError("kdk_merge_escaped_path")
            if source.is_symlink():
                link = os.readlink(source)
                if Path(link).is_absolute() or not (target.parent / link).resolve().is_relative_to(destination.resolve()):
                    raise ProbeError("kdk_merge_escaped_link")
                if target.is_symlink() and os.readlink(target) == link:
                    continue
                if target.exists() or target.is_symlink():
                    raise ProbeError("kdk_merge_conflict")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.symlink_to(link)
            elif source.is_dir():
                if target.exists() and not target.is_dir():
                    raise ProbeError("kdk_merge_conflict")
                target.mkdir(parents=True, exist_ok=True)
            elif source.is_file():
                if target.exists():
                    if not target.is_file() or kdk.file_digest(source) != kdk.file_digest(target):
                        raise ProbeError("kdk_merge_conflict")
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(source, target)
            else:
                raise ProbeError("kdk_merge_unsupported_entry")
    return count


class Experiment:
    def __init__(self, output):
        self.output = output
        self.report = {
            "status": "RUNNING", "profile": "kernel-only", "phases": [],
            "kernel_build": "NOT_RUN", "ios_runtime": "NOT_RUN",
            "phone_access": False, "artifact_exported": False, "licence_clearance": False,
            "flash_clearance": "BLOCKED",
        }
        self.env = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
        self.env.update(PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                        LC_ALL="C", GIT_TERMINAL_PROMPT="0", BASH_ENV=os.devnull, ENV=os.devnull)

    def save(self):
        (self.output / "experiment.json").write_text(json.dumps(self.report, indent=2, sort_keys=True) + "\n")

    def run(self, args, phase, cwd=None, timeout=300):
        self.report["phase"] = phase
        self.save()
        try:
            with (self.output / (phase + ".log")).open("wb") as log:
                result = subprocess.run(args, cwd=cwd, env=self.env, stdin=subprocess.DEVNULL,
                                        stdout=log, stderr=subprocess.STDOUT, timeout=timeout, shell=False)
            entry = {"phase": phase, "exit_status": result.returncode}
            self.report["phases"].append(entry)
            if result.returncode:
                with (self.output / (phase + ".log")).open("rb") as log:
                    log.seek(max(0, log.seek(0, 2) - 65536))
                    entry["diagnostics"] = diagnostics(log.read(65536))
                raise ProbeError(phase + "_failed")
        except (OSError, subprocess.TimeoutExpired):
            raise ProbeError(phase + "_unavailable") from None

    def checkout(self, name, *, source_url=None):
        url, revision = SOURCES[name]
        if source_url is not None:
            url = source_url
        source = self.output / "sources" / name
        source.mkdir(parents=True)
        git = ["/usr/bin/git", "-c", "core.autocrlf=false", "-c", "core.hooksPath=" + os.devnull]
        self.run(git + ["init", "-q", str(source)], name + "_init")
        depth = [] if name == "bearssl" else ["--depth", "1"]
        self.run(git + ["-C", str(source), "fetch", "-q", *depth, url, revision], name + "_fetch", timeout=600)
        self.run(git + ["-C", str(source), "checkout", "-q", "--detach", revision], name + "_checkout")
        prep.validate_repo(source.resolve(), revision)
        return source

    def prepare_sources(self, sources):
        return prep.prepare(sources["port"], sources["xnu"], self.output / "prepared", "kernel-only")

    def compile(self, preflight):
        self.report["source_revisions"] = {name: revision for name, (url, revision) in SOURCES.items()}
        sources = {name: self.checkout(name) for name in SOURCES}
        self.report["phase"] = "prepare_kernel"
        self.save()
        receipt = self.prepare_sources(sources)
        self.report["patch_count"] = receipt["patch_count"]
        xnu = self.output / "prepared/xnu"
        sdk_raw = kdk.run(["/usr/bin/xcrun", "--sdk", "macosx", "--show-sdk-path"], "sdk_path")
        sdk = Path(sdk_raw.decode().strip())
        if not sdk.is_dir() or not sdk.resolve().is_relative_to(Path(host.DEVELOPER_DIR).resolve()):
            raise ProbeError("invalid_sdk_root")
        self.report["provider_manifests"] = {}
        destinations = {
            "pthread": "bsd/pthread/b2l_libpthread", "hfs": "bsd/b2l_hfs/upstream",
            "bearssl": "libkern/crypto/b2l_bearssl",
        }
        for name, script in (("pthread", "stage-libpthread.py"), ("hfs", "stage-hfs.py"), ("bearssl", "stage-bearssl.py")):
            args = [sys.executable, str(sources["port"] / "scripts" / script), str(xnu), "--source", str(sources[name])]
            if name != "bearssl":
                args += ["--sdk", str(sdk)]
            self.run(args, name + "_stage")
            manifest = xnu / destinations[name] / "b2l-provider.json"
            self.report["provider_manifests"][name] = kdk.file_digest(manifest)
            self.run(args, name + "_idempotence")

        deps = self.output / "deps"
        deps.mkdir()
        availability = sources["availability"]
        obj = self.output / "availability-obj"
        self.env["RC_DARWIN_KERNEL_VERSION"] = "25.5.0"
        self.run([
            "cmake", "-S", str(availability), "-B", str(obj), "-G", "Ninja",
            "-DSRCROOT=" + str(availability), "-DOBJROOT=" + str(obj),
            "-DSYMROOT=" + str(self.output / "availability-sym"), "-DDSTROOT=" + str(deps),
            "-DSYSTEM_PREFIX=", "-DDRIVERKIT=0", "-DCONFIG_EXCLAVEKIT=0",
            "-DCONFIG_EXCLAVECORE=0", "-DCONFIG_KERNELKIT=0", "-DINSTALL_KERNEL_HEADERS=1",
            "-DAV_VERSION=Local",
        ], "availability_configure")
        self.run(["cmake", "--build", str(obj), "--target", "install"], "availability_generate")
        generated = deps / "usr/local/libexec/availability.pl"
        if 'dslContent = """' not in generated.read_text():
            raise ProbeError("availability_dsl_not_embedded")
        self.report["availability_sha256"] = kdk.file_digest(generated)
        self.env["B2L_DEPSROOT"] = str(deps)

        self.report["phase"] = "runtime_stage"
        self.save()
        resource = runtime.resource_root(
            kdk.run(["/usr/bin/xcrun", "clang", "--print-resource-dir"], "resource_dir"),
            Path(host.DEVELOPER_DIR),
        )
        inventory = runtime.inventory(resource)
        candidate = next((item for item in inventory["libraries"]
                          if item["path"] == "lib/darwin/libclang_rt.cc_kext_ios.a"), None)
        if (not candidate or candidate["sha256"] != RUNTIME_SHA256 or "arm64" not in candidate["architectures"]
                or not all(candidate["required_symbols"].values())):
            raise ProbeError("runtime_candidate_changed")
        library = deps / "usr/local/lib/kernel/libcc_kext.a"
        library.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(resource / candidate["path"], library)
        if kdk.file_digest(library) != RUNTIME_SHA256:
            raise ProbeError("runtime_copy_mismatch")
        self.report["runtime_staged"] = candidate

        self.report["phase"] = "kdk_authenticate_expand"
        self.save()
        inspected = kdk.inspect(self.output / "kdk-inspection")
        self.report["kdk_authenticated"] = inspected["apple_installer_signature_verified"]
        expanded = self.output / "kdk-inspection/expanded"
        roots = [kdk.payload_root(expanded / name, name)[0] for name in ("KDK.pkg", "KDK_SDK.pkg")]
        merged = self.output / "merged-kdk"
        self.report["phase"] = "kdk_merge"
        self.save()
        self.report["kdk_merge_entries"] = merge_payloads(roots, merged)
        self.env["KDKROOT"] = str(merged)
        memory = preflight["resources"]["memory_bytes"]
        self.run(make_command(self.output, deps, merged, memory, "installhdrs"),
                 "xnu_installhdrs", cwd=xnu, timeout=600)
        self.report["phase"] = "firehose_sdk_header"
        self.save()
        self.report["target_conditionals"] = stage_target_conditionals(sdk, deps)
        for name in ("pthread", "hfs"):
            manifest = json.loads((xnu / destinations[name] / "b2l-provider.json").read_text())
            if manifest.get("files", {}).get("TargetConditionals.h") != self.report["target_conditionals"]["sha256"]:
                raise ProbeError("sdk_header_provider_mismatch")
        headers = [
            deps / "usr/local/include/kernel",
            deps / "System/Library/Frameworks/Kernel.framework/PrivateHeaders",
            deps / "System/Library/Frameworks/Kernel.framework/Headers",
            sources["dispatch"], deps / "usr/local/include/os", deps / "usr/local/include/firehose",
            merged / "System/Library/Frameworks/Kernel.framework/Versions/A/PrivateHeaders",
        ]
        self.run([
            "/usr/bin/xcodebuild", "-project", str(sources["dispatch"] / "libdispatch.xcodeproj"),
            "-target", "libfirehose_kernel", "-configuration", "Release", "-sdk", "iphoneos",
            "-arch", "arm64", "OBJROOT=" + str(self.output / "firehose-obj"),
            "SYMROOT=" + str(self.output / "firehose-sym"), "DSTROOT=" + str(deps),
            "CODE_SIGNING_ALLOWED=NO",
            "OTHER_CFLAGS=$(inherited) -mcpu=generic -march=armv8-a+crypto",
            "HEADER_SEARCH_PATHS=" + " ".join(map(str, headers)), "install",
        ], "firehose_build", timeout=600)
        self.report["phase"] = "firehose_inspect"
        self.save()
        firehose = library.with_name("liblibfirehose_kernel.a")
        if not firehose.is_file() or firehose.is_symlink() or not firehose.resolve().is_relative_to(deps):
            raise ProbeError("firehose_install_missing_or_escaped")
        with firehose.open("rb") as stream:
            self.report["firehose_members"] = runtime.archive.inspect(stream.read(67108865))
        shutil.copyfile(firehose, library.with_name("libfirehose_kernel.a"))
        self.report["firehose_sha256"] = kdk.file_digest(firehose)

        self.report["kernel_build"] = "ATTEMPTING"
        self.run(make_command(self.output, deps, merged, memory, "build"), "xnu_build", cwd=xnu, timeout=1800)
        self.report.update(kernel_make_exit_status=0, kernel_build="MAKE_SUCCEEDED_INSPECTION_PENDING",
                           phase="kernel_inspect")
        self.save()
        kernel, self.report["kernel_candidate"] = kernel_output(self.output)
        inspector = self.output / "inspect-kernel"
        self.report["sanitizer_profile"] = {
            "address": "ENABLED_FATAL", "undefined": "ENABLED_FATAL",
            "leak_detection": "NOT_RUN_UNSUPPORTED_TOOLCHAIN",
        }
        self.run(loader_inspector_command(sources["port"], inspector), "loader_inspector_build")
        self.env.update(loader_sanitizer_environment())
        self.run([str(inspector), str(kernel)], "loader_inspect_kernel", timeout=60)
        raw = (self.output / "loader_inspect_kernel.log").read_bytes()
        if len(raw) > 4096:
            raise ProbeError("loader_inspection_output_invalid")
        self.report["loader_inspection"] = loader_inspection(raw)
        self.report["loader_parser_sha256"] = kdk.file_digest(sources["port"] / "uefi/XnuLoader/MachO.c")
        prep.validate_repo(sources["port"].resolve(), prep.PORT_REVISION)
        prep.validate_repo(sources["xnu"].resolve(), prep.XNU_REVISION)
        self.report["baseline_inputs_unchanged"] = True
        self.report["kernel_build"] = "BUILT_LOADER_PARSE_CHECKED"
        self.report["status"] = "COMPLETED"


def collect(output, experiment_type=None):
    preflight = host.collect()
    if not preflight["metadata_checks_passed"]:
        return {"status": "FAILED", "error": "host_preflight_failed", "kernel_build": "NOT_RUN"}
    if Path(output).is_symlink():
        raise ProbeError("invalid_or_existing_output")
    output = Path(output).resolve()
    if not output.is_relative_to(ROOT / "out") or output == ROOT / "out" or output.exists():
        raise ProbeError("invalid_or_existing_output")
    output.mkdir(parents=True)
    if experiment_type is None:
        experiment_type = Experiment
    experiment = experiment_type(output)
    experiment.report["xcode"] = preflight["xcode"]
    try:
        experiment.compile(preflight)
    except (ProbeError, prep.PreparationError, kdk.InspectionError, runtime.archive.ArchiveError) as error:
        experiment.report.update(status="FAILED", error=str(error))
    except (OSError, ValueError):
        experiment.report.update(status="FAILED", error="experiment_io_error")
    if experiment.report["status"] == "FAILED" and experiment.report["kernel_build"] == "ATTEMPTING":
        experiment.report["kernel_build"] = "FAILED"
    if experiment.report["status"] == "FAILED" and experiment.report["kernel_build"] == "MAKE_SUCCEEDED_INSPECTION_PENDING":
        experiment.report["kernel_build"] = "ARTIFACT_INSPECTION_FAILED"
    experiment.save()
    return experiment.report


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ProbeError("invalid_arguments")


def main(argv=None):
    parser = Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = collect(parser.parse_args(argv).output)
    except ProbeError as error:
        report = {"status": "FAILED", "error": str(error), "kernel_build": "NOT_RUN"}
    except (OSError, ValueError):
        report = {"status": "FAILED", "error": "experiment_io_error", "kernel_build": "NOT_RUN"}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
