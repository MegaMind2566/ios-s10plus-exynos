"""Original macro/receipt fixtures, never a kernel or real prepared XNU tree."""

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("geometry_profile", ROOT / "scripts/prepare-ios27-geometry.py")
geometry = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(geometry)
HEADER = (
    "/* Original macro fixture, not an Apple source header. */\n"
    "#define SHARED_REGION_BASE_ARM64                0x180000000ULL\n"
    "#define SHARED_REGION_SIZE_ARM64                0x180000000ULL\n"
    "#define SHARED_REGION_NESTING_BASE_ARM64        SHARED_REGION_BASE_ARM64\n"
    "#define SHARED_REGION_NESTING_SIZE_ARM64        SHARED_REGION_SIZE_ARM64\n"
    "#define SHARED_REGION_NESTING_MIN_ARM64         ?\n"
)


class GeometryProfileTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/geometry-profile-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_only_b2l_receives_seven_gib_and_nesting_stays_coupled(self):
        changed = geometry.transform_shared_region(HEADER)
        self.assertIn("#if defined(ARM64_BOARD_CONFIG_B2L)", changed)
        self.assertIn("0x1C0000000ULL", changed)
        self.assertIn("#else\n#define SHARED_REGION_SIZE_ARM64                0x180000000ULL", changed)
        self.assertIn("#define SHARED_REGION_NESTING_SIZE_ARM64        SHARED_REGION_SIZE_ARM64", changed)
        self.assertIn("SHARED_REGION_BASE_ARM64                0x180000000ULL", changed)

    def test_changed_duplicate_or_already_profiled_header_refuses(self):
        for source in (HEADER.replace("0x180000000ULL", "0x100000000ULL"),
                       HEADER + HEADER, geometry.transform_shared_region(HEADER)):
            with self.assertRaises(geometry.GeometryError):
                geometry.transform_shared_region(source)

    def test_reviewed_evidence_requires_the_exact_native_record(self):
        evidence = geometry.read_evidence()
        self.assertEqual(evidence["required_region_bytes"], 7106510848)
        self.assertEqual(geometry.REGION_BYTES - evidence["required_region_bytes"], 409681920)
        changed = self.root / "changed.json"
        changed.write_text(json.dumps({**evidence, "source_commit": "0"*40}))
        with self.assertRaisesRegex(geometry.GeometryError, "geometry_evidence_mismatch"):
            geometry.read_evidence(changed)

    def test_macro_probe_uses_the_actual_transformed_block(self):
        changed = geometry.transform_shared_region(HEADER)
        probes = geometry.macro_probes(changed)
        self.assertEqual(set(probes), {"b2l", "non-b2l"})
        for name, program in probes.items():
            self.assertIn("#if defined(ARM64_BOARD_CONFIG_B2L)", program)
            self.assertIn("_Static_assert", program)
            self.assertIn("SHARED_REGION_NESTING_SIZE_ARM64", program)
            self.assertIn("0x1C0000000ULL" if name == "b2l" else "0x180000000ULL", program)

    def fake_prepare(self, port, xnu, output, profile):
        self.assertEqual(profile, "kernel-only")
        path = Path(output) / "xnu/osfmk/mach/shared_region.h"
        path.parent.mkdir(parents=True)
        path.write_text(HEADER, newline="\n")
        return {"status": "PREPARED", "profile": "kernel-only", "patch_count": 59,
                "profile_files": {}, "kernel_build": "NOT_RUN", "phone_access": False}

    def test_wrapper_keeps_original_profile_and_records_only_fresh_derivative(self):
        output = self.root / "derivative"
        before = (ROOT / "scripts/prepare-kernel.py").read_bytes()
        with patch.object(geometry.base, "prepare", side_effect=self.fake_prepare), \
                patch.object(geometry, "BASE_HEADER_SHA256", hashlib.sha256(HEADER.encode()).hexdigest()):
            report = geometry.prepare(self.root / "port", self.root / "xnu", output)
        self.assertEqual(report["profile"], "kernel-only-ios27-geometry")
        self.assertEqual(report["base_profile"], "kernel-only")
        self.assertEqual(report["patch_count"], 59)
        self.assertEqual(report["status"], "PREPARED")
        self.assertEqual(report["geometry_adaptation"]["selected_region_bytes"], 7*1024**3)
        self.assertFalse(report["geometry_adaptation"]["physical_ram_allocation"])
        self.assertEqual(report["kernel_build"], "NOT_RUN")
        self.assertEqual(before, (ROOT / "scripts/prepare-kernel.py").read_bytes())
        self.assertEqual(json.loads((output / "preparation.json").read_text()), report)

    def test_existing_output_or_changed_evidence_refuses_before_preparation(self):
        marker = self.root / "owner.fixture"
        marker.write_text("retain")
        with patch.object(geometry.base, "prepare") as prepare:
            with self.assertRaisesRegex(geometry.GeometryError, "output_exists"):
                geometry.prepare(self.root / "port", self.root / "xnu", self.root)
        prepare.assert_not_called()
        self.assertEqual(marker.read_text(), "retain")

    def test_bad_prepared_header_cannot_leave_a_successful_derivative_receipt(self):
        output = self.root / "failed"
        with patch.object(geometry.base, "prepare", side_effect=self.fake_prepare):
            with self.assertRaisesRegex(geometry.GeometryError, "shared_region_source_mismatch"):
                geometry.prepare(self.root / "port", self.root / "xnu", output)
        report = json.loads((output / "preparation.json").read_text())
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(report["profile"], "kernel-only-ios27-geometry")
        self.assertEqual(report["kernel_build"], "NOT_RUN")


if __name__ == "__main__":
    unittest.main()
