"""Original report/object controls, never Apple code or extracted functions."""

import importlib.util
import hashlib
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spawn_probe", ROOT / "scripts/ios27-spawn-observations.py")
spawn = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(spawn)
CACHE_SPEC = importlib.util.spec_from_file_location("spawn_cache_probe", ROOT / "scripts/ios27-cache-probe.py")
cache = importlib.util.module_from_spec(CACHE_SPEC)
CACHE_SPEC.loader.exec_module(cache)


class SpawnObservationTests(unittest.TestCase):
    def object_fixture(self, words=None):
        words = spawn.CONTROL_WORDS if words is None else words
        data = bytearray(256)
        struct.pack_into("<8I", data, 0, 0xfeedfacf, 0x100000c, 0, 1, 1, 152, 0, 0)
        struct.pack_into("<II", data, 32, 0x19, 152)
        struct.pack_into("<I", data, 96, 1)
        data[104:110] = b"__text"
        data[120:126] = b"__TEXT"
        struct.pack_into("<Q", data, 144, len(words)*4)
        struct.pack_into("<I", data, 152, 192)
        struct.pack_into("<" + "I"*len(words), data, 192, *words)
        return data

    def report_fixture(self):
        functions = [{
            "symbol": symbol, "bytes": 12, "sha256": "a"*64, "vm_offset_from_image": 4096+index*12,
            "memory": [{"word": 0, "load": True, "base": 0, "register": 8, "width": 8, "offset": 0}],
            "constants": [{"word": 1, "register": 1, "width": 4, "value": 256}],
            "other_instruction_words": 1,
        } for index, symbol in enumerate(spawn.TARGETS)]
        return {
            "image_count": 1000, "mach_o_commands_sha256": "b"*64,
            "function_starts_sha256": "c"*64, "exports_sha256": "d"*64,
            "function_starts_count": 100, "function_bytes_read": len(functions)*12, "functions": functions,
            "control_flow_verified": False, "new_field_semantics_verified": False,
            "kernel_abi_modified": False, "apple_code_executed": False,
            "setter_catalog": self.catalog_fixture(),
        }

    def catalog_fixture(self):
        return {
            "selected_prefix": "_posix_spawnattr_set", "setter_count": 1,
            "function_bytes_read": 32, "leaf_patterns_verified": 1, "new_field_semantics_verified": False,
            "setters": [{"symbol": "_posix_spawnattr_set_fixture", "bytes": 32, "sha256": "e"*64,
                         "leaf_pattern_verified": True,
                         "argument_stores": [{"argument": 1, "offset": 176, "width": 1}]}],
        }

    def test_native_assembler_object_requires_exact_original_control_encodings(self):
        data = self.object_fixture()
        self.assertEqual(spawn.verify_control_object(data)["instruction_words"], len(spawn.CONTROL_WORDS))
        for change in (lambda p: p.__setitem__(192, p[192] ^ 1),
                       lambda p: struct.pack_into("<I", p, 12, 2),
                       lambda p: struct.pack_into("<I", p, 152, len(p)),
                       lambda p: struct.pack_into("<I", p, 20, 65536)):
            changed = bytearray(data)
            change(changed)
            with self.assertRaises(spawn.SpawnError):
                spawn.verify_control_object(changed)

    def test_function_report_requires_fixed_symbols_bounds_and_no_raw_export(self):
        report = self.report_fixture()
        self.assertEqual(spawn.validate_report(report), report)
        for key, value in (("image_count", 8193), ("function_bytes_read", 0),
                           ("control_flow_verified", True), ("apple_code_executed", True),
                           ("raw_code", "OWNER_FIXTURE_DO_NOT_EXPORT")):
            with self.subTest(key=key), self.assertRaises(spawn.SpawnError):
                spawn.validate_report({**report, key: value})
        for key, value in (("symbol", "_unselected_symbol"), ("bytes", 4097), ("memory", []),
                           ("other_instruction_words", 0), ("disassembly", "never-export")):
            changed = json.loads(json.dumps(report))
            changed["functions"][0][key] = value
            with self.subTest(key=key), self.assertRaises(spawn.SpawnError):
                spawn.validate_report(changed)

    def test_operand_report_rejects_bad_registers_widths_indices_and_raw_fields(self):
        for key, value in (("base", 32), ("load", 1), ("width", 16), ("word", 3),
                           ("offset", 1 << 32), ("raw_word", 0xf9400008)):
            report = self.report_fixture()
            report["functions"][0]["memory"][0][key] = value
            with self.subTest(key=key), self.assertRaises(spawn.SpawnError):
                spawn.validate_report(report)

    def test_leaf_assembler_control_uses_the_complete_eight_word_pattern(self):
        data = self.object_fixture(spawn.LEAF_CONTROL_WORDS)
        report = spawn.verify_control_object(data, spawn.LEAF_CONTROL_WORDS)
        self.assertEqual(report["instruction_words"], 8)
        self.assertIs(report["executed"], False)
        with self.assertRaises(spawn.SpawnError):
            spawn.verify_control_object(data)

    def test_security_control_requires_the_exact_measured_text_digest(self):
        words = tuple(range(15))
        data = self.object_fixture(words)
        observed = spawn.inspect_security_control_object(data)
        self.assertFalse(observed["actual_wrapper_text_identical"])
        self.assertIs(observed["executed"], False)
        self.assertIs(observed["modern_kernel_policy_bits_verified"], False)
        digest = hashlib.sha256(struct.pack("<15I", *words)).hexdigest()
        with patch.object(spawn, "SECURITY_WRAPPER_SHA256", digest):
            self.assertTrue(spawn.inspect_security_control_object(data)["actual_wrapper_text_identical"])
        data[192] ^= 1
        with patch.object(spawn, "SECURITY_WRAPPER_SHA256", digest):
            self.assertFalse(spawn.inspect_security_control_object(data)["actual_wrapper_text_identical"])

    def test_setter_catalog_refuses_unselected_symbols_and_unproved_store_claims(self):
        self.assertEqual(spawn.validate_catalog(self.catalog_fixture()), self.catalog_fixture())
        unclassified = self.catalog_fixture()
        unclassified["leaf_patterns_verified"] = 0
        unclassified["setters"][0].update(leaf_pattern_verified=False, argument_stores=[])
        self.assertEqual(spawn.validate_catalog(unclassified), unclassified)
        for key, value in (("setter_count", 97), ("function_bytes_read", (128 << 10)+1),
                           ("new_field_semantics_verified", True), ("selected_prefix", "_any_symbol")):
            with self.subTest(key=key), self.assertRaises(spawn.SpawnError):
                spawn.validate_catalog({**self.catalog_fixture(), key: value})
        for key, value in (("symbol", "_unselected_symbol"), ("leaf_pattern_verified", False),
                           ("bytes", 28), ("raw_code", "private-fixture")):
            report = self.catalog_fixture()
            report["setters"][0][key] = value
            with self.subTest(key=key), self.assertRaises(spawn.SpawnError):
                spawn.validate_catalog(report)

    def test_go_and_python_fixed_symbol_contracts_match(self):
        source = (ROOT / "scripts/cache-spawn-probe.go").read_text()
        for symbol in spawn.TARGETS:
            self.assertEqual(source.count('"' + symbol + '"'), 1)

    def test_spawn_mode_requires_both_verified_family_and_fixed_function_metadata(self):
        family = json.loads((ROOT / "docs/evidence/2026-12-02-ios27-cache-family-native-03.json").read_text())["family"]
        report = {
            "status": "READ_ONLY_CACHE_PREFIX_READ", "phase": "cache_prefix", "binary_or_key_exported": False,
            "full_cache_read": False, "range_requests": 120, "fetched_bytes": 64 << 20,
            "image_format": "naked_apfs", "path_variant": 0, "family": family, "spawn": self.report_fixture(),
            "prefix": {"file_bytes": 802816, "prefix_bytes": 65536, "prefix_sha256": "a"*64},
        }
        self.assertEqual(cache.validate_helper_report(report, spawn=True), report)
        with self.assertRaises(cache.input_probe.build.ProbeError):
            cache.validate_helper_report(report, family=True)
        for key in ("spawn", "family"):
            changed = dict(report)
            del changed[key]
            with self.assertRaises(cache.input_probe.build.ProbeError):
                cache.validate_helper_report(changed, spawn=True)

    def test_failed_spawn_diagnostics_remain_bounded_numeric_observations(self):
        report = {"status": "FAILED", "phase": "spawn_function_metadata", "error": "spawn_export_missing",
                  "binary_or_key_exported": False, "full_cache_read": False,
                  "spawn_observation": {"image_count": 1000, "target_index": 3, "exports_bytes": 2048}}
        self.assertEqual(cache.validate_helper_report(report, spawn=True)["status"], "FAILED")
        observed = {**report["spawn_observation"], "setter_export_count": 96, "setter_index": 95, "setter_bytes_read": 128 << 10}
        self.assertEqual(cache.validate_helper_report({**report, "spawn_observation": observed}, spawn=True)["status"], "FAILED")
        for key, value in (("target_index", 7), ("image_count", True), ("raw_bytes", "private-fixture")):
            with self.assertRaises(cache.input_probe.build.ProbeError):
                cache.validate_helper_report({**report, "spawn_observation": {**report["spawn_observation"], key: value}}, spawn=True)

    def test_spawn_wrong_host_stops_before_control_or_download(self):
        with patch.object(cache.input_probe.build.host, "collect", return_value={"metadata_checks_passed": False}), \
                patch.object(cache, "run_command") as command, patch.object(cache, "fetch_systemos_prefix") as prefix:
            self.assertEqual(cache.collect(ROOT / "out/refused-spawn-fixture", spawn=True)["status"], "FAILED")
        command.assert_not_called()
        prefix.assert_not_called()

    def test_spawn_workflow_is_separate_manual_public_and_has_no_binary_upload(self):
        prefix = json.loads((ROOT / ".github/workflows/ios27-cache-probe.yml").read_text())
        actual = json.loads((ROOT / ".github/workflows/ios27-spawn-probe.yml").read_text())
        expected = json.loads(json.dumps(prefix))
        expected["name"] = "Read-only iOS 27 spawn-function observations"
        expected["jobs"]["inspect"]["steps"][2] = {
            "name": "Inspect only fixed spawn functions after assembler and family checks",
            "run": "python3 scripts/ios27-cache-probe.py --output out/ios27-spawn-01 --spawn",
            "timeout-minutes": 12,
        }
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
