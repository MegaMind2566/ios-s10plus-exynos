"""Original FV/FFS fixtures, not a bootable or distributable firmware image."""

import importlib.util
import lzma
from pathlib import Path
import struct
import unittest
import uuid


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("inspect_firmware", ROOT / "scripts/inspect-firmware.py")
fw = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fw)
LOADER = b"original non-executable fixture b2l_userspace_bootstrap=0"
LOADER_GUID = "92742d9e-1a4f-42f8-9dc9-53895297b2f4"
WRAPPER_GUID = "9e21fd93-9c72-4c15-8c4b-e77f1db2d792"
LZMA_GUID = "ee4e5898-3914-4259-9d6e-dc7bd79403cf"


def section(kind, body):
    return (len(body) + 4).to_bytes(3, "little") + bytes([kind]) + body


def file(guid, kind, body):
    header = bytearray(uuid.UUID(guid).bytes_le + b"\0\xaa" + bytes([kind, 0]))
    header += (24 + len(body)).to_bytes(3, "little") + b"\xf8"
    header[16] = (-sum(header) + header[17] + header[23]) % 256
    result = bytes(header) + body
    return result + b"\xff" * (-len(result) % 8)


def volume(files, size):
    header = bytearray(72)
    header[16:32] = uuid.UUID("8c8ce578-8a3d-4f1c-9935-896185c32dd3").bytes_le
    struct.pack_into("<Q4sIHHHBBIIII", header, 32, size, b"_FVH", 0x800,
                     72, 0, 0, 0, 2, size // 4096, 4096, 0, 0)
    struct.pack_into("<H", header, 50, (-sum(struct.unpack("<36H", header))) % 65536)
    used = bytes(header) + files
    assert len(used) < size
    return used + b"\xff" * (size - len(used))


def fixture(extra_files=b"", loader=LOADER):
    inner = volume(file(LOADER_GUID, 9, section(0x10, loader)) + extra_files, 4096)
    packed = lzma.compress(section(0x17, inner), format=lzma.FORMAT_ALONE)
    guided = uuid.UUID(LZMA_GUID).bytes_le + struct.pack("<HH", 24, 1) + packed
    return volume(file(WRAPPER_GUID, 11, section(2, guided)), 4 * 1024 * 1024)


class FirmwareInspectionTests(unittest.TestCase):
    def test_extracts_the_selected_loader_from_actual_fd_bytes_not_intermediates(self):
        report = fw.inspect(fixture(), LOADER)
        self.assertEqual(report["status"], "VERIFIED")
        self.assertEqual(report["loader_sha256"], fw.digest(LOADER))
        self.assertEqual(report["firmware_bytes"], 4194304)
        self.assertTrue(report["windows_apps_absent"])
        self.assertEqual(report["flash_clearance"], "BLOCKED")
        self.assertEqual(report["runtime"], "NOT_RUN")

    def test_wrong_size_bad_header_or_truncated_ffs_refuse(self):
        image = fixture()
        for invalid in (
            image[:-1], image + b"\0",
            image[:40] + b"BAD!" + image[44:],
            image[:50] + b"\0\0" + image[52:],
            image[:92] + b"\xff\xff\xff" + image[95:],
        ):
            with self.assertRaises(fw.InspectionError):
                fw.inspect(invalid, LOADER)

    def test_unselected_duplicate_or_bootstrap_enabled_loader_refuses(self):
        for image, expected in (
            (fixture(loader=b"different bytes"), LOADER),
            (fixture(file(LOADER_GUID, 9, section(0x10, LOADER))), LOADER),
            (fixture(), LOADER + b"b2l_userspace_bootstrap=1"),
        ):
            with self.assertRaises(fw.InspectionError):
                fw.inspect(image, expected)

    def test_each_windows_component_is_rejected_by_ffs_identity(self):
        for guid in ("643d4788-63c8-40d2-bd7a-6842e66850d1",
                     "cc680c97-94ce-4c09-a377-4bed5e6e9cb9"):
            image = fixture(file(guid, 9, section(0x10, b"original forbidden fixture")))
            with self.assertRaisesRegex(fw.InspectionError, "windows_app_present"):
                fw.inspect(image, LOADER)

    def test_unknown_or_broken_compression_fails_closed(self):
        image = fixture()
        at = image.index(uuid.UUID(LZMA_GUID).bytes_le)
        for invalid in (
            image[:at] + b"\0" * 16 + image[at + 16:],
            image[:at + 20] + b"BROKEN" + image[at + 26:],
        ):
            with self.assertRaises(fw.InspectionError):
                fw.inspect(invalid, LOADER)


if __name__ == "__main__":
    unittest.main()
