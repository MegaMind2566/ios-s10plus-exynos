"""Original SDK-header fixtures; never proprietary installed headers."""

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spawn_headers", ROOT / "scripts/ios27-spawn-headers.py")
probe = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe)


class SpawnHeaderMetadataTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "out/spawn-header-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_only_selected_metadata_is_returned_not_header_text(self):
        path = self.root / probe.HEADER_CANDIDATES[0]
        path.parent.mkdir(parents=True)
        path.write_text("""/* OWNER_FIXTURE_DO_NOT_EXPORT */
typedef uint32_t posix_spawn_task_security_policy_t;
uint32_t psa_task_security_policy;
uint8_t psa_use_sanitizers;
int posix_spawnattr_set_task_security_policy_np(void);
enum { POSIX_SPAWN_TASK_SECURITY_FIXTURE = 0x10000,
       POSIX_SPAWN_TASK_SECURITY_EXPRESSION = (1U << 20) };
""")
        result = probe.inventory(self.root)
        present = [entry for entry in result if entry["present"]]
        self.assertEqual(len(present), 1)
        self.assertEqual(present[0]["field_width_bytes"], {"psa_task_security_policy": 4, "psa_use_sanitizers": 1})
        self.assertEqual(present[0]["literal_policy_constants"], {"POSIX_SPAWN_TASK_SECURITY_FIXTURE": 65536})
        self.assertTrue(present[0]["token_presence"]["posix_spawnattr_set_task_security_policy_np"])
        self.assertNotIn("OWNER_FIXTURE_DO_NOT_EXPORT", json.dumps(result))
        self.assertNotIn("typedef", json.dumps(result))

    def test_oversized_and_outside_resolved_headers_refuse(self):
        path = self.root / probe.HEADER_CANDIDATES[0]
        path.parent.mkdir(parents=True)
        path.write_bytes(b"x"*((128 << 10)+1))
        with self.assertRaises(probe.sdk.kdk.InspectionError):
            probe.inventory(self.root)
        path.write_text("original fixture")
        original_resolve = Path.resolve
        def resolve(value, *args, **kwargs):
            return self.root.parent / "outside" if value == path else original_resolve(value, *args, **kwargs)
        with patch.object(Path, "resolve", resolve), self.assertRaises(probe.sdk.kdk.InspectionError):
            probe.inventory(self.root)

    def test_wrong_host_does_not_inspect_sdk_or_run_commands(self):
        with patch.object(probe.sdk.host, "collect", return_value={"metadata_checks_passed": False}), \
                patch.object(probe.sdk.kdk, "run") as command, patch.object(probe, "inventory") as inventory:
            self.assertEqual(probe.collect()["status"], "FAILED")
        command.assert_not_called()
        inventory.assert_not_called()

    def test_constants_are_bounded_literals_not_expressions_or_octal_guesses(self):
        path = self.root / probe.HEADER_CANDIDATES[0]
        path.parent.mkdir(parents=True)
        path.write_text("#define POSIX_SPAWN_TASK_SECURITY_OCTAL 010\n"
                        "#define POSIX_SPAWN_TASK_SECURITY_EXPRESSION 1U << 20\n")
        self.assertEqual(probe.inventory(self.root)[0]["literal_policy_constants"], {})
        path.write_text("#define POSIX_SPAWN_TASK_SECURITY_FIXTURE 1\n"
                        "#define POSIX_SPAWN_TASK_SECURITY_FIXTURE 2\n")
        with self.assertRaises(probe.sdk.kdk.InspectionError):
            probe.inventory(self.root)
        path.write_text("".join(f"#define POSIX_SPAWN_TASK_SECURITY_FLAG_{index} {index}\n" for index in range(65)))
        with self.assertRaises(probe.sdk.kdk.InspectionError):
            probe.inventory(self.root)

    def test_workflow_is_manual_public_standard_runner_metadata_only(self):
        expected = json.loads((ROOT / ".github/workflows/ios27-cache-probe.yml").read_text())
        expected["name"] = "Read-only installed SDK spawn-header metadata"
        expected["jobs"]["inspect"]["steps"][2] = {
            "name": "Inspect only fixed installed SDK header candidates",
            "run": "python3 scripts/ios27-spawn-headers.py",
            "timeout-minutes": 2,
        }
        actual = json.loads((ROOT / ".github/workflows/ios27-spawn-headers.yml").read_text())
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
