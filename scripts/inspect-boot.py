"""Pure byte check of the audited BOOT-v1 / B2LXNU02 container.

Not a Mach-O loader/parser, firmware validator, signer or device operation.
Expected component hashes must come from separately inspected real artifacts.
The default requires an empty metadata field. A Wi-Fi comparison requires the
six expected octets from outside the image; it cannot establish their provenance.
"""

import hashlib
import re
import struct


PAGE = 2048
HEADER = 320
MAX_IMAGE = 144 * 1024 * 1024


class InspectionError(Exception):
    """Fixed diagnostic only; never includes input bytes or private metadata."""


def require(condition, code):
    if not condition:
        raise InspectionError(code)


def inspect(image, *, kernel_sha256, android_component_sha256, boot_partition_bytes=None, expected_wifi_mac=None):
    for digest in (kernel_sha256, android_component_sha256):
        require(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest),
                "invalid_expected_digest")
    if boot_partition_bytes is not None:
        require(type(boot_partition_bytes) is int and boot_partition_bytes > 0, "invalid_capacity")
        require(len(image) <= boot_partition_bytes, "boot_exceeds_capacity")
    require(PAGE <= len(image) <= MAX_IMAGE, "invalid_boot_size")
    require(image[:8] == b"ANDROID!", "android_magic_invalid")
    size, address, ramdisk, ramdisk_address, second, second_address, tags, page, version, os_version = (
        struct.unpack_from("<10I", image, 8)
    )
    require(size > 0 and (address, ramdisk, ramdisk_address, second, second_address, tags,
                         page, version, os_version) == (0x10008000, 0, 0, 0, 0,
                                                       0x10000100, PAGE, 1, 0),
            "android_profile_invalid")
    require(image[48:64] == b"beyond2lte" + bytes(6) and not any(image[64:576])
            and not any(image[608:1632]), "android_board_or_cmdline_invalid")
    require(struct.unpack_from("<IQI", image, 1632) == (0, 0, 1648)
            and not any(image[1648:PAGE]), "android_header_extension_invalid")
    trailer = PAGE + ((size + PAGE - 1) // PAGE) * PAGE
    require(trailer + HEADER <= len(image), "trailer_truncated")
    component = image[PAGE:PAGE+size]
    require(not any(image[PAGE+size:trailer]), "android_padding_invalid")
    expected_id = hashlib.sha1(component + struct.pack("<4I", size, 0, 0, 0)).digest() + bytes(12)
    require(image[576:608] == expected_id, "android_image_id_invalid")
    require(hashlib.sha256(component).hexdigest() == android_component_sha256,
            "android_component_digest_mismatch")
    magic, version, header_size, kernel_size, offset = struct.unpack_from("<8sIIQQ", image, trailer)
    require((magic, version, header_size, offset) == (b"B2LXNU02", 2, HEADER, HEADER),
            "payload_header_invalid")
    require(4096 <= kernel_size <= 128 * 1024 * 1024
            and trailer + HEADER + kernel_size == len(image), "payload_length_invalid")
    require(any(image[trailer+32:trailer+288]), "empty_seed")
    metadata = image[trailer+288:trailer+320]
    if expected_wifi_mac is None:
        require(not any(metadata), "personalized_profile_unsupported")
    else:
        require(type(expected_wifi_mac) is bytes and len(expected_wifi_mac) == 6
                and any(expected_wifi_mac) and not (expected_wifi_mac[0] & 1), "invalid_expected_wifi_mac")
        require(metadata == b"B2LWIFI1" + expected_wifi_mac + bytes(18), "wifi_metadata_mismatch")
    kernel = image[trailer+HEADER:]
    require(struct.unpack_from("<4I", kernel) == (0xFEEDFACF, 0x100000C, 0, 2),
            "kernel_header_invalid")
    require(hashlib.sha256(kernel).hexdigest() == kernel_sha256, "kernel_digest_mismatch")
    result = {
        "status": "CONTAINER_CHECKED", "boot_bytes": len(image),
        "boot_sha256": hashlib.sha256(image).hexdigest(), "android_component_bytes": size,
        "kernel_bytes": kernel_size, "kernel_sha256": kernel_sha256,
        "trailer_file_offset": trailer, "seed_bytes": 256,
        "capacity_comparison": "NOT_PROVIDED" if boot_partition_bytes is None else "FITS_SUPPLIED_CAPACITY",
        "runtime": "NOT_RUN", "flash_clearance": "BLOCKED",
    }
    if expected_wifi_mac is not None:
        result["wifi_metadata_matches_input"] = True
    return result
