from hashlib import sha256
import json
import runpy
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
panel = runpy.run_path(str(ROOT / "scripts/ios27-panel-readback.py"))


def reply(register, data):
    lines = [" ".join(f"0x{value:02X}" for value in data[i:i + 16])
             for i in range(0, len(data), 16)]
    return f"addr:0x{register:02X} pos:0 size:{len(data)}\n" + "\n".join(lines) + "\n"


class PanelReadbackTests(unittest.TestCase):
    def setUp(self):
        self.mtp = bytes(range(34))
        self.gamma = bytes(34) + bytes(reversed(range(34)))
        self.irc = (bytes(range(28)), bytes(range(1, 29)))
        step = panel["NormalStep"]
        self.steps = [step(0, 0, 200, b"\x01\x10", self.irc),
                      step(100, 1, 214, b"\x01\x05", self.irc),
                      step(700, 1, 300, b"\x01\x01", self.irc)]
        self.sample = {
            "request_before": 99, "request_after": 99,
            "irc_mode_before": 1, "irc_mode_after": 1,
            "mtp": reply(0xC8, self.mtp), "gamma": reply(0xCA, self.gamma[34:]),
            "aor": reply(0xB1, b"\x01\x05"), "irc": reply(0x95, self.irc[1]),
        }

    def compare(self, **changes):
        return panel["compare_sample"](self.sample | changes, self.steps, self.mtp, self.gamma)

    def test_intermediate_request_uses_ceiling_step_and_current_irc_mode(self):
        self.assertEqual(self.compare().centinits, 214)
        self.assertEqual(self.compare(request_before=100, request_after=100).request, 100)
        self.assertEqual(self.compare(irc_mode_before=0, irc_mode_after=0,
                                      irc=reply(0x95, self.irc[0])).request, 100)

    def test_same_gamma_but_wrong_intermediate_aor_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "aor"):
            self.compare(aor=reply(0xB1, b"\x01\x01"))

    def test_changed_request_mode_or_unit_is_rejected(self):
        for change in ({"request_after": 100}, {"irc_mode_before": 0},
                       {"mtp": reply(0xC8, bytes(34))}):
            with self.subTest(field=next(iter(change))), self.assertRaises(ValueError):
                self.compare(**change)

    def test_wrong_register_offset_length_or_payload_is_rejected(self):
        read = self.sample["gamma"]
        for changed in (read.replace("0xCA", "0xC8"), read.replace("pos:0", "pos:1"),
                        read.replace("size:34", "size:33"), read.rstrip()[:-5],
                        read + "0x00\n", reply(0xCA, bytes(34))):
            with self.subTest(), self.assertRaises(ValueError):
                self.compare(gamma=changed)
        with self.assertRaisesRegex(ValueError, "irc"):
            self.compare(irc=reply(0x95, self.irc[0]))

    def test_out_of_range_requests_and_noninteger_states_are_rejected(self):
        for request in (-1, 701, False, 99.0):
            with self.subTest(request=request), self.assertRaises(ValueError):
                self.compare(request_before=request, request_after=request)
        for mode in (2, True, 1.0):
            with self.subTest(mode=mode), self.assertRaises(ValueError):
                self.compare(irc_mode_before=mode, irc_mode_after=mode)

    def test_calibration_hashes_bind_the_table_to_its_saved_receipt(self):
        files = {"mtp.bin": self.mtp, "standard-gamma.bin": bytes(74 * 34),
                 "nominal-inputs.json": b"{}"}
        receipt = {"status": "STANDARD_GAMMA_AND_PANEL_MTP_OBSERVED_IN_RECOVERY",
                   "source_commit": panel["REVISION"], "kernel_release": "4.14.113-g55f042627",
                   "gamma_flash_status": -1, "mtp_checksum_match": True, "hmd_excluded": True,
                   "normal_input_rows": 74, "normal_gamma_bytes": 2516, "full_luminance_rows_reconciled": 90,
                   "hashes": {name: sha256(data).hexdigest() for name, data in files.items()}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            for name, data in files.items():
                (path / name).write_bytes(data)
            (path / "receipt.private.json").write_text(json.dumps(receipt), encoding="utf-8")
            self.assertEqual(panel["calibration"](path)[:2], (self.mtp, files["standard-gamma.bin"]))
            (path / "standard-gamma.bin").write_bytes(b"\x01" + bytes(2515))
            with self.assertRaisesRegex(ValueError, "calibration hash"):
                panel["calibration"](path)

    def test_different_driver_source_is_refused_before_compilation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "dimming.c").write_bytes(b"other revision")
            with self.assertRaisesRegex(ValueError, "source hash"):
                panel["prepare_reference"](path, path)
            self.assertFalse((path / "board.inc").exists())
