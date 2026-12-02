"""Original source/receipt fixtures, not a prepared kernel."""

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spawn_profile", ROOT / "scripts/prepare-ios27-spawn.py")
profile = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(profile)


class SpawnProfileTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/spawn-profile-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = (profile.INCLUDE + "\n" + profile.DECLARATION + "\n" + profile.COPY_CALL +
                       "\n\tgoto bad;\n}\n/* Original Unicode marker \u200d */\n")

    def test_exact_native_evidence_and_current_decoder_are_required(self):
        evidence = profile.read_evidence()
        self.assertEqual(evidence["leaf"]["leaf_patterns_verified"], 19)
        self.assertTrue(evidence["control"]["control"]["actual_wrapper_text_identical"])
        self.assertEqual(evidence["decoder"]["header_sha256"],
                         hashlib.sha256((ROOT / "scripts/b2l-spawn27.h").read_bytes()).hexdigest())
        with patch.object(profile, "EVIDENCE_DIRECTORY", self.root):
            with self.assertRaises(profile.SpawnPreparationError):
                profile.read_evidence()

    def test_only_b2l_gets_the_guarded_hook_and_original_else_path_is_retained(self):
        changed = profile.transform_exec(self.source)
        self.assertIn('#include "b2l-spawn27.h"', changed)
        self.assertIn("#if defined(ARM64_BOARD_CONFIG_B2L)", changed)
        self.assertIn("#if !defined(ARM64_BOARD_CONFIG_B2L)\n" + profile.DECLARATION, changed)
        self.assertIn("#else\n" + profile.COPY_CALL, changed)
        self.assertIn("b2l_spawn27_copyin(px_args.attrp, &px_sa, px_args.attr_size, is_64)", changed)
        self.assertIn("\n\tgoto bad;\n}\n", changed)

    def test_changed_duplicate_and_already_profiled_source_refuse(self):
        for text in (self.source.replace("libkern.h", "other.h"), self.source+self.source,
                     profile.transform_exec(self.source), self.source+"px_sa_offset"):
            with self.assertRaises(profile.SpawnPreparationError):
                profile.transform_exec(text)

    def fake_geometry(self, port, xnu, output):
        kernel = Path(output) / "xnu"
        (kernel / "bsd/kern").mkdir(parents=True)
        (kernel / "bsd/sys").mkdir()
        (kernel / "bsd/kern/kern_exec.c").write_text(self.source, encoding="utf-8", newline="\n")
        (kernel / "bsd/sys/spawn_internal.h").write_bytes(b"original-header-fixture")
        return {"status": "PREPARED", "profile": "kernel-only-ios27-geometry",
                "patch_count": 59, "profile_files": {}, "kernel_build": "NOT_RUN",
                "phone_access": False, "geometry_adaptation": {"selected_region_bytes": 7 << 30}}

    def test_fresh_wrapper_keeps_geometry_and_records_an_explicit_guarded_subset(self):
        output = self.root / "derived"
        originals = {name: (ROOT / "scripts" / name).read_bytes()
                     for name in ("prepare-kernel.py", "prepare-ios27-geometry.py")}
        evidence = profile.read_evidence()
        original_read = Path.read_text
        def windows_default_read(path, *args, **kwargs):
            if path.name == "kern_exec.c" and "encoding" not in kwargs:
                kwargs["encoding"] = "cp1252"
            return original_read(path, *args, **kwargs)
        with patch.object(profile.geometry, "prepare", side_effect=self.fake_geometry), \
                patch.object(profile, "read_evidence", return_value=evidence), \
                patch.object(Path, "read_text", windows_default_read), \
                patch.object(profile, "EXEC_SHA256", hashlib.sha256(self.source.encode()).hexdigest()), \
                patch.object(profile, "OLD_HEADER_SHA256", hashlib.sha256(b"original-header-fixture").hexdigest()):
            report = profile.prepare(self.root / "port", self.root / "xnu", output)
        self.assertEqual(report["profile"], "kernel-only-ios27-spawn-guarded")
        self.assertEqual(report["patch_count"], 59)
        self.assertEqual(report["geometry_adaptation"]["selected_region_bytes"], 7 << 30)
        self.assertEqual(report["status"], "PREPARED")
        self.assertFalse(report["spawn_adaptation"]["full_modern_policy_implemented"])
        self.assertFalse(report["spawn_adaptation"]["sanitizer_requests_implemented"])
        self.assertEqual(report["kernel_build"], "NOT_RUN")
        self.assertIn("Original Unicode marker \u200d",
                      (output / "xnu/bsd/kern/kern_exec.c").read_text(encoding="utf-8"))
        self.assertEqual(json.loads((output / "preparation.json").read_text()), report)
        for name, data in originals.items():
            self.assertEqual((ROOT / "scripts" / name).read_bytes(), data)

    def test_existing_output_or_wrong_prepared_source_never_becomes_success(self):
        marker = self.root / "owner.fixture"
        marker.write_text("retain")
        with patch.object(profile.geometry, "prepare") as prepare:
            with self.assertRaises(profile.SpawnPreparationError):
                profile.prepare(self.root / "port", self.root / "xnu", self.root)
        prepare.assert_not_called()
        self.assertEqual(marker.read_text(), "retain")
        evidence = profile.read_evidence()
        for bad in ("exec", "header"):
            output = self.root / ("failed-"+bad)
            with patch.object(profile.geometry, "prepare", side_effect=self.fake_geometry), \
                    patch.object(profile, "read_evidence", return_value=evidence), \
                    patch.object(profile, "EXEC_SHA256", "0"*64 if bad == "exec" else hashlib.sha256(self.source.encode()).hexdigest()), \
                    patch.object(profile, "OLD_HEADER_SHA256", "0"*64 if bad == "header" else hashlib.sha256(b"original-header-fixture").hexdigest()):
                with self.assertRaisesRegex(profile.SpawnPreparationError, "spawn_prepared_source_mismatch"):
                    profile.prepare(self.root / "port", self.root / "xnu", output)
            report = json.loads((output / "preparation.json").read_text())
            self.assertEqual(report["status"], "FAILED")
            self.assertEqual(report["profile"], profile.PROFILE)
            self.assertEqual(report["kernel_build"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
