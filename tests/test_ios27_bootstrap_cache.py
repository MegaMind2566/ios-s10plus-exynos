import hashlib
import importlib.util
from pathlib import Path
import plistlib
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bootstrap_cache", ROOT / "scripts/ios27-bootstrap-cache.py")
bootstrap = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(bootstrap)


def source_cache(value=None, length=8192):
    value = value if value is not None else {
        "LaunchDaemons": {"/System/Library/LaunchDaemons/source.plist": {
            "Label": "source", "ProgramArguments": ["/usr/libexec/source"], "RunAtLoad": True}},
        "LaunchAgents": {}, "UnrelatedMetadata": {"preserved": b"\x01\xff"},
    }
    raw = plistlib.dumps(value, fmt=plistlib.FMT_BINARY, sort_keys=True)
    if length <= len(raw):
        return raw
    # Independent valid fixture: unused space after the complete offset table.
    return raw[:-32]+bytes(length-len(raw))+raw[-32:]


class BootstrapCacheTests(unittest.TestCase):
    def test_only_original_diagnostic_job_is_added_with_all_source_entries_preserved(self):
        source = source_cache()
        original = plistlib.loads(source)
        cache, job, receipt = bootstrap.derive_cache(source, hashlib.sha256(source).hexdigest())
        derived, description = plistlib.loads(cache), plistlib.loads(job)
        self.assertEqual(derived["LaunchDaemons"].pop(bootstrap.JOB_PATH), description)
        self.assertEqual(derived, original)
        self.assertEqual(description["ProgramArguments"], [bootstrap.DIAGNOSTIC_PATH])
        self.assertEqual(description["Label"], "dev.b2l.ios27-runtime-diagnostic")
        self.assertTrue(description["RunAtLoad"])
        self.assertFalse(description["KeepAlive"])
        self.assertEqual(description["UserName"], "root")
        self.assertNotIn("system-app-bootstrap", job.decode())
        self.assertEqual(receipt["source_daemon_count"], 1)
        self.assertEqual(receipt["derived_daemon_count"], 2)
        self.assertTrue(receipt["original_entries_preserved"])
        self.assertEqual(source, source_cache())

    def test_exact_source_handoff_length_and_real_trailer_offset_are_preserved(self):
        source = source_cache(length=12345)
        cache, job, receipt = bootstrap.derive_cache(source, hashlib.sha256(source).hexdigest())
        self.assertEqual(len(cache), len(source))
        self.assertEqual(receipt["source_cache_sha256"], hashlib.sha256(source).hexdigest())
        self.assertEqual(receipt["derived_cache_sha256"], hashlib.sha256(cache).hexdigest())
        self.assertEqual(receipt["job_sha256"], hashlib.sha256(job).hexdigest())
        trailer = cache[-32:]
        objects, _, offsets = struct.unpack(">QQQ", trailer[8:])
        self.assertEqual(offsets+objects*trailer[6], len(cache)-32)

    def test_hash_shape_mismatch_and_nonbytes_refuse_before_parsing(self):
        source = source_cache()
        for expected in ("0"*64, "z"*64, "A"*64, "", None):
            with self.subTest(expected=expected), self.assertRaises(bootstrap.BootstrapCacheError):
                bootstrap.derive_cache(source, expected)
        with self.assertRaises(bootstrap.BootstrapCacheError):
            bootstrap.derive_cache("not bytes", "0"*64)

    def test_owned_or_legacy_job_is_not_overwritten(self):
        for path in (bootstrap.JOB_PATH, "/System/Library/LaunchDaemons/dev.b2l.system-app-bootstrap-v2.plist"):
            source = source_cache({"LaunchDaemons": {path: {"Label": "existing"}}})
            with self.subTest(path=path), self.assertRaises(bootstrap.BootstrapCacheError):
                bootstrap.derive_cache(source, hashlib.sha256(source).hexdigest())

    def test_missing_invalid_or_unbounded_source_refuses_without_budget_changes(self):
        for source in (b"", b"bplist00"+bytes(80), source_cache({"Other": {}}), bytes((4 << 20)+1)):
            with self.subTest(length=len(source)), self.assertRaises(bootstrap.BootstrapCacheError):
                bootstrap.derive_cache(source, hashlib.sha256(source).hexdigest())
        self.assertEqual(bootstrap.contracts.MAX_CACHE_OBJECTS, 100000)

    def test_a_derived_cache_that_does_not_fit_original_handoff_is_refused(self):
        source = source_cache(length=0)
        with self.assertRaises(bootstrap.BootstrapCacheError):
            bootstrap.derive_cache(source, hashlib.sha256(source).hexdigest())


if __name__ == "__main__":
    unittest.main()
