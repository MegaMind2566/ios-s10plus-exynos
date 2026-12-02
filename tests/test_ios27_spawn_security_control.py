"""Original native-control orchestration fixtures, never Apple instructions."""

import importlib.util
import json
from pathlib import Path
import tempfile
import struct
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("security_control", ROOT / "scripts/ios27-spawn-security-control.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class SecurityControlTests(unittest.TestCase):
    def test_wrong_host_and_existing_output_stop_before_compilation(self):
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as directory:
            for host_ok, output in ((False, Path(directory) / "new"), (True, Path(directory))):
                with patch.object(probe.cache.input_probe.build.host, "collect",
                                  return_value={"metadata_checks_passed": host_ok}), \
                        patch.object(probe.cache, "run_command") as command:
                    self.assertEqual(probe.collect(output)["status"], "FAILED")
                command.assert_not_called()

    def test_nonidentical_control_remains_failed_with_only_hash_observations(self):
        data = bytearray(256)
        struct.pack_into("<8I", data, 0, 0xfeedfacf, 0x100000c, 0, 1, 1, 152, 0, 0)
        struct.pack_into("<II", data, 32, 0x19, 152)
        struct.pack_into("<I", data, 96, 1)
        data[104:110], data[120:126] = b"__text", b"__TEXT"
        struct.pack_into("<Q", data, 144, 60)
        struct.pack_into("<I", data, 152, 192)
        struct.pack_into("<15I", data, 192, *range(15))
        with tempfile.TemporaryDirectory(dir=ROOT / "out") as directory:
            output = Path(directory) / "control"
            def compile_original_fixture(*args, **kwargs):
                (output / "security-control.o").write_bytes(data)
            with patch.object(probe.cache.input_probe.build.host, "collect",
                              return_value={"metadata_checks_passed": True}), \
                    patch.object(probe.cache, "run_command", side_effect=compile_original_fixture):
                report = probe.collect(output)
            self.assertEqual(report["status"], "FAILED")
            self.assertEqual(report["error"], "security_control_not_byte_identical")
            self.assertIs(report["control"]["actual_wrapper_text_identical"], False)
            self.assertIs(report["control"]["executed"], False)
            self.assertEqual(json.loads((output / "report.json").read_text()), report)

    def test_workflow_is_separate_manual_public_and_has_no_code_export(self):
        expected = json.loads((ROOT / ".github/workflows/ios27-cache-probe.yml").read_text())
        expected["name"] = "Read-only spawn security-wrapper equivalence control"
        expected["jobs"]["inspect"]["steps"][2] = {
            "name": "Compile original control and compare text hashes without execution",
            "run": "python3 scripts/ios27-spawn-security-control.py --output out/ios27-security-control-01",
            "timeout-minutes": 2,
        }
        actual = json.loads((ROOT / ".github/workflows/ios27-spawn-security-control.yml").read_text())
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
