#!/usr/bin/env python3
"""Stage pinned EFI sources with kernel-only boot arguments; do not build/flash."""

import hashlib
import importlib.util
import json
from pathlib import Path


# Share the pin, Git/blob checks and generated profile with kernel preparation.
SPEC = importlib.util.spec_from_file_location(
    "kernel_preparation", Path(__file__).with_name("prepare-kernel.py")
)
kernel = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(kernel)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def transform_loader(source):
    if kernel.PROFILE_HEADER_NAME in source:
        raise kernel.PreparationError("source_already_profiled")
    source = kernel.replace_once(
        source, "#include <Uefi.h>",
        f'#include "{kernel.PROFILE_HEADER_NAME}"\n'
        "#if B2L_WITH_USERSPACE_BOOTSTRAP\n"
        '#error "This loader requires the kernel-only profile"\n'
        "#endif\n#include <Uefi.h>",
    )
    return kernel.replace_once(
        source, "b2l_userspace_bootstrap=1", "b2l_userspace_bootstrap=0"
    )


def prepare(port_source, output, profile):
    if profile != kernel.SUPPORTED_PROFILE:
        raise kernel.PreparationError("unsupported_profile")
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise kernel.PreparationError("output_exists")
    source, output = Path(port_source).resolve(), output.resolve()
    if output.is_relative_to(source):
        raise kernel.PreparationError("output_overlaps_input")
    kernel.validate_repo(source, kernel.PORT_REVISION)
    entries = kernel.tracked_entries(source, kernel.PORT_REVISION)
    files = {}
    for name in sorted(entries):
        if name.startswith("uefi/"):
            target = name.removeprefix("uefi/")
        elif any(name.startswith(f"common/{part}/") for part in ("cache", "smp", "memory")):
            target = "XnuLoader/" + name.split("/", 2)[2]
        else:
            continue
        if target in files or Path(target).name == kernel.PROFILE_HEADER_NAME:
            raise kernel.PreparationError("efi_destination_conflict")
        files[target] = kernel.read_tracked(source, entries, name)
    loader = "XnuLoader/XnuLoader.c"
    if loader not in files or "B2LXnuPkg.dsc" not in files:
        raise kernel.PreparationError("efi_source_missing")
    files[loader] = transform_loader(files[loader].decode("utf-8")).encode("utf-8")
    files["XnuLoader/" + kernel.PROFILE_HEADER_NAME] = kernel.PROFILE_HEADER.encode("utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.mkdir()
    receipt = {
        "schema_version": 1, "component": "efi-loader", "profile": profile,
        "status": "PREPARING", "port_revision": kernel.PORT_REVISION,
        "preparer_sha256": digest(Path(__file__).read_bytes()),
        "kernel_preparer_sha256": digest(Path(kernel.__file__).read_bytes()),
        "build": "NOT_RUN", "phone_access": False, "flash_clearance": "BLOCKED",
        "profile_header_sha256": digest(kernel.PROFILE_HEADER.encode("utf-8")),
    }
    kernel.write_receipt(output, receipt)
    try:
        for name, data in files.items():
            path = output / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        kernel.validate_repo(source, kernel.PORT_REVISION)
        receipt["files"] = {name: digest(data) for name, data in files.items()}
        receipt["status"] = "PREPARED"
    except (OSError, UnicodeError, kernel.PreparationError) as error:
        code = str(error) if isinstance(error, kernel.PreparationError) else "preparation_io_error"
        receipt.update(status="FAILED", error=code)
        kernel.write_receipt(output, receipt)
        raise kernel.PreparationError(code) from None
    kernel.write_receipt(output, receipt)
    return receipt


def main(argv=None):
    parser = kernel.Parser(description=__doc__)
    for name in ("profile", "port-source", "output"):
        parser.add_argument("--" + name, required=True)
    try:
        args = parser.parse_args(argv)
        receipt = prepare(args.port_source, args.output, args.profile)
    except (OSError, UnicodeError, kernel.PreparationError) as error:
        code = str(error) if isinstance(error, kernel.PreparationError) else "preparation_io_error"
        print(json.dumps({"status": "FAILED", "error": code, "flash_clearance": "BLOCKED"}))
        return 1
    print(json.dumps({key: receipt[key] for key in (
        "status", "component", "profile", "port_revision", "build", "flash_clearance"
    )}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
