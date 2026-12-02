"""Original report/object controls, never Apple code or extracted functions."""

import importlib.util
import json
from pathlib import Path
import struct
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spawn_probe", ROOT / "scripts/ios27-spawn-observations.py")
spawn = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(spawn)


class SpawnObservationTests(unittest.TestCase):
    def object_fixture(self):
        data = bytearray(256)
        struct.pack_into("<8I", data, 0, 0xfeedfacf, 0x100000c, 0, 1, 1, 152, 0, 0)
        struct.pack_into("<II", data, 32, 0x19, 152)
        struct.pack_into("<I", data, 96, 1)
        data[104:110] = b"__text"
        data[120:126] = b"__TEXT"
        struct.pack_into("<Q", data, 144, len(spawn.CONTROL_WORDS)*4)
        struct.pack_into("<I", data, 152, 192)
        struct.pack_into("<" + "I"*len(spawn.CONTROL_WORDS), data, 192, *spawn.CONTROL_WORDS)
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

    def test_go_and_python_fixed_symbol_contracts_match(self):
        source = (ROOT / "scripts/cache-spawn-probe.go").read_text()
        for symbol in spawn.TARGETS:
            self.assertEqual(source.count('"' + symbol + '"'), 1)


if __name__ == "__main__":
    unittest.main()
