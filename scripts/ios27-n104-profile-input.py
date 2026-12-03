#!/usr/bin/env python3
"""Acquire one fixed private N104 IM4P input, not a loader or phone image."""
import hashlib
import os
import zipfile

PIN = {
    "member": "Firmware/all_flash/DeviceTree.n104ap.im4p",
    "header_offset": 10896998735, "member_bytes": 45289, "compressed_bytes": 45288,
    "zip_crc32": 3656117152,
    "manifest_reference_digest": "c984c2fc6542932656540ae089c8a3e408549e96fc8d070ef75000a48413510476bd282430ed84a78c9b317bd0197146",
}


class ProfileError(ValueError):
    pass


def check(condition, reason):
    if not condition:
        raise ProfileError(reason)


def acquire(archive, output):
    accepted, partial = output / "N104.im4p", output / "N104.im4p.partial"
    check(not any(path.exists() or path.is_symlink() for path in (accepted, partial)), "profile_output_exists")
    matches = [item for item in archive.infolist() if item.filename == PIN["member"]]
    check(len(matches) == 1, "profile_member_refused")
    item = matches[0]
    check(item.header_offset == PIN["header_offset"] and item.file_size == PIN["member_bytes"]
          and item.compress_size == PIN["compressed_bytes"] and item.compress_type == zipfile.ZIP_DEFLATED
          and item.flag_bits == 0 and item.CRC == PIN["zip_crc32"], "profile_zip_metadata_refused")
    with archive.open(item) as source, partial.open("xb") as target:
        data = source.read(PIN["member_bytes"]+1)
        check(len(data) == PIN["member_bytes"], "profile_member_size_refused")
        check(target.write(data) == len(data), "profile_write_failed")
    expected = PIN["manifest_reference_digest"]
    check(hashlib.sha384(data).hexdigest() == expected, "profile_reference_domain_or_digest_mismatch")
    readback = partial.read_bytes()
    check(len(readback) == len(data) and hashlib.sha384(readback).hexdigest() == expected,
          "profile_readback_mismatch")
    os.link(partial, accepted)
    partial.unlink()
    return {"status": "FIXED_N104_IM4P_BYTES_VERIFIED", "bytes": len(data), "sha384": expected,
            "manifest_reference_matched": True, "zip_crc_checked": True,
            "independent_readback_matched": True, "decompressed": False,
            "profile_changed": False, "phone_access": False, "flash_clearance": "BLOCKED"}
