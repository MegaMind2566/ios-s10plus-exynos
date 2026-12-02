"""Original SDK metadata fixtures; no Apple SDK or usable archive is included."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("sdk_inventory", ROOT / "scripts/sdk-inventory.py")
sdk = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sdk)


class SdkInventoryTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/sdk-unit-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.archive = self.root / "usr/local/lib/kernel/platform/libcc_kext.a"
        self.archive.parent.mkdir(parents=True)
        self.archive.write_bytes(b"original non-linkable archive fixture")

    def test_exact_arm64_not_arm64e_and_text_stubs_are_not_providers(self):
        self.archive.with_suffix(".tbd").write_text("original non-linkable text stub fixture")
        with patch.object(sdk.kdk, "run", return_value=b"arm64e\n"):
            report = sdk.inventory(self.root)
        self.assertFalse(report["generic_arm64_archive_found"])
        self.assertEqual(len(report["libraries"]), 2)
        self.assertEqual(report["libraries"][1]["kind"], "text-stub")
        with patch.object(sdk.kdk, "run", return_value=b"x86_64 arm64\n"):
            self.assertTrue(sdk.inventory(self.root)["generic_arm64_archive_found"])
        self.archive.unlink()
        with patch.object(sdk.kdk, "run") as native:
            self.assertFalse(sdk.inventory(self.root)["generic_arm64_archive_found"])
            native.assert_not_called()

    def test_invalid_architecture_and_member_path_are_rejected(self):
        with patch.object(sdk.kdk, "run", return_value=b"arm64 PRIVATE\n"):
            with self.assertRaisesRegex(sdk.kdk.InspectionError, "invalid_architectures"):
                sdk.inventory(self.root)
        bad = self.root / "PRIVATE path/libcc_kext.a"
        bad.parent.mkdir()
        bad.write_bytes(b"original fixture")
        with patch.object(sdk.kdk, "run", return_value=b"arm64\n"):
            with self.assertRaisesRegex(sdk.kdk.InspectionError, "invalid_sdk_library_path"):
                sdk.inventory(self.root)

    def test_host_preflight_failure_stops_before_sdk_commands(self):
        with patch.object(sdk.host, "collect", return_value={"metadata_checks_passed": False}):
            with patch.object(sdk.kdk, "run") as native:
                report = sdk.collect()
                native.assert_not_called()
        self.assertEqual(report["status"], "FAILED")
        self.assertEqual(report["build_clearance"], "BLOCKED")

    def test_cli_os_error_is_generic_and_never_echoes_a_path(self):
        output = io.StringIO()
        with patch.object(sdk, "collect", side_effect=OSError("PRIVATE user/path")):
            with contextlib.redirect_stdout(output):
                self.assertEqual(sdk.main(), 1)
        self.assertEqual(json.loads(output.getvalue())["error"], "sdk_inventory_io_error")
        self.assertNotIn("PRIVATE", output.getvalue())

    def test_manual_workflow_is_the_same_read_only_boundary_with_inventory_only(self):
        expected = json.loads((ROOT / ".github/workflows/macos-preflight.yml").read_text())
        expected["name"] = "SDK crypto-provider metadata inventory"
        expected["jobs"]["metadata"]["steps"][2] = {
            "name": "Inventory selected SDK metadata only",
            "run": "python3 scripts/sdk-inventory.py",
            "timeout-minutes": 2,
        }
        workflow = json.loads((ROOT / ".github/workflows/sdk-inventory.yml").read_text())
        self.assertEqual(workflow, expected)


if __name__ == "__main__":
    unittest.main()
