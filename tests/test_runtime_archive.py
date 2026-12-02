"""Original non-linkable binary-layout fixtures, never runtime providers."""

import importlib.util
from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("runtime_archive", ROOT / "scripts/runtime-archive.py")
archive = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(archive)

PROFILES = (
    "InstrProfiling", "InstrProfilingBuffer", "InstrProfilingPlatformDarwin",
    "InstrProfilingWriter", "InstrProfilingInternal", "InstrProfilingVersionVar",
)


def object_header(cpu=0x100000C, subtype=0, filetype=1):
    return struct.pack("<8I", 0xFEEDFACF, cpu, subtype, filetype, 0, 0, 0, 0)


def member(name, body, extended=True):
    encoded = name.encode("ascii")
    if extended:
        # BSD inline names may include NUL padding.
        encoded += b"\0" * ((-len(encoded)) % 4)
        raw_name = ("#1/" + str(len(encoded))).encode()
        body = encoded + body
    else:
        raw_name = encoded + b"/"
    header = (raw_name.ljust(16) + b"0".ljust(12) + b"0".ljust(6) +
              b"0".ljust(6) + b"100644".ljust(8) + str(len(body)).encode().ljust(10) + b"`\n")
    return header + body + (b"\n" if len(body) % 2 else b"")


def thin_archive(subtype=0):
    result = b"!<arch>\n" + member("__.SYMDEF SORTED", b"original index fixture")
    for name in PROFILES:
        result += member(name + ".c.o", object_header(subtype=subtype))
    return result + member("extra.o", object_header(subtype=subtype), extended=False)


def fat_archive(entries):
    offset = 8 + len(entries) * 20
    table, bodies = b"", b""
    for cpu, subtype, payload in entries:
        table += struct.pack(">5I", cpu, subtype, offset, len(payload), 0)
        bodies += payload
        offset += len(payload)
    return struct.pack(">2I", 0xCAFEBABE, len(entries)) + table + bodies


class RuntimeArchiveTests(unittest.TestCase):
    def test_selects_exact_arm64_slice_and_checks_every_member_header(self):
        data = fat_archive([(0x100000C, 2, thin_archive(2)), (0x100000C, 0, thin_archive())])
        report = archive.inspect(data)
        self.assertEqual(report["object_count"], 7)
        self.assertTrue(report["all_objects_arm64_all"])
        self.assertTrue(report["symbol_index_present"])
        self.assertTrue(all(report["profile_objects"].values()))
        self.assertEqual(len(report["slice_sha256"]), 64)
        self.assertNotIn("extra.o", str(report))

    def test_thin_archive_is_checked_without_inventing_a_fat_header(self):
        report = archive.inspect(thin_archive())
        self.assertEqual(report["object_count"], 7)
        self.assertTrue(all(report["profile_objects"].values()))

    def test_arm64e_fat_metadata_or_members_do_not_qualify(self):
        for data in (
                thin_archive(2), fat_archive([(0x100000C, 2, thin_archive(2))]),
                fat_archive([(0x100000C, 0, thin_archive(2))]),
                thin_archive() + member("wrong.o", object_header(cpu=0x1000007)),
                thin_archive() + member("wrong.o", object_header(subtype=0x80000000))):
            with self.subTest(data=data[:8]):
                with self.assertRaises(archive.ArchiveError):
                    archive.inspect(data)

    def test_duplicate_overlapping_misaligned_or_out_of_bounds_fat_slices_reject(self):
        good = fat_archive([(0x100000C, 0, thin_archive())])
        cases = [
            fat_archive([(0x100000C, 0, thin_archive()), (0x100000C, 0, thin_archive())]),
            good[:16] + struct.pack(">I", 4) + good[20:],
            good[:20] + struct.pack(">I", 0xFFFFFFFF) + good[24:],
            good[:24] + struct.pack(">I", 31) + good[28:],
            good[:24] + struct.pack(">I", 4) + good[28:],
        ]
        for data in cases:
            with self.subTest(data=data[:28]):
                with self.assertRaises(archive.ArchiveError):
                    archive.inspect(data)

    def test_truncated_archive_bad_names_nonobjects_and_external_thin_archives_reject(self):
        for data in (
                b"!<thin>\n", b"!<arch>\n", thin_archive()[:-1],
                thin_archive() + member("../escape.o", object_header()),
                thin_archive() + member("bad.o", b"BC\xc0\xde"),
                thin_archive() + member("bad.o", object_header(filetype=2)),
                b"!<arch>\n" + b"x" * 60):
            with self.subTest(data=data[:8]):
                with self.assertRaises(archive.ArchiveError):
                    archive.inspect(data)

    def test_missing_profile_member_is_visible_not_silently_supplied(self):
        data = b"!<arch>\n" + member("ordinary.o", object_header())
        report = archive.inspect(data)
        self.assertTrue(report["all_objects_arm64_all"])
        self.assertFalse(any(report["profile_objects"].values()))
        self.assertFalse(report["symbol_index_present"])

    def test_malformed_macho_load_command_bounds_reject(self):
        for body in (
                object_header()[:16] + struct.pack("<II", 1, 8) + b"\0" * 8,
                object_header()[:16] + struct.pack("<II", 1, 8) + b"\0" * 8 + struct.pack("<II", 1, 4),
                object_header()[:16] + struct.pack("<II", 0, 8) + b"\0" * 16):
            with self.subTest(body=body):
                with self.assertRaises(archive.ArchiveError):
                    archive.inspect(b"!<arch>\n" + member("bad.o", body))


if __name__ == "__main__":
    unittest.main()
