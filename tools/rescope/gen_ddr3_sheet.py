"""Write hardware/ddr3_memory.kicad_sch (option B, DDR3L x16) and its library symbols.

Run from the repository root:  python3 tools/rescope/gen_ddr3_sheet.py

History only: ddr3_memory.kicad_sch was redrawn by hand on 30 Dec 2026 (rea/schematic-plan.yaml). Do not run this again, it would undo the drawing.
"""
from __future__ import annotations

import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ddr3_map as M  # noqa: E402

HW = Path("hardware")
ROOT_UUID = "b51f3e47-8da8-4bdc-8a25-33dc6673dfe6"
SHEET_UUID = "f2a8d6e4-3db5-49b3-a57a-919493e9f47c"
PATH = f"/{ROOT_UUID}/{SHEET_UUID}"
PROJECT = "tau-zero-rpi-clone"
RAIL = "+1V35_VCC_DRAM"
NS = uuid.UUID("6d1f3c2e-0b7a-4f53-9a4e-2f1b8c7d6e5a")


def uid(*key) -> str:
    return str(uuid.uuid5(NS, "/".join(map(str, key))))


def block(s: str, start: int) -> str:
    d = 0
    for k in range(start, len(s)):
        if s[k] == "(":
            d += 1
        elif s[k] == ")":
            d -= 1
            if d == 0:
                return s[start:k + 1]
    raise ValueError("unbalanced")


def lib_block(text: str, name: str) -> str:
    i = text.index(f'(symbol "{name}"')
    return block(text, i)


# ---------------------------------------------------------------- DRAM symbol
SYM = "K4B4G1646E-BYMA"
PIN_LEN = 5.08
BODY_W = 20.32


def dram_pins() -> list[tuple[str, str, str, float, float, int]]:
    """(number, name, type, x, y, angle) with the electrical end at (x, y)."""
    left = []  # data, then VDD/VDDQ
    for ball in ["E3", "F7", "F2", "F8", "H3", "H8", "G2", "H7", "F3", "G3", "E7",
                 "D7", "C3", "C8", "C2", "A7", "A2", "B8", "A3", "C7", "B7", "D3"]:
        name, _ = M.DRAM_SIGNALS[ball]
        left.append((ball, name, "input" if name in ("DMU", "DML") else "bidirectional"))
    left.append(None)
    left += [(b, "VDD", "power_in") for b in M.VDD]
    left += [(b, "VDDQ", "power_in") for b in M.VDDQ]
    right = []
    for ball in ["N3", "P7", "P3", "N2", "P8", "P2", "R8", "R2", "T8", "R3", "L7", "R7", "N7", "T3", "T7", "M7",
                 "M2", "N8", "M3", "J3", "K3", "L3", "L2", "K1", "K9", "J7", "K7", "T2"]:
        name, _ = M.DRAM_SIGNALS[ball]
        right.append((ball, name, "passive" if ball == "M7" else "input"))
    right.append(None)
    right += [("L8", "ZQ", "passive"), ("H1", "VREFDQ", "passive"), ("M8", "VREFCA", "passive")]
    right += [(b, "NC", "no_connect") for b in M.DRAM_NC]
    right.append(None)
    right += [(b, "VSS", "power_in") for b in M.VSS]
    right += [(b, "VSSQ", "power_in") for b in M.VSSQ]
    rows = max(len(left), len(right))
    top = (rows - 1) * 2.54 / 2
    top = round(top / 2.54) * 2.54
    out = []
    for side, items in ((-1, left), (1, right)):
        for i, it in enumerate(items):
            if it is None:
                continue
            y = round(top - i * 2.54, 2)
            x = side * (BODY_W / 2 + PIN_LEN)
            out.append((it[0], it[1], it[2], x, y, 0 if side < 0 else 180))
    return out, top, rows


def dram_symbol(prefix: str) -> str:
    pins, top, rows = dram_pins()
    bottom = round(top - (rows - 1) * 2.54, 2)
    name = f"{prefix}{SYM}"
    p = []
    for num, nm, typ, x, y, ang in pins:
        hide = " (hide yes)" if typ == "no_connect" else ""
        p.append(f'(pin {typ} line (at {x} {y} {ang}) (length {PIN_LEN}){hide} (name "{nm}" (effects (font (size 1.0 1.0)))) '
                 f'(number "{num}" (effects (font (size 0.9 0.9)))))')
    props = (
        f'(property "Reference" "U" (at {-BODY_W/2} {top + 3.81} 0) (effects (font (size 1.27 1.27))))\n'
        f'(property "Value" "{SYM}" (at {BODY_W/2 - 10} {top + 3.81} 0) (effects (font (size 1.27 1.27))))\n'
        f'(property "Footprint" "lcsc:TFBGA-96_L13.0-W7.5-R16-C6-P0.80-TL" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))\n'
        f'(property "Datasheet" "https://www.lcsc.com/product-detail/C2940213.html" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))\n'
        f'(property "Description" "DDR3L 4Gb x16 (256M x 16), 96-ball FBGA, JEDEC x16 ball map" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))\n'
    )
    body = (f'(symbol "{SYM}_1_1" (rectangle (start {-BODY_W/2} {top + 2.54}) (end {BODY_W/2} {bottom - 2.54}) '
            f'(stroke (width 0.254) (type default)) (fill (type background))) ' + " ".join(p) + ")")
    return (f'(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) '
            f'(in_pos_files yes) (duplicate_pin_numbers_are_jumpers no)\n{props}{body})')


# ---------------------------------------------------------------- sheet
def main() -> None:
    src = HW / "lpddr4_memory.kicad_sch"
    if not src.exists():
        src = HW / "ddr3_memory.kicad_sch"
    old = src.read_text()
    libs_old = old[old.index("(lib_symbols"):]
    lib_r = lib_block(libs_old, "Device:R")
    lib_c = lib_block(libs_old, "Device:C")
    lib_gnd = lib_block(libs_old, "power:GND")
    rail_name = "tau_zero:+1V1_VCC_DRAM" if '"tau_zero:+1V1_VCC_DRAM"' in libs_old else f"tau_zero:{RAIL}"
    lib_rail = lib_block(libs_old, rail_name).replace("+1V1_VCC_DRAM", RAIL)

    # library files: tau_zero gets the DRAM symbol and the 1.35 V rail
    tz = HW / "libs" / "tau_zero.kicad_sym"
    t = tz.read_text()
    for nm, blk in ((SYM, dram_symbol("")), (RAIL, lib_rail.replace(f'"tau_zero:{RAIL}"', f'"{RAIL}"'))):
        if f'(symbol "{nm}"' in t:
            t = t.replace(block(t, t.index(f'(symbol "{nm}"')), blk)
        else:
            t = t.rstrip()
            assert t.endswith(")")
            t = t[:-1] + "\n" + blk + "\n)\n"
    tz.write_text(t)

    used = set()
    for f in HW.glob("*.kicad_sch"):
        if f.name in ("lpddr4_memory.kicad_sch", "ddr3_memory.kicad_sch"):
            continue
        used |= set(re.findall(r'"#PWR(\d+)"', f.read_text()))
    pwr_n = [n for n in range(500, 2000) if str(n) not in used]

    items: list[str] = []

    def prop(k, v, x, y, hide=True, size=1.05):
        h = " hide" if hide else ""
        return f'(property "{k}" "{v}" (at {x} {y} 0) (effects (font (size {size} {size})){h}))'

    def place(lib_id, ref, value, x, y, rot=0, fields=None, pins=(), footprint=""):
        key = ref
        f = [prop("Reference", ref, x + 3.5, y - 1.3, hide=ref.startswith("#")),
             prop("Value", value, x + 3.5, y + 1.3, hide=ref.startswith("#")),
             prop("Footprint", footprint, x, y), prop("Datasheet", "", x, y), prop("Description", "", x, y)]
        for k, v in (fields or {}).items():
            f.append(prop(k, v, x, y))
        pin_s = " ".join(f'(pin "{p}" (uuid "{uid(key, "pin", p)}"))' for p in pins)
        items.append(
            f'(symbol (lib_id "{lib_id}") (at {x} {y} {rot}) (unit 1) (body_style 1) (exclude_from_sim no) (in_bom '
            f'{"no" if ref.startswith("#") else "yes"}) (on_board {"no" if ref.startswith("#") else "yes"}) (in_pos_files yes) (dnp no) '
            f'(fields_autoplaced no) (uuid "{uid(key)}")\n' + "\n".join(f) +
            f' {pin_s} (instances (project "{PROJECT}" (path "{PATH}" (reference "{ref}") (unit 1)))))')

    def wire(a, b):
        items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) '
                     f'(uuid "{uid("w", a, b)}"))')

    def glabel(name, x, y, left):
        ang, just = (180, "right") if left else (0, "left")
        items.append(f'(global_label "{name}" (shape bidirectional) (at {x} {y} {ang}) (fields_autoplaced yes) '
                     f'(effects (font (size 1.05 1.05)) (justify {just})) (uuid "{uid("gl", name, x, y)}") '
                     f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x} {y} 0) (effects (font (size 1.0 1.0)) hide)))')

    def text(s, x, y, size=1.0, bold=False):
        b = " bold" if bold else ""
        items.append(f'(text "{s}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {size} {size}){b}) '
                     f'(justify left top)) (uuid "{uid("t", s, x, y)}"))')

    pwr_iter = iter(pwr_n)

    def power(kind, x, y):
        ref = f"#PWR{next(pwr_iter)}"
        lib = "power:GND" if kind == "GND" else f"tau_zero:{RAIL}"
        place(lib, ref, kind if kind == "GND" else RAIL, x, y, rot=0, pins=("1",))

    # DRAM
    ux, uy = 120.65, 160.02
    pins, _, _ = dram_pins()
    place(f"tau_zero:{SYM}", "UD1", SYM, ux, uy,
          fields={"MPN": SYM, "LCSC": "C2940213", "Manufacturer": "Samsung",
                  "Alternate": "MT41K512M16VRP-107 IT:P (C2831669), 1 GB, M7 = A15, requires qualification"},
          pins=[p[0] for p in pins], footprint="lcsc:TFBGA-96_L13.0-W7.5-R16-C6-P0.80-TL")
    for num, nm, typ, px, py, ang in pins:
        ex, ey = round(ux + px, 2), round(uy - py, 2)
        left = px < 0
        if typ == "no_connect":
            continue
        if typ == "power_in":
            sx = round(ex + (-5.08 if left else 5.08), 2)
            wire((ex, ey), (sx, ey))
            power("GND" if nm.startswith("VSS") else RAIL, sx, ey)
            continue
        net = M.DRAM_SIGNALS[num][1]
        sx = round(ex + (-2.54 if left else 2.54), 2)
        wire((ex, ey), (sx, ey))
        glabel(net, sx, ey, left)

    # passives
    def passive(kind, ref, value, lcsc, mpn, footprint, x, y, n1, n2):
        lib = "Device:R" if kind == "R" else "Device:C"
        place(lib, ref, value, x, y, fields={"MPN": mpn, "LCSC": lcsc}, pins=("1", "2"), footprint=footprint)
        top, bot = (x, round(y - 3.81, 2)), (x, round(y + 3.81, 2))
        for (px, py), net, up in ((top, n1, True), (bot, n2, False)):
            sy = round(py + (-2.54 if up else 2.54), 2)
            wire((px, py), (px, sy))
            if net in ("GND", RAIL):
                power(net, px, sy)
            else:
                glabel(net, px, sy, left=False)

    caps = [("10uF", "C15525", "CL05A106MQ5NUNC", "lcsc:C_0402_1005Metric_C15525")] + \
           [("1uF", "C170153", "CL03A105MP3NSNC", "lcsc:C_0201_0603Metric")] * 4 + \
           [("100nF", "C85923", "GRM033C71C104KE14D", "lcsc:C_Murata_GRM033_KE14")] * 8
    x0, y0 = 220.98, 101.6
    for i, (v, l, m, fp) in enumerate(caps):
        passive("C", f"CD{i + 1}", v, l, m, fp, round(x0 + i * 10.16, 2), y0, RAIL, "GND")
    n = len(caps)
    y1 = 147.32
    passive("R", "RD1", "240R", "C155745", "RC0201FR-07240RL", "lcsc:R_Yageo_RC0201", 220.98, y1, "DDR_ZQ", "GND")
    passive("R", "RD2", "1k", "C138165", "RC0201FR-071KL", "lcsc:R_Yageo_RC0201", 236.22, y1, RAIL, "DDR_VREF")
    passive("R", "RD3", "1k", "C138165", "RC0201FR-071KL", "lcsc:R_Yageo_RC0201", 251.46, y1, "DDR_VREF", "GND")
    passive("C", f"CD{n + 1}", "100nF", "C85923", "GRM033C71C104KE14D", "lcsc:C_Murata_GRM033_KE14", 266.7, y1, "DDR_VREF", "GND")
    passive("C", f"CD{n + 2}", "100nF", "C85923", "GRM033C71C104KE14D", "lcsc:C_Murata_GRM033_KE14", 281.94, y1, "DDR_VREF", "GND")
    passive("R", "RD4", "100R", "C77623", "RC0201FR-07100RL", "lcsc:R_Yageo_RC0201", 297.18, y1, "DDR_CK_P", "DDR_CK_N")
    passive("C", f"CD{n + 3}", "2.2pF", "C85901", "GRM0335C1H2R2CA01D", "lcsc:C_0201_0603Metric", 327.66, y1,
            "DDR_CK_P", "DDR_CK_N")
    passive("R", "RD6", "10k", "C106225", "RC0201FR-0710KL", "lcsc:R_Yageo_RC0201", 312.42, y1, "DDR_RST_N", "GND")

    text("512MB DDR3L x16 SDRAM (option B)", 27.94, 24.13, 1.65, True)
    notes = [
        "1. H616 DDR3 command/address remap copied from two working H616 DDR3 boards (Kononenko-K H616_DDR3, YuzukiChameleon).",
        "   Bytes: DRAM lower byte (DQL, DQSL, DML) on H616 byte 1; upper byte (DQU, DQSU, DMU) on H616 byte 0.",
        "2. Rail +1V35_VCC_DRAM = AXP313A DCDC3, set to 1.36 V by U-Boot SPL (CONFIG_AXP_DCDC3_VOLT) before DRAM init.",
        "3. RD1 240R 1% ZQ. RD2/RD3 1k 1% divider -> DDR_VREF (VREFCA + VREFDQ), CD14/CD15 at each VREF ball.",
        "4. RD4 100R across CK at the DRAM; CD16 2.2 pF across CK next to U1 (H616 hardware design guide v1.0, DRAM",
        "   section: fly-by, 2.2 pF at the SoC end, 100R at the far DRAM). No VTT termination: single point-to-point rank.",
        "5. CD1-CD13 VDD/VDDQ decoupling: 10uF + 4x 1uF + 8x 100nF, placed under UD1 on the bottom side.",
        "6. RD6 10k holds DDR_RST_N low while the rails ramp and until the controller drives it (JEDEC power-up).",
        "7. M7 has no internal connection on Samsung 4 Gb. DDR_A15 is reserved for a separately qualified 8 Gb part.",
    ]
    for i, s in enumerate(notes):
        text(s, 220.98, 175.26 + i * 6.35)

    libs = "(lib_symbols " + "\n".join([dram_symbol("tau_zero:"), lib_r, lib_c, lib_gnd, lib_rail]) + ")"
    head = ('(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") '
            '(uuid "24683b21-1f8e-4e97-9498-5fb06c7a5f6b") (paper "A2") (title_block (title "512MB DDR3L x16 SDRAM") '
            '(date "2026-12-19") (rev "2.0"))')
    out = head + "\n" + libs + "\n" + "\n".join(items) + "\n(sheet_instances (path \"/\" (page \"5\"))) (embedded_fonts no))\n"
    (HW / "ddr3_memory.kicad_sch").write_text(out)
    print("wrote ddr3_memory.kicad_sch with", len(items), "items")


if __name__ == "__main__":
    M.check()
    main()
