#!/usr/bin/env python3
"""Build/validate the pinned baseline, then prepare one encrypted artifact."""

import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import tarfile
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("delivery_build_probe", ROOT / "scripts/kernel-build-probe.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)
transfer = probe.load("delivery_transfer", "kernel-transfer.py")
AGE_BYTES = 18128277
AGE_SHA256 = "4df1e454ac5385da12332df159e74c1c834cd59aac80dc084d0dcac3a9ce4876"
AGE_BINARY_SHA256 = "07af3c9eb6db71ff3a59ab89a08fa7af08bd80bbf4d8295b1c5fe0a61de2dc81"
AGE_LICENSE_SHA256 = "afbdb4e07a359499db587ae632815809b1fc1670a92d5449af112ce9a67833a2"
AGE_URL = "https://github.com/FiloSottile/age/releases/download/v1.4.0/age-v1.4.0-darwin-arm64.tar.gz"


def unpack_age(data, output):
    if len(data) != AGE_BYTES or hashlib.sha256(data).hexdigest() != AGE_SHA256:
        raise probe.ProbeError("age_archive_mismatch")
    selected, total = {}, 0
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for index, item in enumerate(archive):
            total += item.size
            if index >= 32 or not 0 <= item.size <= 16 * 1024 * 1024 or total > 64 * 1024 * 1024:
                raise probe.ProbeError("age_archive_bounds_invalid")
            if item.isdir() and item.name.rstrip("/") == "age":
                continue
            path = PurePosixPath(item.name)
            if (not item.isfile() or len(path.parts) != 2 or path.parts[0] != "age"
                    or path.name in (".", "..") or len(path.name) > 128):
                raise probe.ProbeError("age_archive_entry_invalid")
            if item.name in ("age/age", "age/LICENSE"):
                if item.name in selected:
                    raise probe.ProbeError("age_archive_duplicate")
                with archive.extractfile(item) as stream:
                    selected[item.name] = stream.read(item.size + 1)
                if len(selected[item.name]) != item.size:
                    raise probe.ProbeError("age_archive_truncated")
    if set(selected) != {"age/age", "age/LICENSE"}:
        raise probe.ProbeError("age_archive_inputs_missing")
    if (hashlib.sha256(selected["age/age"]).hexdigest() != AGE_BINARY_SHA256
            or hashlib.sha256(selected["age/LICENSE"]).hexdigest() != AGE_LICENSE_SHA256):
        raise probe.ProbeError("age_extracted_digest_mismatch")
    transfer.fresh_output(output)
    (output / "download.tar.gz").write_bytes(data)
    for source, target in (("age/age", "age"), ("age/LICENSE", "LICENSE")):
        (output / target).write_bytes(selected[source])
    (output / "age").chmod(0o700)
    return output / "age"


def prepare_age(output):
    with urllib.request.urlopen(AGE_URL, timeout=60) as response:
        data = response.read(AGE_BYTES + 1)
    return unpack_age(data, output)


def verify_recipient(age, public_recipient, output):
    # Empty-input encryption checks the actual checksum/encoding before a build.
    # This disposable ciphertext is not a kernel and is never uploaded.
    target = output / "recipient-check.age"
    transfer.run_age(age, ["-e", "-r", public_recipient, "-o", str(target)],
                     output, "age_recipient_check")
    transfer.checked_ciphertext(target)


def validated_candidate(work, report):
    revisions = {name: pin for name, (url, pin) in probe.SOURCES.items()}
    if (report.get("status") != "COMPLETED"
            or report.get("kernel_build") != "BUILT_LOADER_PARSE_CHECKED"
            or report.get("profile") != "kernel-only"
            or report.get("baseline_inputs_unchanged") is not True
            or report.get("source_revisions") != revisions):
        raise probe.ProbeError("kernel_build_not_accepted")
    kernel, metadata = probe.kernel_output(work)
    if metadata != report.get("kernel_candidate"):
        raise probe.ProbeError("kernel_receipt_mismatch")
    return kernel, metadata


def collect(output, public_recipient):
    transfer.recipient(public_recipient)
    if not probe.host.collect()["metadata_checks_passed"]:
        return {"status": "FAILED", "error": "host_preflight_failed", "kernel_build": "NOT_RUN"}
    output = Path(output)
    if output.is_symlink():
        raise probe.ProbeError("invalid_or_existing_output")
    output = output.resolve()
    if not output.is_relative_to(ROOT / "out") or output == ROOT / "out" or output.exists():
        raise probe.ProbeError("invalid_or_existing_output")
    output.mkdir(parents=True, mode=0o700)
    # Verify the encryption tool before the expensive build and again afterward.
    age = prepare_age(output / "age-tool")
    verify_recipient(age, public_recipient, output)
    build = probe.collect(output / "probe")
    if build["status"] != "COMPLETED":
        return {"status": "BUILD_FAILED", "build": build, "plaintext_exported": False}
    kernel, metadata = validated_candidate(output / "probe", build)
    if transfer.digest(age) != AGE_BINARY_SHA256:
        raise probe.ProbeError("age_binary_changed")
    sealed = transfer.encrypt(kernel, metadata["sha256"], public_recipient, age, output / "sealed")
    report = {
        "status": "ENCRYPTED_KERNEL_READY", "build": build, "encryption": sealed,
        "plaintext_exported": False, "private_identity_in_runner": False,
        "age_version": "1.4.0", "age_archive_sha256": AGE_SHA256,
        "phone_access": False, "flash_clearance": "BLOCKED",
    }
    (output / "delivery.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main(argv=None):
    parser = probe.Parser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    try:
        report = collect(parser.parse_args(argv).output, os.environ.get("AGE_RECIPIENT", ""))
    except (probe.ProbeError, transfer.TransferError) as error:
        report = {"status": "FAILED", "error": str(error), "plaintext_exported": False}
    except (OSError, ValueError, tarfile.TarError):
        report = {"status": "FAILED", "error": "delivery_io_error", "plaintext_exported": False}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "ENCRYPTED_KERNEL_READY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
