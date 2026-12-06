"""Original non-bootable byte fixtures for the independent container checker."""

import hashlib
import importlib.util
from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("boot_inspection", ROOT / "scripts/inspect-boot.py")
boot = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(boot)


class BootInspectionTests(unittest.TestCase):
    def setUp(self):
        # Header-only fake Mach-O, NOT a kernel; never used outside these tests.
        kernel = bytearray(4096)
        struct.pack_into("<4I", kernel, 0, 0xFEEDFACF, 0x100000C, 0, 2)
        self.kernel = bytes(kernel)
        component = b"unit-fixture-not-firmware" * 7
        image = bytearray(2048 + ((len(component) + 2047) // 2048) * 2048)
        image[:8] = b"ANDROID!"
        struct.pack_into("<10I", image, 8, len(component), 0x10008000, 0, 0, 0, 0,
                         0x10000100, 2048, 1, 0)
        image[48:64] = b"beyond2lte" + bytes(6)
        image[576:596] = hashlib.sha1(component + struct.pack("<4I", len(component), 0, 0, 0)).digest()
        struct.pack_into("<I", image, 1644, 1648)
        image[2048:2048 + len(component)] = component
        self.trailer = len(image)
        image += struct.pack("<8sIIQQ", b"B2LXNU02", 2, 320, len(kernel), 320)
        image += bytes(range(256)) + bytes(32) + kernel
        self.image = bytes(image)
        self.expected = {
            "kernel_sha256": hashlib.sha256(kernel).hexdigest(),
            "android_component_sha256": hashlib.sha256(component).hexdigest(),
        }

    def test_exact_container_is_checked_without_claiming_runtime_or_flash(self):
        result = boot.inspect(self.image, **self.expected)
        self.assertEqual(result["status"], "CONTAINER_CHECKED")
        self.assertEqual(result["kernel_bytes"], 4096)
        self.assertEqual(result["trailer_file_offset"], self.trailer)
        self.assertEqual(result["seed_bytes"], 256)
        self.assertEqual(result["runtime"], "NOT_RUN")
        self.assertEqual(result["flash_clearance"], "BLOCKED")
        self.assertNotIn("seed", {key for key in result if key != "seed_bytes"})

    def test_declared_sizes_and_full_length_are_not_trusted(self):
        for offset, fmt, value in ((8, "<I", 2**32-1), (16, "<I", 1),
                                   (1632, "<I", 1), (self.trailer+16, "<Q", 2**64-1),
                                   (self.trailer+24, "<Q", 128)):
            image = bytearray(self.image)
            struct.pack_into(fmt, image, offset, value)
            with self.subTest(offset=offset), self.assertRaises(boot.InspectionError):
                boot.inspect(bytes(image), **self.expected)
        for image in (self.image[:100], self.image[:-1], self.image+b"hidden"):
            with self.assertRaises(boot.InspectionError):
                boot.inspect(image, **self.expected)

    def test_profile_header_padding_and_image_id_are_checked(self):
        for offset in (0, 12, 36, 40, 48, 64, 576, 608, 1644, 1648, 2300, self.trailer):
            image = bytearray(self.image)
            image[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(boot.InspectionError):
                boot.inspect(bytes(image), **self.expected)

    def test_digest_cannot_authorize_bytes_outside_the_declared_payload(self):
        image = self.image + b"hidden"
        expected = dict(self.expected, kernel_sha256=hashlib.sha256(self.kernel + b"hidden").hexdigest())
        with self.assertRaisesRegex(boot.InspectionError, "payload_length_invalid"):
            boot.inspect(image, **expected)

    def test_mismatched_component_or_kernel_digest_refuses(self):
        for key in self.expected:
            expected = dict(self.expected, **{key: "0" * 64})
            with self.assertRaisesRegex(boot.InspectionError, "digest_mismatch"):
                boot.inspect(self.image, **expected)
        with self.assertRaisesRegex(boot.InspectionError, "invalid_expected_digest"):
            boot.inspect(self.image, **dict(self.expected, kernel_sha256="PRIVATE"))

    def test_wrong_macho_kind_refuses_even_with_matching_expected_hash(self):
        image = bytearray(self.image)
        struct.pack_into("<I", image, self.trailer + 320 + 12, 1)
        expected = dict(self.expected, kernel_sha256=hashlib.sha256(image[-4096:]).hexdigest())
        with self.assertRaisesRegex(boot.InspectionError, "kernel_header_invalid"):
            boot.inspect(bytes(image), **expected)

    def test_personalization_and_seed_bytes_are_never_returned(self):
        image = bytearray(self.image)
        image[self.trailer+288:self.trailer+320] = b"PRIVATE" + bytes(25)
        with self.assertRaisesRegex(boot.InspectionError, "^personalized_profile_unsupported$"):
            boot.inspect(bytes(image), **self.expected)
        image = bytearray(self.image)
        image[self.trailer+32:self.trailer+288] = bytes(256)
        with self.assertRaisesRegex(boot.InspectionError, "empty_seed"):
            boot.inspect(bytes(image), **self.expected)

    def test_wifi_profile_needs_an_independently_supplied_exact_address(self):
        fixture = bytes((2, 0, 0, 0, 0, 7))
        image = bytearray(self.image)
        field = self.trailer + 288
        image[field:field+14] = b"B2LWIFI1" + fixture
        with self.assertRaisesRegex(boot.InspectionError, "^personalized_profile_unsupported$"):
            boot.inspect(image, **self.expected)
        result = boot.inspect(image, expected_wifi_mac=fixture, **self.expected)
        self.assertTrue(result["wifi_metadata_matches_input"])
        self.assertEqual(result["flash_clearance"], "BLOCKED")
        self.assertEqual(result["runtime"], "NOT_RUN")
        self.assertFalse(any(isinstance(value, (bytes, bytearray)) for value in result.values()))
        self.assertNotIn(fixture.hex(), str(result).lower())
        self.assertNotIn(hashlib.sha256(fixture).hexdigest(), str(result))
        for offset in range(32):
            bad = image.copy()
            bad[field + offset] ^= 1
            with self.subTest(offset=offset), self.assertRaisesRegex(boot.InspectionError, "^wifi_metadata_mismatch$"):
                boot.inspect(bad, expected_wifi_mac=fixture, **self.expected)
        with self.assertRaisesRegex(boot.InspectionError, "^wifi_metadata_mismatch$"):
            boot.inspect(self.image, expected_wifi_mac=fixture, **self.expected)

    def test_an_invalid_wifi_input_cannot_approve_its_own_metadata(self):
        for bad in (bytes(6), b"\x01" + bytes(5), bytes(5), bytes(7), "private input", True):
            image = bytearray(self.image)
            field = self.trailer + 288
            image[field:field+8] = b"B2LWIFI1"
            if isinstance(bad, bytes) and len(bad) == 6:
                image[field+8:field+14] = bad
            with self.assertRaisesRegex(boot.InspectionError, "^invalid_expected_wifi_mac$"):
                boot.inspect(image, expected_wifi_mac=bad, **self.expected)

    def test_capacity_is_an_explicit_comparison_not_a_write_clearance(self):
        with self.assertRaisesRegex(boot.InspectionError, "boot_exceeds_capacity"):
            boot.inspect(self.image, **self.expected, boot_partition_bytes=len(self.image)-1)
        result = boot.inspect(self.image, **self.expected, boot_partition_bytes=len(self.image))
        self.assertEqual(result["capacity_comparison"], "FITS_SUPPLIED_CAPACITY")
        self.assertEqual(result["flash_clearance"], "BLOCKED")
        for bad in (0, -1, True, "100000"):
            with self.assertRaisesRegex(boot.InspectionError, "invalid_capacity"):
                boot.inspect(self.image, **self.expected, boot_partition_bytes=bad)


if __name__ == "__main__":
    unittest.main()
