#!/usr/bin/env python3
"""Prepare a kernel-only source profile; never build, package or access a phone."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile


SUPPORTED_PROFILE = "kernel-only"
PORT_REVISION = "9c6bae4dab4345ff537b1fc2c9de90ae01362c4b"
XNU_REVISION = "ac9718fb1af618d5ce8678d0dc6e8a58f252216f"
PATCH_COUNT = 59
PROFILE_HEADER_NAME = "b2l_kernel_build_profile.h"
PROFILE_HEADER = """/* Generated kernel-only preparation profile; not a payload. */
#ifndef B2L_KERNEL_BUILD_PROFILE_H
#define B2L_KERNEL_BUILD_PROFILE_H
#ifdef B2L_WITH_USERSPACE_BOOTSTRAP
#error "The preparation profile must not be overridden"
#endif
#define B2L_WITH_USERSPACE_BOOTSTRAP 0
#endif
"""


class PreparationError(Exception):
    """A fixed error code, not raw subprocess output or a private path."""


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise PreparationError("source_anchor_mismatch")
    return source.replace(old, new, 1)


def transform_persona(source):
    if PROFILE_HEADER_NAME in source:
        raise PreparationError("source_already_profiled")
    source = replace_once(
        source, "#ifndef B2L_PERSONA_HOST_TEST\n#include <sys/param.h>",
        f'#include "{PROFILE_HEADER_NAME}"\n'
        "#ifndef B2L_PERSONA_HOST_TEST\n#include <sys/param.h>",
    )
    for body in ('#include "b2l_userspace_seed.h"', "    b2l_userspace_before_init();"):
        source = replace_once(
            source, f"#ifndef B2L_PERSONA_HOST_TEST\n{body}\n#endif",
            "#if !defined(B2L_PERSONA_HOST_TEST) && B2L_WITH_USERSPACE_BOOTSTRAP\n"
            f"{body}\n#endif",
        )
    return source


def transform_exec(source):
    if PROFILE_HEADER_NAME in source:
        raise PreparationError("source_already_profiled")
    source = replace_once(
        source, '#include "b2l_exec_bootstrap_cache.h"',
        f'#include "{PROFILE_HEADER_NAME}"\n'
        '#if B2L_WITH_USERSPACE_BOOTSTRAP\n#include "b2l_exec_bootstrap_cache.h"\n#endif',
    )
    body = (
        "\terror = b2l_exec_bootstrap_cache(imgp, new_ptr_size);\n"
        "\tif (error) goto bad;"
    )
    return replace_once(
        source, f"#if defined(ARM64_BOARD_CONFIG_B2L)\n{body}\n#endif",
        "#if defined(ARM64_BOARD_CONFIG_B2L)\n"
        f"#if B2L_WITH_USERSPACE_BOOTSTRAP\n{body}\n#endif\n#endif",
    )


def run_command(args, phase):
    """Local Git only; discard diagnostics and bound time/accepted output."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0")
    try:
        with tempfile.TemporaryFile() as output:
            result = subprocess.run(
                args, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.DEVNULL,
                timeout=120, shell=False, env=env,
            )
            if result.returncode:
                raise PreparationError(phase + "_failed")
            output.seek(0)
            data = output.read(8 * 1024 * 1024 + 1)
            if len(data) > 8 * 1024 * 1024:
                raise PreparationError(phase + "_output_too_large")
            return data
    except (OSError, subprocess.TimeoutExpired):
        raise PreparationError(phase + "_unavailable") from None


def git(root, *args, phase="git"):
    return run_command([
        "git", "-c", "core.autocrlf=false", "-c", "core.longpaths=true",
        "-c", "core.hooksPath=" + os.devnull, "-c", "protocol.allow=never",
        "-c", "protocol.file.allow=always", "-C", str(root), *args,
    ], phase)


def validate_repo(root, revision):
    if not root.is_dir():
        raise PreparationError("input_directory_missing")
    top = Path(git(root, "rev-parse", "--show-toplevel").decode().strip()).resolve()
    if top != root:
        raise PreparationError("input_not_repository_root")
    if git(root, "rev-parse", "HEAD").decode().strip() != revision:
        raise PreparationError("revision_mismatch")
    if git(root, "status", "--porcelain", "--untracked-files=normal"):
        raise PreparationError("input_not_clean")


def tracked_entries(root, revision):
    entries = {}
    for record in git(root, "ls-tree", "-r", "-z", revision).split(b"\0"):
        if record:
            metadata, name = record.split(b"\t", 1)
            mode, kind, oid = metadata.decode().split()
            if kind == "blob":
                entries[name.decode("utf-8")] = (mode, oid)
    return entries


def read_tracked(root, entries, name):
    if name not in entries:
        raise PreparationError("tracked_input_missing")
    mode, oid = entries[name]
    if mode not in ("100644", "100755"):
        raise PreparationError("unsupported_source_entry")
    path = root / name
    if path.is_symlink() or path.resolve() != path or not path.is_file():
        raise PreparationError("unsafe_source_entry")
    data = path.read_bytes()
    actual = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
    if actual != oid:
        raise PreparationError("tracked_content_mismatch")
    return data


def collect_port_inputs(root):
    entries = tracked_entries(root, PORT_REVISION)
    script = read_tracked(root, entries, "scripts/prepare-xnu.sh").decode("utf-8")
    names = re.findall(r'"\$repo_root/(patches/[^"\n]+)"', script)
    if len(names) != PATCH_COUNT or len(set(names)) != PATCH_COUNT:
        raise PreparationError("patch_sequence_mismatch")
    patches = []
    for number, name in enumerate(names, 1):
        if not re.fullmatch(rf"patches/{number:04d}-[a-z0-9-]+\.patch", name):
            raise PreparationError("patch_sequence_mismatch")
        patches.append((name, read_tracked(root, entries, name)))
    transfers = {}
    for name in sorted(entries):
        if name.startswith("xnu-overlay/"):
            target = name.removeprefix("xnu-overlay/")
        elif name.startswith("common/cache/"):
            target = "bsd/kern/" + name.removeprefix("common/cache/")
        elif name.startswith("common/smp/"):
            target = "iokit/Kernel/arm/" + name.removeprefix("common/smp/")
        else:
            continue
        if Path(target).name in (PROFILE_HEADER_NAME, "b2l_userspace_payload.h"):
            raise PreparationError("reserved_profile_input")
        data = read_tracked(root, entries, name)
        if target in transfers and transfers[target][0] != data:
            raise PreparationError("overlay_destination_conflict")
        transfers[target] = (data, int(entries[name][0], 8) & 0o777)
    # Refuse unknown seeder source before creating any output.
    transform_persona(transfers.get("bsd/kern/b2l_persona_seed.c", (b"", 0))[0].decode("utf-8"))
    return patches, transfers


def write_receipt(output, report):
    (output / "preparation.json").write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )


def prepare(port_source, xnu_source, output, selected_profile):
    if selected_profile != SUPPORTED_PROFILE:
        raise PreparationError("unsupported_profile")
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise PreparationError("output_exists")
    port, xnu, output = Path(port_source).resolve(), Path(xnu_source).resolve(), output.resolve()
    if output.is_relative_to(port) or output.is_relative_to(xnu):
        raise PreparationError("output_overlaps_input")
    validate_repo(port, PORT_REVISION)
    validate_repo(xnu, XNU_REVISION)
    patches, transfers = collect_port_inputs(port)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive ownership: never delete, reuse or overwrite an existing tree.
    output.mkdir()
    report = {
        "schema_version": 1, "profile": selected_profile, "status": "PREPARING",
        "source_revisions": {"port": PORT_REVISION, "xnu": XNU_REVISION},
        "patch_count": len(patches), "generator_invoked": False,
        "ios_image_access": False, "kernel_build": "NOT_RUN",
        "firmware_build": "NOT_RUN", "ios_runtime": "NOT_RUN",
        "phone_access": False, "build_clearance": "BLOCKED",
        "packaging_clearance": "BLOCKED",
        "preparer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    write_receipt(output, report)
    prepared = output / "xnu"
    try:
        git(output, "clone", "--local", "--no-hardlinks", "--no-checkout",
            "--config", "core.autocrlf=false", "--config", "core.longpaths=true",
            "--", str(xnu), str(prepared), phase="local_clone")
        git(prepared, "checkout", "--detach", XNU_REVISION, phase="source_checkout")
        report["patches"] = []
        for number, (name, data) in enumerate(patches, 1):
            # Use verified, immutable bytes rather than re-reading mutable input paths.
            patch_path = output / f"board-{number:04d}.patch"
            patch_path.write_bytes(data)
            git(prepared, "apply", "--check", str(patch_path), phase=f"patch_{number:04d}_check")
            git(prepared, "apply", str(patch_path), phase=f"patch_{number:04d}_apply")
            report["patches"].append({"path": name, "sha256": hashlib.sha256(data).hexdigest()})
        report["copied_files"] = {}
        for name, (data, mode) in transfers.items():
            path = prepared / name
            if path.resolve() != path or path.is_symlink():
                raise PreparationError("unsafe_output_entry")
            if path.exists() and (not path.is_file() or path.read_bytes() != data):
                raise PreparationError("overlay_conflict")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            path.chmod(mode)
            report["copied_files"][name] = hashlib.sha256(data).hexdigest()
        persona = prepared / "bsd/kern/b2l_persona_seed.c"
        execute = prepared / "bsd/kern/kern_exec.c"
        changes = {
            persona: transform_persona(persona.read_text(encoding="utf-8")),
            execute: transform_exec(execute.read_text(encoding="utf-8")),
            persona.parent / PROFILE_HEADER_NAME: PROFILE_HEADER,
        }
        report["profile_files"] = {}
        for path, text in changes.items():
            path.write_text(text, encoding="utf-8", newline="\n")
            name = path.relative_to(prepared).as_posix()
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            report["profile_files"][name] = digest
            if name in report["copied_files"]:
                report["copied_files"][name] = digest
        validate_repo(port, PORT_REVISION)
        validate_repo(xnu, XNU_REVISION)
        report["status"] = "PREPARED"
    except (PreparationError, OSError, UnicodeError) as error:
        code = str(error) if isinstance(error, PreparationError) else "preparation_io_error"
        report.update(status="FAILED", error=code)
        write_receipt(output, report)
        raise PreparationError(code) from None
    write_receipt(output, report)
    return report


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise PreparationError("invalid_arguments")


def main(argv=None):
    parser = Parser(description=__doc__)
    for name in ("profile", "port-source", "xnu-source", "output"):
        parser.add_argument("--" + name, required=True)
    try:
        args = parser.parse_args(argv)
        report = prepare(args.port_source, args.xnu_source, args.output, args.profile)
    except (PreparationError, OSError, UnicodeError) as error:
        code = str(error) if isinstance(error, PreparationError) else "preparation_io_error"
        print(json.dumps({"status": "FAILED", "error": code, "build_clearance": "BLOCKED"}))
        return 1
    print(json.dumps({key: report[key] for key in (
        "status", "profile", "source_revisions", "patch_count", "generator_invoked",
        "ios_image_access", "kernel_build", "phone_access", "build_clearance",
        "packaging_clearance",
    )}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
