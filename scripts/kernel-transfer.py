"""Bounded age file transfer, not kernel/parser or hardware acceptance."""

import hashlib
import io
import os
from pathlib import Path
import re
import struct
import subprocess
import zipfile


MAX_KERNEL = 128 * 1024 * 1024


class TransferError(Exception):
    """Fixed code only: no key material, external diagnostics or private paths."""


def require(condition, code):
    if not condition:
        raise TransferError(code)


def recipient(value):
    require(isinstance(value, str) and re.fullmatch(
        r"age1pq1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{1952}", value
    ), "invalid_public_recipient")
    # age itself checks the Bech32 checksum and hybrid public-key encoding.
    return value


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checked_kernel(path, expected, size=None):
    require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected), "invalid_expected_digest")
    require(path.is_file() and not path.is_symlink(), "kernel_not_regular")
    length = path.stat().st_size
    require(4096 <= length <= MAX_KERNEL, "kernel_size_invalid")
    if size is not None:
        require(type(size) is int and size == length, "kernel_size_mismatch")
    require(digest(path) == expected, "kernel_digest_mismatch")
    with path.open("rb") as stream:
        header = stream.read(16)
    require(struct.unpack("<4I", header) == (0xFEEDFACF, 0x100000C, 0, 2), "kernel_header_invalid")
    return length


def checked_ciphertext(path):
    require(path.is_file() and not path.is_symlink()
            and 100 <= path.stat().st_size <= MAX_KERNEL + 1048576, "ciphertext_invalid")
    with path.open("rb") as stream:
        prefix = stream.read(4096)
    parts = prefix.split(b"\n--- ", 1)
    require(len(parts) == 2 and parts[0].startswith(
        b"age-encryption.org/v1\n-> mlkem768x25519 "
    ) and parts[0].count(b"\n-> ") == 1, "ciphertext_invalid")


def fresh_output(output):
    require(not output.exists() and not output.is_symlink(), "output_exists")
    output.mkdir(parents=True, mode=0o700)


def run_age(age, args, output, phase):
    env = {key: value for key, value in os.environ.items() if not key.startswith("AGE_")}
    env["AGE_PQC_REQUIRED"] = "YES"
    try:
        with (output / (phase + ".log")).open("xb") as log:
            result = subprocess.run([str(age), *args], stdin=subprocess.DEVNULL,
                                    stdout=log, stderr=subprocess.STDOUT, env=env,
                                    timeout=120, shell=False)
        require(result.returncode == 0, phase + "_failed")
    except (OSError, subprocess.TimeoutExpired):
        raise TransferError(phase + "_unavailable") from None


def encrypt(kernel, expected, public_recipient, age, output):
    recipient(public_recipient)
    size = checked_kernel(kernel, expected)
    fresh_output(output)
    sealed = output / "kernel.age"
    run_age(age, ["-e", "-r", public_recipient, "-o", str(sealed), str(kernel)], output, "age_encrypt")
    checked_ciphertext(sealed)
    require(size < sealed.stat().st_size <= size + 1048576, "ciphertext_invalid")
    return {"status": "ENCRYPTED_BYTES_CHECKED", "kernel_bytes": size,
            "kernel_sha256": expected, "ciphertext_bytes": sealed.stat().st_size,
            "ciphertext_sha256": digest(sealed),
            "recipient_sha256": hashlib.sha256(public_recipient.encode()).hexdigest(),
            "flash_clearance": "BLOCKED"}


def decrypt(sealed, identity, expected, size, age, output):
    checked_ciphertext(sealed)
    require(identity.is_file() and not identity.is_symlink(), "identity_not_regular")
    fresh_output(output)
    candidate = output / "candidate.partial"
    run_age(age, ["-d", "-i", str(identity), "-o", str(candidate), str(sealed)], output, "age_decrypt")
    checked_kernel(candidate, expected, size)
    # Create exclusively only after full authentication and hash/size/header
    # checks. Keep the owned candidate as evidence; never overwrite another file.
    os.link(candidate, output / "kernel.macho")
    return {"status": "RECEIVED_BYTES_CHECKED", "kernel_bytes": size,
            "kernel_sha256": expected, "runtime": "NOT_RUN", "flash_clearance": "BLOCKED"}


def unpack_artifact(data, expected, size, output):
    """Read only the exact ciphertext entry; never extract supplied paths."""
    require(isinstance(expected, str) and re.fullmatch(r"[0-9a-f]{64}", expected)
            and type(size) is int and 100 <= size <= MAX_KERNEL + 1048576,
            "invalid_artifact_expectation")
    require(22 <= len(data) <= MAX_KERNEL + 2097152, "artifact_zip_size_invalid")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            require(len(entries) == 1, "artifact_entry_invalid")
            item = entries[0]
            require(item.filename == "kernel.age" and not item.is_dir()
                    and item.file_size == size and 0 <= item.compress_size <= len(data)
                    and item.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                    and not item.flag_bits & 1
                    and (item.external_attr >> 16) & 0o170000 in (0, 0o100000),
                    "artifact_entry_invalid")
            with archive.open(item) as stream:
                payload = stream.read(size + 1)
            require(len(payload) == size, "artifact_entry_invalid")
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, EOFError):
        raise TransferError("artifact_zip_invalid") from None
    require(hashlib.sha256(payload).hexdigest() == expected, "ciphertext_digest_mismatch")
    fresh_output(output)
    target = output / "kernel.age"
    target.write_bytes(payload)
    checked_ciphertext(target)
    return target
