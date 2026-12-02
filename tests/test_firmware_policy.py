"""Original fixtures for omitting Windows-only firmware applications."""

import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "firmware_policy", ROOT / "scripts/firmware-policy.py"
)
policy = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(policy)
DSC = (
    "# original notice\n[Components]\n  Keep/Driver.inf\n"
    "  SiliciumPkg/Applications/UFPLoader/UFPLoader.inf\n"
)
EXTRA = (
    "# original notice\n  INF Keep/Driver.inf\n"
    "  INF SiliciumPkg/Applications/UFPLoader/UFPLoader.inf\n"
    "  INF SiliciumPkg/Applications/UFP/ufpdevicefw.inf\n"
)


class FirmwarePolicyTests(unittest.TestCase):
    def test_windows_apps_are_omitted_from_build_and_firmware_volume(self):
        dsc, extra = policy.kernel_only_firmware_policy(DSC, EXTRA)
        self.assertIn("# original notice", dsc)
        self.assertIn("# original notice", extra)
        self.assertIn("  Keep/Driver.inf\n", dsc)
        self.assertIn("  INF Keep/Driver.inf\n", extra)
        self.assertNotIn("  SiliciumPkg/Applications/UFPLoader/UFPLoader.inf\n", dsc)
        self.assertNotIn("  INF SiliciumPkg/Applications/UFPLoader/UFPLoader.inf\n", extra)
        self.assertNotIn("  INF SiliciumPkg/Applications/UFP/ufpdevicefw.inf\n", extra)

    def test_missing_duplicate_and_already_profiled_inputs_refuse(self):
        for dsc, extra in (
            (DSC.replace("UFPLoader.inf", "Changed.inf"), EXTRA),
            (DSC + DSC, EXTRA),
            (DSC, EXTRA + EXTRA),
            (DSC, EXTRA.replace("ufpdevicefw.inf", "Changed.inf")),
            policy.kernel_only_firmware_policy(DSC, EXTRA),
        ):
            with self.assertRaisesRegex(ValueError, "windows_app_anchor_mismatch"):
                policy.kernel_only_firmware_policy(dsc, extra)


if __name__ == "__main__":
    unittest.main()
