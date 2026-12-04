"""Strict, pure byte inspection of this project's compact 4 MiB Mu profile."""

import hashlib
import lzma
import re
import struct
import uuid


LOADER_GUID = "92742d9e-1a4f-42f8-9dc9-53895297b2f4"
WRAPPER_GUID = "9e21fd93-9c72-4c15-8c4b-e77f1db2d792"
LZMA_GUID = "ee4e5898-3914-4259-9d6e-dc7bd79403cf"
WINDOWS_GUIDS = {
    "643d4788-63c8-40d2-bd7a-6842e66850d1",
    "cc680c97-94ce-4c09-a377-4bed5e6e9cb9",
}
MAX_EXPANDED = 8 * 1024 * 1024


class InspectionError(Exception):
    """Unsupported or inconsistent profile bytes; not flash clearance."""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, code):
    if not condition:
        raise InspectionError(code)


def files(volume):
    require(len(volume) >= 72 and volume[40:44] == b"_FVH", "invalid_fv_header")
    length = struct.unpack_from("<Q", volume, 32)[0]
    header = struct.unpack_from("<H", volume, 48)[0]
    require(length == len(volume) and 72 <= header <= length and header % 2 == 0
            and volume[55] == 2, "invalid_fv_bounds")
    require(sum(struct.unpack("<" + "H" * (header // 2), volume[:header])) % 65536 == 0,
            "fv_checksum_mismatch")
    require(struct.unpack_from("<I", volume, 44)[0] & 0x800, "unsupported_erase_polarity")
    result = []
    seen = set()
    at = (header + 7) & ~7
    while at < length:
        if volume[at:] == b"\xff" * (length - at):
            break
        require(at + 24 <= length and len(result) < 512, "invalid_ffs_bounds")
        raw = volume[at:at + 24]
        size = int.from_bytes(raw[20:23], "little")
        require(not raw[19] & 1 and 24 <= size <= length - at, "invalid_ffs_bounds")
        require((sum(raw) - raw[17] - raw[23]) % 256 == 0, "ffs_checksum_mismatch")
        require(raw[23] ^ 0xFF == 7, "invalid_ffs_state")
        body = volume[at + 24:at + size]
        require((sum(body) + raw[17]) % 256 == 0 if raw[19] & 0x40 else raw[17] == 0xAA,
                "ffs_data_checksum_mismatch")
        guid = str(uuid.UUID(bytes_le=raw[:16]))
        require(guid not in seen or raw[18] == 0xF0, "duplicate_ffs_guid")
        seen.add(guid)
        result.append((guid, raw[18], body))
        at = (at + size + 7) & ~7
    return result


def sections(data):
    result = []
    at = 0
    while at < len(data):
        require(at + 4 <= len(data) and len(result) < 512, "invalid_section_bounds")
        size = int.from_bytes(data[at:at + 3], "little")
        require(4 <= size <= len(data) - at and size != 0xFFFFFF, "invalid_section_bounds")
        result.append((data[at + 3], data[at + 4:at + size]))
        at = (at + size + 3) & ~3
    return result


def inspect(image, loader):
    require(len(image) == 4 * 1024 * 1024, "invalid_fd_size")
    require(b"b2l_userspace_bootstrap=0" in loader
            and b"b2l_userspace_bootstrap=1" not in loader, "invalid_loader_profile")
    return _inspect_container(image, loader)


def inspect_matched(image, loader, expected_loader_sha256):
    """Explicit matched profile only; never relax the kernel-only entry point."""
    require(type(loader) is bytes and 256 <= len(loader) <= 1024 * 1024
            and isinstance(expected_loader_sha256, str)
            and re.fullmatch("[0-9a-f]{64}", expected_loader_sha256)
            and digest(loader) == expected_loader_sha256, "matched_loader_identity_invalid")
    require(loader[:2] == b"MZ", "matched_loader_pe_invalid")
    at = struct.unpack_from("<I", loader, 0x3c)[0]
    require(at <= len(loader)-94 and loader[at:at+4] == b"PE\0\0"
            and struct.unpack_from("<H", loader, at+4)[0] == 0xaa64
            and struct.unpack_from("<H", loader, at+24)[0] == 0x20b
            and struct.unpack_from("<H", loader, at+92)[0] == 10, "matched_loader_pe_invalid")
    require(loader.count(b"b2l_userspace_bootstrap=1") == 1
            and loader.count(b"b2l_ios27_diagnostics=1") == 1
            and b"b2l_userspace_bootstrap=0" not in loader
            and all(value in loader for value in (b"iPhone12,1", b"N104", b"iPhone 11", b"sRGB")),
            "matched_loader_profile_invalid")
    report = _inspect_container(image, loader)
    report.update(profile="ios27-experimental-diagnostic-root", diagnostic_optin=True)
    return report


def _inspect_container(image, loader):
    require(len(image) == 4 * 1024 * 1024, "invalid_fd_size")
    outer = files(image)
    wrappers = [body for guid, kind, body in outer if guid == WRAPPER_GUID and kind == 11]
    require(len(wrappers) == 1, "fv_wrapper_missing")
    guided = [body for kind, body in sections(wrappers[0]) if kind == 2]
    require(len(guided) == 1 and len(guided[0]) >= 20, "guided_section_missing")
    data = guided[0]
    require(str(uuid.UUID(bytes_le=data[:16])) == LZMA_GUID
            and struct.unpack_from("<HH", data, 16) == (24, 1),
            "unsupported_guided_section")
    try:
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE, memlimit=64 * 1024 * 1024)
        expanded = decoder.decompress(data[20:], max_length=MAX_EXPANDED + 1)
    except lzma.LZMAError:
        raise InspectionError("invalid_lzma_stream") from None
    require(decoder.eof and not decoder.unused_data and len(expanded) <= MAX_EXPANDED,
            "invalid_lzma_bounds")
    volumes = [body for kind, body in sections(expanded) if kind == 0x17]
    require(len(volumes) == 1, "inner_fv_missing")
    inner = files(volumes[0])
    require(not WINDOWS_GUIDS.intersection(guid for guid, kind, body in outer + inner),
            "windows_app_present")
    loaders = [(kind, body) for guid, kind, body in inner if guid == LOADER_GUID]
    require(len(loaders) == 1 and loaders[0][0] == 9, "loader_file_missing")
    executables = [body for kind, body in sections(loaders[0][1]) if kind == 0x10]
    require(executables == [loader], "embedded_loader_mismatch")
    return {
        "status": "VERIFIED", "firmware_bytes": len(image), "firmware_sha256": digest(image),
        "inner_fv_sha256": digest(volumes[0]), "inner_file_count": len(inner),
        "loader_sha256": digest(loader), "loader_bytes": len(loader),
        "windows_apps_absent": True, "runtime": "NOT_RUN", "flash_clearance": "BLOCKED",
    }
