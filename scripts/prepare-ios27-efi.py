#!/usr/bin/env python3
"""Prepare only the separate matched N104 diagnostic-root EFI source profile."""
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


base = load("matched_efi_base", "prepare-efi.py")
n104 = load("matched_efi_n104", "ios27-n104-integration.py")
kernel = load("matched_efi_kernel_profile", "prepare-ios27-root.py")
PROFILE = kernel.PROFILE
LOADER_SHA256 = "9fbb7d58c94373e9b3a64f96832db94ed346033c1975175f0844ddc0be6a58ba"


class RootEfiError(ValueError):
    pass


def transform_loader(data, *, ui_inject=False):
    if type(data) is not bytes or hashlib.sha256(data).hexdigest() != LOADER_SHA256:
        raise RootEfiError("kernel_only_loader_identity_refused")
    # Fase 0a spike only: add b2l_inject=1 so the kernel's b2l_exec_inject hook
    # inserts libb2l-inject.dylib into backboardd. Off by default, so every other
    # diagnostic-root flash keeps a byte-identical loader.
    bootstrap = b"b2l_userspace_bootstrap=1 b2l_ios27_diagnostics=1"
    if ui_inject:
        bootstrap += b" b2l_inject=1"
    changes = (
        (b'#if B2L_WITH_USERSPACE_BOOTSTRAP\n#error "This loader requires the kernel-only profile"',
         b'#if !B2L_WITH_USERSPACE_BOOTSTRAP\n#error "This loader requires the explicit diagnostic-root profile"'),
        (b"b2l_userspace_bootstrap=0", bootstrap),
    )
    for before, after in changes:
        if data.count(before) != 1:
            raise RootEfiError("kernel_only_loader_anchor_refused")
        data = data.replace(before, after, 1)
    return data


def prepare(port, output, *, product_tree=None, ui_inject=False):
    output = Path(output)
    if output.exists() or output.is_symlink():
        raise RootEfiError("output_exists")
    product_id = None
    if product_tree is not None:
        try:
            product_id = n104.read_product_id(Path(product_tree))
        except (n104.ProfileError, OSError) as error:
            raise RootEfiError("n104_product_tree_refused") from error
    parent = base.prepare(port, output, base.kernel.SUPPORTED_PROFILE)
    receipt = output / "matched-efi.json"
    report = {"status": "ADAPTING_MATCHED_EFI", "profile": PROFILE,
              "port_revision": parent["port_revision"], "build": "NOT_RUN",
              "bootstrap_enabled": True, "diagnostic_optin": True,
              "baseline_receipt_sha256": hashlib.sha256((output / "preparation.json").read_bytes()).hexdigest(),
              "phone_access": False, "flash_clearance": "BLOCKED"}
    if product_id is not None:
        report["n104_product_id"] = True
    receipt.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8", newline="\n")
    try:
        if parent["status"] != "PREPARED" or parent["profile"] != "kernel-only":
            raise RootEfiError("fresh_parent_profile_required")
        for name, digest in parent["files"].items():
            path = output / name
            if not path.is_file() or path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                raise RootEfiError("fresh_parent_file_changed")
        folder = output / "XnuLoader"
        loader = folder / "XnuLoader.c"
        loader.write_bytes(transform_loader(loader.read_bytes(), ui_inject=ui_inject))
        dt = folder / "DeviceTree.c"
        dt.write_bytes(n104.transform_device_tree(dt.read_text(encoding="utf-8"), product_id=product_id).encode())
        (folder / base.kernel.PROFILE_HEADER_NAME).write_bytes(kernel.profile_header().encode())
        with (folder / "b2l-ios27-profile.h").open("xb") as target:
            target.write(n104.profile_header().encode())
        names = set(parent["files"]) | {"XnuLoader/b2l-ios27-profile.h"}
        report["files"] = {name: hashlib.sha256((output / name).read_bytes()).hexdigest() for name in sorted(names)}
        report["status"] = "PREPARED"
    except (RootEfiError, n104.ProfileError, OSError, UnicodeError) as error:
        report.update(status="FAILED", error=str(error) if isinstance(error, RootEfiError) else "matched_efi_adaptation_failed")
        raise RootEfiError(report["error"]) from None
    finally:
        receipt.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8", newline="\n")
    return report


def main(argv=None):
    parser = base.kernel.Parser(description=__doc__)
    parser.add_argument("--port-source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--n104-product-tree", type=Path,
                        help="Use the private, hash-verified 24B119 decoded tree for /product/product-id.")
    parser.add_argument("--ui-inject", action="store_true",
                        help="Fase 0a spike: add boot-arg b2l_inject=1 so the kernel inserts libb2l-inject.dylib.")
    try:
        args = parser.parse_args(argv)
        report = prepare(args.port_source, args.output, product_tree=args.n104_product_tree,
                         ui_inject=args.ui_inject)
    except (RootEfiError, base.kernel.PreparationError, OSError, ValueError):
        report = {"status": "FAILED", "error": "matched_efi_preparation_refused"}
    print(json.dumps({key: report[key] for key in ("status", "profile", "build", "error") if key in report},
                     sort_keys=True))
    return 0 if report["status"] == "PREPARED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
