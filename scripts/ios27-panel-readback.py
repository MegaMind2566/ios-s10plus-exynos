"""Compare saved recovery register replies with this S10+'s normal dimming table (offline)."""
import argparse
from bisect import bisect_left
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import tempfile
from typing import NamedTuple


REVISION = "55f042627bb7030c93550faafa117674d32b21d1"
PINS = {
    "dimming.c": "409833d4560f78479a8c6395aa1037094183f36cd92ea4513dd5f525b3c6868d",
    "dimming.h": "6714615fc5ae4bf110f3e17d67662bef3609daadf24c8b18ee804e68ec704261",
    "panel_bl.c": "ec24ccbb7f473125252c81b7f72a721c23e86aa699940648ce4d59a58366e478",
    "panel_bl.h": "bcb0282ed568f9e1ab46465d7022c6a4cd4a1abea939304035385356aec727da",
    "panel_irc.c": "3a999461d58aba55218c178f73a25d95664d49d3dbf22b69a149e929373850c3",
    "panel_irc.h": "cc78eebbfe3242648b26366db69375ac292eb647a85c324859f4722904337190",
    "s6e3ha9/s6e3ha9.h": "cacd8f6d10a86498fd6b30db0f34de00eda68b66c98fdc39e1ea90ff9a9e95b3",
    "s6e3ha9/s6e3ha9.c": "d14025df90dae39c58b809acc1575a581211cdf78bb98fcfdbae2d0bc02cfb57",
    "s6e3ha9/s6e3ha9_dimming.h": "bcf7e14ca7d9f39c7741ad7e5c924ad20165d39f2ae028814afa0e7e31efac89",
    "s6e3ha9/s6e3ha9_beyond_irc.h": "54e5468578f4561b95f2ed00f9f57f6b51bf5d7f1604b9ca1cfc6964e8029798",
    "s6e3ha9/s6e3ha9_beyond2_a3_s0_panel.h": "f11cb9c841220dda01afb45328a20c9a1bdf70fa2e76d0ea4cab2c14b6bfd558",
    "s6e3ha9/s6e3ha9_beyond2_a3_s0_panel_dimming.h": "f4c988f57bad47e786732ad2a20a93a86bd61f9b10a9af13ac37eb3b20226c10",
}


class NormalStep(NamedTuple):
    request: int
    row: int
    centinits: int
    aor: bytes
    irc: tuple[bytes, bytes]


def bounded(path, limit):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{path.name}: size")
    return data


def read_register(text, register, size):
    if not isinstance(text, str) or not 0 < len(text) <= 256:
        raise ValueError("register reply size")
    header, *lines = text.splitlines()
    if header != f"addr:0x{register:02X} pos:0 size:{size}":
        raise ValueError("register reply header")
    octets = " ".join(lines).split(" ")
    if len(octets) != size or any(not re.fullmatch(r"0x[0-9A-F]{2}", item) for item in octets):
        raise ValueError("register reply payload")
    return bytes(int(item, 16) for item in octets)


def compare_sample(sample, steps, mtp, gamma):
    request = sample["request_before"]
    mode = sample["irc_mode_before"]
    for name in ("request", "irc_mode"):
        before, after = sample[name + "_before"], sample[name + "_after"]
        if type(before) is not int or type(after) is not int or before != after:
            raise ValueError("unstable or invalid " + name)
    if not 0 <= request <= steps[-1].request or mode not in (0, 1):
        raise ValueError("outside normal request or IRC mode")
    step = steps[bisect_left([s.request for s in steps], request)]
    start = step.row * 34
    expected = (("mtp", 0xC8, mtp), ("gamma", 0xCA, gamma[start:start + 34]),
                ("aor", 0xB1, step.aor), ("irc", 0x95, step.irc[mode]))
    for name, register, value in expected:
        if read_register(sample[name], register, len(value)) != value:
            raise ValueError(name + " register mismatch")
    return step


def calibration(directory):
    receipt = json.loads(bounded(directory / "receipt.private.json", 8192))
    expected = {"status": "STANDARD_GAMMA_AND_PANEL_MTP_OBSERVED_IN_RECOVERY",
                "source_commit": REVISION, "kernel_release": "4.14.113-g55f042627",
                "gamma_flash_status": -1, "mtp_checksum_match": True,
                "normal_input_rows": 74, "full_luminance_rows_reconciled": 90,
                "normal_gamma_bytes": 2516, "hmd_excluded": True}
    if any(type(receipt.get(k)) is not type(v) or receipt[k] != v for k, v in expected.items()):
        raise ValueError("recovery calibration receipt")
    payloads = []
    for name, limit in (("mtp.bin", 34), ("standard-gamma.bin", 2516), ("nominal-inputs.json", 4096)):
        data = bounded(directory / name, limit)
        if sha256(data).hexdigest() != receipt["hashes"][name]:
            raise ValueError("calibration hash: " + name)
        payloads.append(data)
    mtp, gamma, nominal = payloads
    if len(mtp) != 34 or len(gamma) != 2516:
        raise ValueError("incomplete calibration")
    return mtp, gamma, json.loads(nominal)


def between(source, first, end):
    start = source.index(first)
    return source[start:source.index(end, start + len(first))]


def prepare_reference(source_root, work):
    sources = {}
    for name, digest in PINS.items():
        data = bounded(source_root / name, 1 << 20)
        if sha256(data).hexdigest() != digest:
            raise ValueError("source hash: " + name)
        sources[Path(name).name] = data.decode("utf-8")
    (work / "dimming.h").write_text(sources["dimming.h"], encoding="utf-8")
    arithmetic = sources["dimming.c"]
    board = sources["s6e3ha9_beyond2_a3_s0_panel_dimming.h"]
    commands = sources["s6e3ha9_beyond2_a3_s0_panel.h"]
    regs = sources["s6e3ha9.h"]
    backlight = sources["panel_bl.c"]
    # The host provides just the panel_bl_device fields used by these
    # calculations. The arithmetic and the board data come from the driver.
    parts = [
        '#include "dimming.h"\n#define likely(x) (x)\n#define panel_err pr_err',
        between(arithmetic, "s64 disp_pow(", "s64 disp_round("),
        between(arithmetic, "s64 disp_div64(", "#ifdef DIMMING_CALC_PRECISE"),
        between(arithmetic, "s64 interpolation(", "int gamma_table_add_offset"),
        between(sources["panel_bl.h"], "#ifdef CONFIG_PANEL_BACKLIGHT_PAC_3_0", "struct panel_bl_wq {"),
        "struct panel_bl_device { struct panel_bl_properties props; "
        "struct panel_bl_sub_dev subdev[MAX_PANEL_BL_SUBDEV]; };",
        "int get_actual_brightness(struct panel_bl_device *, int);",
        between(backlight, "#ifdef DEBUG_PAC\nstatic void print_tbl", "static void panel_bl_update_acl_state"),
        between(sources["panel_irc.h"], "#define SCALEUP_4", "#endif /* __PANEL_IRC_H__"),
        sources["panel_irc.c"].split('#include "panel_drv.h"', 1)[1],
        between(backlight, "int aor_interpolation(", "//void g_tracing_mark_write"),
        between(sources["s6e3ha9.c"], "static int generate_brt_step_table(", "#ifdef CONFIG_SUPPORT_DIM_FLASH"),
        between(sources["s6e3ha9_dimming.h"], "#define S6E3HA9_NR_TP", "static struct tp"),
        between(regs, "#define S6E3HA9_IRC_VALUE_LEN", "#define S6E3HA9_ADDR_OFS"),
        between(regs, "#define S6E3HA9_IRC_REG", "#define S6E3HA9_IRC_OFS"),
        between(sources["s6e3ha9_beyond_irc.h"], "#define S6E3HA9_IRC_DYNAMIC_OFS", "#endif"),
        between(commands, "static u8 beyond2_a3_s0_irc_mode_table", "static u8 beyond2_a3_s0_irc_table"),
        between(commands, "static u8 BEYOND2_A3_S0_IRC_ON[]", "#ifdef"),
        between(board, "static u8 beyond2_a3_s0_dimming_aor_table", "static u8 beyond2_a3_s0_dimming_vint_table"),
        between(board, "static u8 beyond2_a3_s0_dimming_irc_table", "static struct maptbl"),
        between(board, "static unsigned int beyond2_a3_s0_brt_to_step_tbl", "static struct panel_dimming_info"),
    ]
    notices = [text[:text.index("*/") + 2] for text in sources.values()]
    (work / "board.inc").write_text("\n".join(notices + parts), encoding="utf-8")


def reference(source_root):
    entry = Path(__file__).with_name("ios27-panel-reference.c")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        prepare_reference(source_root, work)
        (work / entry.name).write_bytes(entry.read_bytes())
        subprocess.run(["cl", "/nologo", "/std:c11", "/O1", "/Zi", "/fsanitize=address",
                        "/DCONFIG_PANEL_AID_DIMMING=1", "/DCONFIG_PANEL_BACKLIGHT_PAC_3_0=1",
                        entry.name, "/Fe:steps.exe", "/link", "/INCREMENTAL:NO"],
                       cwd=work, check=True, timeout=60)
        run = subprocess.run([work / "steps.exe"], cwd=work, capture_output=True, check=True, timeout=20)
    pattern = rb"(\d+) (\d+) (\d+) ([0-9A-F]{4}) ([0-9A-F]{56}) ([0-9A-F]{56})"
    steps = []
    for line in run.stdout.splitlines():
        match = re.fullmatch(pattern, line)
        if not match:
            raise ValueError("unexpected reference output")
        request, row, centinits, aor, irc0, irc1 = match.groups()
        steps.append(NormalStep(int(request), int(row), int(centinits), bytes.fromhex(aor.decode()),
                                (bytes.fromhex(irc0.decode()), bytes.fromhex(irc1.decode()))))
    if run.stderr or len(steps) != 512 or steps[0].request != 0 or steps[-1].request != 25500:
        raise ValueError("incomplete normal reference")
    return steps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--panel-source", type=Path, required=True, help="directory containing panel_bl.c")
    parser.add_argument("--calibration", type=Path, required=True, help="private TWRP normal gamma capture")
    parser.add_argument("--sample", type=Path, help="private JSON with saved read_mtp replies and bracketed state")
    args = parser.parse_args()
    mtp, gamma, nominal = calibration(args.calibration)
    steps = reference(args.panel_source)
    anchors = {step.row: step for step in steps}
    if (list(anchors) != list(range(74)) or
            [step.request for step in anchors.values()] != nominal["brightness_request"] or
            [step.centinits for step in anchors.values()] != [n * 100 for n in nominal["nominal_luminance"]]):
        raise ValueError("normal reference disagrees with recovery luminance rows")
    if args.sample is None:
        print("Host reference: 25,501 requests, 512 normal steps, 74 gamma rows; no register sample compared.")
        return
    sample = json.loads(bounded(args.sample, 4096))
    step = compare_sample(sample, steps, mtp, gamma)
    print(f"Saved MTP/gamma/AOR/IRC match: PAC request {step.request}, row {step.row}, "
          f"nominal {step.centinits // 100}.{step.centinits % 100:02d} nits.")


if __name__ == "__main__":
    main()
