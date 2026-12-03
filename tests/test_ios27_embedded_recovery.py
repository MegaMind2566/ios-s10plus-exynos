"""Original exact-recovery controls; hash matching, not metadata invention."""
import hashlib
import importlib.util
from pathlib import Path
import struct
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("embedded_recovery", ROOT / "scripts/ios27-embedded-recovery.py")
recovery = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(recovery)


def attribute(name, raw, flags=2):
    return {"name": name, "raw_flags": flags, "storage": "embedded-hashed",
            "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


class EmbeddedRecoveryTests(unittest.TestCase):
    def test_type9_returns_only_exact_original_hashed_bytes(self):
        data = b"original logical data"
        raw = struct.pack("<IIQ", 0x636D7066, 9, len(data)) + b"\xcc" + data
        attr = attribute("com.apple.decmpfs", raw)
        attr["embedded_compression_header"] = {"type": 9, "uncompressed_bytes": len(data)}
        self.assertEqual(recovery.recover(attr, file_data=data), raw)
        with self.assertRaises(recovery.RecoveryError):
            recovery.recover(attr, file_data=b"changed logical data")

    def test_resource_compression_headers_are_exact_and_do_not_create_forks(self):
        for kind in (4, 14):
            raw = struct.pack("<IIQ", 0x636D7066, kind, 1 << 32)
            attr = attribute("com.apple.decmpfs", raw)
            attr["embedded_compression_header"] = {"type": kind, "uncompressed_bytes": 1 << 32}
            self.assertEqual(recovery.recover(attr), raw)
            padded = dict(attr, bytes=17, sha256=hashlib.sha256(raw + b"\0").hexdigest())
            with self.assertRaises(recovery.RecoveryError):
                recovery.recover(padded)

    def test_symlink_matches_known_target_and_single_optional_nul(self):
        target = "../original".encode()
        for suffix in (b"", b"\0"):
            raw = target + suffix
            attr = attribute("com.apple.fs.symlink", raw, 6)
            attr.update(symlink_target_bytes=len(target),
                        symlink_target_sha256=hashlib.sha256(target).hexdigest())
            self.assertEqual(recovery.recover(attr, link_target=target), raw)
            with self.assertRaises(recovery.RecoveryError):
                recovery.recover(attr, link_target=b"../changed")

    def test_an_unobserved_marker_is_not_guessed_from_its_known_hash(self):
        data = b"original"
        raw = struct.pack("<IIQ", 0x636D7066, 9, len(data)) + b"\x7f" + data
        attr = attribute("com.apple.decmpfs", raw)
        attr["embedded_compression_header"] = {"type": 9, "uncompressed_bytes": len(data)}
        with self.assertRaises(recovery.RecoveryError):
            recovery.recover(attr, file_data=data)

    def test_symlink_length_boolean_is_not_an_exact_numeric_fact(self):
        attr = attribute("com.apple.fs.symlink", b"a", 6)
        attr.update(symlink_target_bytes=True, symlink_target_sha256=hashlib.sha256(b"a").hexdigest())
        with self.assertRaises(recovery.RecoveryError):
            recovery.recover(attr, link_target=b"a")

    def test_hash_storage_class_and_scalar_bounds_refuse(self):
        raw = struct.pack("<IIQ", 0x636D7066, 4, 7)
        good = attribute("com.apple.decmpfs", raw)
        good["embedded_compression_header"] = {"type": 4, "uncompressed_bytes": 7}
        for changes in ({"sha256": "0" * 64}, {"storage": "stream-unread"},
                        {"name": "unknown"}, {"bytes": True}, {"bytes": 65536},
                        {"embedded_compression_header": {"type": 99, "uncompressed_bytes": 7}},
                        {"embedded_compression_header": {"type": 4, "uncompressed_bytes": 1 << 64}}):
            with self.subTest(changes=changes), self.assertRaises(recovery.RecoveryError):
                recovery.recover(dict(good, **changes))
