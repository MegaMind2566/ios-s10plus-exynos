"""Return a supported embedded value only after its original raw hash matches."""
import hashlib
import re
import struct


class RecoveryError(ValueError):
    """Unsupported or mismatched facts; never expose raw metadata in errors."""


def _integer(value, maximum):
    if type(value) is not int or not 0 <= value <= maximum:
        raise RecoveryError("embedded_recovery_integer_refused")
    return value


def recover(attribute, *, file_data=None, link_target=None):
    if (not isinstance(attribute, dict) or attribute.get("storage") != "embedded-hashed"
            or _integer(attribute.get("raw_flags"), 65535) & 3 != 2):
        raise RecoveryError("embedded_recovery_storage_refused")
    size = _integer(attribute.get("bytes"), 65535)
    expected_hash = attribute.get("sha256")
    if not isinstance(expected_hash, str) or re.fullmatch("[0-9a-f]{64}", expected_hash) is None:
        raise RecoveryError("embedded_recovery_reference_refused")
    name = attribute.get("name")
    if name == "com.apple.decmpfs":
        header = attribute.get("embedded_compression_header")
        if not isinstance(header, dict) or link_target is not None:
            raise RecoveryError("embedded_recovery_header_refused")
        kind = _integer(header.get("type"), (1 << 32) - 1)
        logical = _integer(header.get("uncompressed_bytes"), 16 << 30)
        if kind == 9:
            if type(file_data) is not bytes or len(file_data) != logical or size != logical + 17:
                raise RecoveryError("embedded_recovery_logical_size_refused")
            # Only this observed marker is supported. A different original
            # marker MUST fail its raw hash; do not guess alternate encodings.
            raw = struct.pack("<IIQ", 0x636D7066, kind, logical) + b"\xcc" + file_data
        elif kind in (4, 14):
            if size != 16 or file_data is not None:
                raise RecoveryError("embedded_recovery_fixed_header_size_refused")
            raw = struct.pack("<IIQ", 0x636D7066, kind, logical)
        else:
            raise RecoveryError("embedded_recovery_compression_class_refused")
    elif name == "com.apple.fs.symlink":
        if (type(link_target) is not bytes or not 0 < len(link_target) <= 4096
                or b"\0" in link_target or file_data is not None
                or _integer(attribute.get("symlink_target_bytes"), 4096) != len(link_target)
                or attribute.get("symlink_target_sha256") != hashlib.sha256(link_target).hexdigest()):
            raise RecoveryError("embedded_recovery_symlink_facts_refused")
        try:
            link_target.decode("utf-8", "strict")
        except UnicodeDecodeError as error:
            raise RecoveryError("embedded_recovery_symlink_utf8_refused") from error
        if size == len(link_target):
            raw = link_target
        elif size == len(link_target) + 1:
            raw = link_target + b"\0"
        else:
            raise RecoveryError("embedded_recovery_symlink_length_refused")
    else:
        raise RecoveryError("embedded_recovery_name_refused")
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != expected_hash:
        raise RecoveryError("embedded_recovery_raw_hash_or_length_mismatch")
    return raw
