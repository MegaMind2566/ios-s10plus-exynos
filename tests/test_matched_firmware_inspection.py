"""Original non-executable PE/FV fixtures, never a firmware/runtime claim."""
import hashlib
import struct
import unittest

from test_firmware_inspection import file, fixture, fw, LOADER, section


def matched_loader():
    data = bytearray(512)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3c, 128)
    data[128:132] = b"PE\0\0"
    struct.pack_into("<H", data, 132, 0xaa64)
    struct.pack_into("<H", data, 152, 0x20b)
    struct.pack_into("<H", data, 220, 10)
    text = b"iPhone12,1 N104 iPhone 11 sRGB b2l_userspace_bootstrap=1 b2l_ios27_diagnostics=1"
    data[256:256+len(text)] = text
    return bytes(data)


class MatchedFirmwareInspectionTests(unittest.TestCase):
    def test_explicit_matched_entry_point_keeps_structural_checks_and_flash_refusal(self):
        loader = matched_loader()
        report = fw.inspect_matched(fixture(loader=loader), loader, hashlib.sha256(loader).hexdigest())
        self.assertEqual(report["status"], "VERIFIED")
        self.assertEqual(report["profile"], "ios27-experimental-diagnostic-root")
        self.assertTrue(report["diagnostic_optin"])
        self.assertTrue(report["windows_apps_absent"])
        self.assertEqual(report["flash_clearance"], "BLOCKED")

    def test_original_entry_point_still_refuses_matched_profile_and_reverse_refuses_baseline(self):
        loader = matched_loader()
        with self.assertRaises(fw.InspectionError):
            fw.inspect(fixture(loader=loader), loader)
        with self.assertRaises(fw.InspectionError):
            fw.inspect_matched(fixture(), LOADER, hashlib.sha256(LOADER).hexdigest())

    def test_wrong_digest_tokens_or_non_arm64_efi_header_cannot_select_new_profile(self):
        loader = matched_loader()
        for data, digest in (
            (loader, "0"*64),
            (loader.replace(b"b2l_ios27_diagnostics=1", b"b2l_ios27_diagnostics=0"), None),
            (loader.replace(b"N104", b"D094"), None),
            (loader[:132]+b"\0\0"+loader[134:], None),
            (loader[:220]+b"\0\0"+loader[222:], None),
        ):
            expected = digest or hashlib.sha256(data).hexdigest()
            with self.subTest(digest=expected), self.assertRaises(fw.InspectionError):
                fw.inspect_matched(fixture(loader=data), data, expected)

    def test_matched_profile_still_rejects_windows_modules_and_wrong_embedded_bytes(self):
        loader = matched_loader()
        expected = hashlib.sha256(loader).hexdigest()
        for guid in fw.WINDOWS_GUIDS:
            with self.assertRaisesRegex(fw.InspectionError, "windows_app_present"):
                fw.inspect_matched(fixture(file(guid, 9, section(0x10, b"forbidden")), loader),
                                   loader, expected)
        with self.assertRaisesRegex(fw.InspectionError, "embedded_loader_mismatch"):
            fw.inspect_matched(fixture(loader=loader+b"X"), loader, expected)
