"""Strict two-ciphertext receipt; no downloads, input execution or phone access."""
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


transfer = load("matched_transfer_base", "kernel-transfer.py")
profile = load("matched_transfer_profile", "prepare-ios27-root.py")
MAX_HELPER = 512 << 10
NAMES = {"kernel.age", "diagnostic.age"}


def expectation(row, minimum, maximum):
    transfer.require(isinstance(row, dict) and type(row.get("bytes")) is int
                     and minimum <= row["bytes"] <= maximum
                     and isinstance(row.get("sha256"), str)
                     and re.fullmatch("[0-9a-f]{64}", row["sha256"]), "invalid_pair_expectation")


def unpack_artifact(data, expected, output):
    """Expected hashes/sizes must come from the independently checked native run."""
    transfer.require(isinstance(expected, dict) and set(expected) == NAMES, "invalid_pair_expectation")
    expectation(expected["kernel.age"], 100, transfer.MAX_KERNEL+(1 << 20))
    expectation(expected["diagnostic.age"], 100, MAX_HELPER+(1 << 20))
    transfer.require(type(data) is bytes and 22 <= len(data) <= transfer.MAX_KERNEL+MAX_HELPER+(3 << 20),
                     "pair_zip_size_invalid")
    payloads = {}
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            transfer.require(len(entries) == 2 and {item.filename for item in entries} == NAMES,
                             "pair_entries_invalid")
            for item in entries:
                row = expected[item.filename]
                transfer.require(item.orig_filename == item.filename and not item.is_dir()
                                 and item.file_size == row["bytes"] and 0 <= item.compress_size <= len(data)
                                 and item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                                 and not item.flag_bits & 1
                                 and (item.external_attr >> 16) & 0o170000 in (0, 0o100000),
                                 "pair_entries_invalid")
                with archive.open(item) as stream:
                    value = stream.read(row["bytes"]+1)
                transfer.require(len(value) == row["bytes"]
                                 and hashlib.sha256(value).hexdigest() == row["sha256"],
                                 "pair_ciphertext_mismatch")
                payloads[item.filename] = value
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError):
        raise transfer.TransferError("pair_zip_invalid") from None
    output = Path(output)
    transfer.fresh_output(output)
    paths = {}
    for name, value in payloads.items():
        target = output / name
        with target.open("xb") as stream:
            transfer.require(stream.write(value) == len(value), "pair_short_write")
        transfer.require(transfer.digest(target) == expected[name]["sha256"], "pair_ciphertext_mismatch")
        transfer.checked_ciphertext(target)
        paths[name] = target
    return paths


def decrypt_components(sealed, identity, kernel_expected, helper_expected, age, output):
    """Publish neither component until both complete authentications/checks pass."""
    expectation(kernel_expected, 4096, transfer.MAX_KERNEL)
    expectation(helper_expected, 32, MAX_HELPER)
    transfer.require(isinstance(sealed, dict) and set(sealed) == NAMES, "pair_entries_invalid")
    for path in sealed.values():
        transfer.checked_ciphertext(Path(path))
    identity, output = Path(identity), Path(output)
    transfer.require(identity.is_file() and not identity.is_symlink(), "identity_not_regular")
    transfer.fresh_output(output)
    kernel, helper = output / "kernel.partial", output / "diagnostic.partial"
    for name, target, phase in (("kernel.age", kernel, "age_kernel_decrypt"),
                                ("diagnostic.age", helper, "age_diagnostic_decrypt")):
        transfer.run_age(age, ["-d", "-i", str(identity), "-o", str(target), str(sealed[name])], output, phase)
    transfer.checked_kernel(kernel, kernel_expected["sha256"], kernel_expected["bytes"])
    try:
        actual_helper = profile.helper_metadata(helper, helper_expected["sha256"])
    except profile.RootProfileError:
        raise transfer.TransferError("received_helper_refused") from None
    transfer.require(actual_helper == helper_expected, "received_helper_metadata_mismatch")
    complete = output / "complete"
    complete.mkdir(mode=0o700)
    os.link(kernel, complete / "kernel.macho")
    os.link(helper, complete / "b2l-ios27-runtime-diagnostic")
    return {"status": "MATCHED_COMPONENT_BYTES_RECEIVED_NOT_EXECUTED", "kernel": kernel_expected,
            "helper": actual_helper, "runtime": "NOT_RUN", "flash_clearance": "BLOCKED"}
