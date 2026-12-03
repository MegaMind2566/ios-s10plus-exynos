import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("root_profile", ROOT / "scripts/prepare-ios27-root.py")
profile = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(profile)


class RootProfileTests(unittest.TestCase):
    def test_only_the_enabled_profile_and_readonly_include_are_selected(self):
        source = b'prefix\n#include "b2l_userspace_seed.h"\nsuffix\n'
        with mock.patch.object(profile, "PERSONA_SHA256", hashlib.sha256(source).hexdigest()):
            result = profile.transform_persona(source)
        self.assertEqual(result, source.replace(b'b2l_userspace_seed.h', b'b2l-ios27-root-bootstrap.h'))
        header = profile.profile_header()
        self.assertIn("#define B2L_WITH_USERSPACE_BOOTSTRAP 1", header)
        self.assertIn('#error "The preparation profile must not be overridden"', header)
        self.assertIn("#define B2L_WITH_USERSPACE_BOOTSTRAP 0", profile.base.PROFILE_HEADER)

    def test_exact_cache_loader_handoff_path_changes_without_changing_signature_or_guards(self):
        source = (b'guards\nstatic const char cache[]="/private/var/db/b2l-launchd-bootstrap-v3.plist";\n'
                  b'static const char signature[]="/System/Library/xpc/launchd.plist.sig";\nrest\n')
        with mock.patch.object(profile, "EXEC_CACHE_SHA256", hashlib.sha256(source).hexdigest()):
            result = profile.transform_exec_cache(source)
        self.assertEqual(result, source.replace(b"b2l-launchd-bootstrap-v3.plist", b"b2l-ios27-launchd-cache.plist"))

    def test_new_detached_profile_admits_only_actual_measured_digest_with_every_body_guard_unchanged(self):
        source = (
            b'notice\nstatic const struct { size_t bytes; uint8_t sha256[32]; } b2l_detached_pins[] = {\n'
            b' {668, {0}},\n {980, {1}},\n};\n'
            b'static const uint8_t b2l_extension_plist_sha256[32] = {2};\n'
            b'body with unchanged admission/size/path/read/hash guards\n'
        )
        with mock.patch.object(profile, "DETACHED_SHA256", hashlib.sha256(source).hexdigest()):
            result = profile.transform_detached(source)
        self.assertTrue(result.endswith(b"body with unchanged admission/size/path/read/hash guards\n"))
        self.assertNotIn(b"{668,", result)
        self.assertEqual(result.count(b"{980,"), 1)
        self.assertIn(b"0xc0,0xb7,0xe0,0x6e", result)
        self.assertIn(b"0x01,0x56,0xba,0x24", result)

    def test_unknown_changed_nonbyte_or_already_profiled_sources_refuse(self):
        for transform in (profile.transform_persona, profile.transform_exec_cache, profile.transform_detached):
            for value in (b"", b"unreviewed source", "not bytes", None):
                with self.subTest(transform=transform.__name__, value=value), self.assertRaises(profile.RootProfileError):
                    transform(value)

    def test_missing_or_duplicate_source_anchors_refuse_even_with_a_matched_fixture_digest(self):
        for source in (b"no include", b'#include "b2l_userspace_seed.h"\n'*2):
            with mock.patch.object(profile, "PERSONA_SHA256", hashlib.sha256(source).hexdigest()):
                with self.assertRaises(profile.RootProfileError):
                    profile.transform_persona(source)

    def test_payload_pin_header_contains_only_hash_metadata_and_exact_role_budgets(self):
        header = profile.pin_header(69200, "ab"*32)
        self.assertIn("{69200, 0755,", header)
        self.assertIn("{761, 0644,", header)
        self.assertIn("{2534094, 0644,", header)
        self.assertNotIn("bplist", header)
        self.assertIn("0xab,0xab", header)
        for size in (False, 31, (512 << 10)+1):
            with self.subTest(size=size), self.assertRaises(profile.RootProfileError):
                profile.pin_header(size, "ab"*32)
        for digest in ("", "A"*64, "z"*64, None):
            with self.subTest(digest=digest), self.assertRaises(profile.RootProfileError):
                profile.pin_header(69200, digest)

    def test_existing_output_or_missing_helper_refuses_before_source_preparation(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(profile.spawn, "prepare") as parent:
            root = Path(temporary)
            marker = root / "owner.txt"
            marker.write_text("retain")
            with self.assertRaisesRegex(profile.RootProfileError, "output_exists"):
                profile.prepare(root / "port", root / "xnu", root, root / "missing", "ab"*32)
            with self.assertRaisesRegex(profile.RootProfileError, "helper_file_refused"):
                profile.prepare(root / "port", root / "xnu", root / "new", root / "missing", "ab"*32)
            self.assertFalse((root / "new").exists())
            self.assertEqual(marker.read_text(), "retain")
            parent.assert_not_called()

    def test_non_macho_helper_with_matching_hash_is_not_accepted(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(profile.spawn, "prepare") as parent:
            root = Path(temporary)
            helper = root / "not-an-executable"
            helper.write_bytes(bytes(64))
            with self.assertRaisesRegex(profile.RootProfileError, "helper_loading_contract_refused"):
                profile.prepare(root / "port", root / "xnu", root / "new", helper,
                                hashlib.sha256(helper.read_bytes()).hexdigest())
            self.assertFalse((root / "new").exists())
            parent.assert_not_called()

    def fake_parent(self, port, xnu, output, collision=False):
        folder = output / "xnu/bsd/kern"
        folder.mkdir(parents=True)
        sources = {
            "b2l_persona_seed.c": b'#include "b2l_userspace_seed.h"\n',
            "b2l_exec_bootstrap_cache.h": b'static const char cache[]="/private/var/db/b2l-launchd-bootstrap-v3.plist";\n',
            "b2l_amfi_detached.h": (
                b'static const struct { size_t bytes; uint8_t sha256[32]; } b2l_detached_pins[] = {\n'
                b' {980, {0}},\n};\nstatic const uint8_t b2l_extension_plist_sha256[32] = {0};\nbody\n'),
        }
        for name, value in sources.items():
            (folder / name).write_bytes(value)
        (folder / profile.base.PROFILE_HEADER_NAME).write_bytes(profile.base.PROFILE_HEADER.encode("utf-8"))
        if collision:
            (folder / "b2l-bootstrap27-core.h").write_bytes(b"retain-owned-fixture")
        return {"status": "PREPARED", "profile": profile.spawn.PROFILE, "patch_count": 59,
                "kernel_build": "NOT_RUN", "phone_access": False,
                "profile_files": {}, "copied_files": {"bsd/kern/"+name: "old" for name in sources}}

    def fixture_patches(self):
        digest = lambda value: hashlib.sha256(value).hexdigest()
        return mock.patch.multiple(profile,
            PERSONA_SHA256=digest(b'#include "b2l_userspace_seed.h"\n'),
            EXEC_CACHE_SHA256=digest(b'static const char cache[]="/private/var/db/b2l-launchd-bootstrap-v3.plist";\n'),
            DETACHED_SHA256=digest(
                b'static const struct { size_t bytes; uint8_t sha256[32]; } b2l_detached_pins[] = {\n'
                b' {980, {0}},\n};\nstatic const uint8_t b2l_extension_plist_sha256[32] = {0};\nbody\n'))

    def test_fresh_profile_stages_only_actual_headers_and_hash_metadata_not_a_payload(self):
        # Parent preparation/helper are explicit unit doubles, never a compiled
        # source profile or a real binary. Actual headers are copied unchanged.
        with tempfile.TemporaryDirectory() as temporary, self.fixture_patches(), \
                mock.patch.object(profile.spawn, "prepare", side_effect=self.fake_parent), \
                mock.patch.object(profile, "helper_metadata", return_value={"bytes": 69200, "sha256": "ab"*32}):
            root, output = Path(temporary), Path(temporary) / "new"
            report = profile.prepare(root / "port", root / "xnu", output, root / "helper", "ab"*32)
            self.assertEqual(report["status"], "PREPARED")
            self.assertEqual(report["profile"], profile.PROFILE)
            self.assertEqual(report["patch_count"], 59)
            self.assertEqual(report["kernel_build"], "NOT_RUN")
            self.assertFalse(report["root_bootstrap"]["native_migration_invoked"])
            self.assertFalse(report["root_bootstrap"]["Apple_cache_uploaded"])
            self.assertEqual(json.loads((output / "preparation.json").read_text()), report)
            for name in ("b2l-bootstrap27-core.h", "b2l-ios27-root-bootstrap.h"):
                self.assertEqual((output / "xnu/bsd/kern" / name).read_bytes(), (ROOT / "scripts" / name).read_bytes())
            self.assertFalse((output / "xnu/bsd/kern/b2l_userspace_payload.h").exists())
            for name, digest in report["profile_files"].items():
                self.assertEqual(hashlib.sha256((output / "xnu" / name).read_bytes()).hexdigest(), digest)

    def test_failed_source_or_existing_owned_header_retains_failed_not_prepared_receipt(self):
        for collision in (False, True):
            with self.subTest(collision=collision), tempfile.TemporaryDirectory() as temporary, self.fixture_patches(), \
                    mock.patch.object(profile.spawn, "prepare",
                                      side_effect=lambda p, x, o: self.fake_parent(p, x, o, collision)), \
                    mock.patch.object(profile, "helper_metadata", return_value={"bytes": 69200, "sha256": "ab"*32}):
                root, output = Path(temporary), Path(temporary) / "failed"
                if collision:
                    with self.assertRaises(profile.RootProfileError):
                        profile.prepare(root / "p", root / "x", output, root / "helper", "ab"*32)
                    self.assertEqual((output / "xnu/bsd/kern/b2l-bootstrap27-core.h").read_bytes(),
                                     b"retain-owned-fixture")
                else:
                    with mock.patch.object(profile, "PERSONA_SHA256", "0"*64), self.assertRaises(profile.RootProfileError):
                        profile.prepare(root / "p", root / "x", output, root / "helper", "ab"*32)
                self.assertEqual(json.loads((output / "preparation.json").read_text())["status"], "FAILED")

    def test_cli_invalid_arguments_are_sanitized_and_nonzero(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = profile.main(["--unexpected-private-option", "do-not-echo"])
        self.assertEqual(status, 1)
        self.assertNotIn("do-not-echo", output.getvalue())
        self.assertEqual(json.loads(output.getvalue())["status"], "FAILED")


if __name__ == "__main__":
    unittest.main()
