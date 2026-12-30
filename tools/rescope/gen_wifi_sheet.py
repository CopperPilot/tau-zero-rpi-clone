"""Replace the CYW43438 WLBGA radio (0.4 mm pitch: needs HDI) with an AMPAK AP6212 module.

AP6212 circuit from the AMPAK spec sheet (rev 1.1: VBAT 3.0-4.8 V, VDDIO 1.7-3.6 V, LPO 32.768 kHz
400-1800 mVpp, 26 MHz crystal 16 pF +-10 ppm ESR <= 50 ohm) and AMPAK's AP6XXX reference (options 1 and 2 fitted
for AP6212): Y 26 MHz with 2 x 22 pF C0G and 22R in series on XTAL_OUT; 4.7 uH from VIN_LDO_OUT (21) to
VIN_LDO (23) with 4.7 uF; 22 uF + 100 nF on VBAT and on VDDIO; BT_RST_N must not float.

Run from the repository root with PYTHONPATH=<rea-hardware>/src.

History only: the radio sheets was redrawn by hand on 30 Dec 2026 (rea/schematic-plan.yaml). Do not run this again, it would undo the drawing.
"""
from __future__ import annotations

import re
import sys
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

from rea_hardware import schematic as S
from rea_hardware import sexpr as sx

HW = Path("hardware")
OLD = HW / "usbc_leds_wifi.kicad_sch"
NEW = HW / "wifi_ap6212.kicad_sch"
ROOTF = HW / "tau-zero-rpi-clone.kicad_sch"
ROOT_UUID = "b51f3e47-8da8-4bdc-8a25-33dc6673dfe6"
SHEET_UUID = "3f6a7d10-52c4-4b8e-9d0a-6a2f3c1e7b55"
PATH = f"/{ROOT_UUID}/{SHEET_UUID}"
PROJECT = "tau-zero-rpi-clone"
NS = uuid.UUID("9a8b7c6d-5e4f-4a3b-8c2d-1e0f9a8b7c6d")

REMOVE = ["U60", "Y2", "FB1", "FL1", "L3", "L4", "RW6", "RW7", "RW8", "R18"] + [f"CW{i}" for i in range(2, 14)]
RECREATE = ["Y3", "RW9", "RW10", "R5", "R6", "R15", "R32", "R10", "ANT1"]


def uid(*k):
    return str(uuid.uuid5(NS, "/".join(map(str, k))))


def block(s, start):
    d = 0
    for k in range(start, len(s)):
        if s[k] == "(":
            d += 1
        elif s[k] == ")":
            d -= 1
            if d == 0:
                return start, k + 1
    raise ValueError


def top_blocks(text, head):
    out = []
    for m in re.finditer(r"\n\(" + head + r"\b|\(" + head + r" ", text):
        st = m.start() + (1 if text[m.start()] == "\n" else 0)
        a, b = block(text, st)
        out.append((a, b, text[a:b]))
    return out


def on_seg(p, a, b):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if abs((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) > 1e-6:
        return False
    return min(x1, x2) - 1e-6 <= x <= max(x1, x2) + 1e-6 and min(y1, y2) - 1e-6 <= y <= max(y1, y2) + 1e-6


def remove_old(drop: set[str]) -> None:
    sheet, _ = S.load_sheet(OLD)
    text = OLD.read_text()
    kept_pins, drop_pins, power_pts = [], [], {}
    for p in sheet.parts:
        for pin in p.pins:
            if p.ref in drop:
                drop_pins.append(pin.xy)
            elif p.power:
                power_pts.setdefault(pin.xy, []).append(p.ref)
            else:
                kept_pins.append(pin.xy)
    wires = list(sheet.wires)
    # union-find over wires
    parent = list(range(len(wires)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, (a, b) in enumerate(wires):
        for j in range(i + 1, len(wires)):
            c, d = wires[j]
            if on_seg(c, a, b) or on_seg(d, a, b) or on_seg(a, c, d) or on_seg(b, c, d):
                parent[find(i)] = find(j)
    comp = {}
    for i in range(len(wires)):
        comp.setdefault(find(i), []).append(i)

    def touches(pt, idxs):
        return any(on_seg(pt, *wires[i]) for i in idxs)

    kill_wires, kill_pts = set(), set()
    for idxs in comp.values():
        has_drop = any(touches(p, idxs) for p in drop_pins)
        has_keep = any(touches(p, idxs) for p in kept_pins)
        if has_drop and not has_keep:
            kill_wires |= {wires[i] for i in idxs}
            for i in idxs:
                kill_pts |= {wires[i][0], wires[i][1]}
    # power symbols / labels sitting directly on a dropped pin (no wire)
    kill_pts |= set(drop_pins)

    def pt_dead(xy):
        return xy in kill_pts or any(on_seg(xy, a, b) for a, b in kill_wires)

    spans = []
    for a, b, blk in top_blocks(text, "symbol"):
        if blk.startswith("(symbol (lib_id"):
            ref = re.search(r'\(property "Reference" "([^"]+)"', blk).group(1)
            if ref in drop:
                spans.append((a, b))
            elif ref.startswith("#"):
                at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", blk)
                if pt_dead((round(float(at.group(1)), 3), round(float(at.group(2)), 3))):
                    spans.append((a, b))
    for kind in ("wire",):
        for a, b, blk in top_blocks(text, kind):
            m = re.search(r"\(pts \(xy ([-\d.]+) ([-\d.]+)\) \(xy ([-\d.]+) ([-\d.]+)\)", blk)
            seg = ((round(float(m.group(1)), 3), round(float(m.group(2)), 3)),
                   (round(float(m.group(3)), 3), round(float(m.group(4)), 3)))
            if seg in kill_wires or (seg[1], seg[0]) in kill_wires:
                spans.append((a, b))
    for kind in ("global_label", "label", "hierarchical_label", "junction", "no_connect"):
        for a, b, blk in top_blocks(text, kind):
            at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", blk)
            if pt_dead((round(float(at.group(1)), 3), round(float(at.group(2)), 3))):
                spans.append((a, b))
    spans = sorted(set(spans), key=lambda s: -s[0])
    for a, b in spans:
        text = text[:a] + text[b:]
    text = text.replace("U60", "UW1")  # notes that mention the radio
    OLD.write_text(text)
    print("removed blocks", len(spans), "wires", len(kill_wires))


def fields_of(netxml):
    t = ET.parse(netxml).getroot()
    out = {}
    for c in t.iter("comp"):
        f = {x.get("name"): (x.text or "") for x in c.iter("field")}
        out[c.get("ref")] = (c.findtext("value") or "", c.findtext("footprint") or "", f)
    return out


def lib_block(text, name):
    i = text.index(f'(symbol "{name}"')
    return text[slice(*block(text, i))]


def generic_symbol(name, pins_left, pins_right, desc, footprint):
    """pins_*: [(number, name, type)]; electrical ends on x = -/+ (w/2 + 5.08)."""
    w = 25.4
    rows = max(len(pins_left), len(pins_right))
    top = round(((rows - 1) * 2.54 / 2) / 2.54) * 2.54
    p = []
    for side, items in ((-1, pins_left), (1, pins_right)):
        for i, it in enumerate(items):
            if it is None:
                continue
            num, nm, typ = it
            x = side * (w / 2 + 5.08)
            hide = " (hide yes)" if typ == "no_connect" else ""
            p.append(f'(pin {typ} line (at {x} {round(top - i * 2.54, 2)} {0 if side < 0 else 180}) (length 5.08){hide} '
                     f'(name "{nm}" (effects (font (size 1.0 1.0)))) (number "{num}" (effects (font (size 0.9 0.9)))))')
    bottom = round(top - (rows - 1) * 2.54, 2)
    short = name.split(":")[-1]
    return (f'(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) '
            f'(in_pos_files yes) (duplicate_pin_numbers_are_jumpers no)\n'
            f'(property "Reference" "U" (at {-w/2} {top + 3.81} 0) (effects (font (size 1.27 1.27))))\n'
            f'(property "Value" "{short}" (at 0 {top + 3.81} 0) (effects (font (size 1.27 1.27))))\n'
            f'(property "Footprint" "{footprint}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))\n'
            f'(property "Datasheet" "" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))\n'
            f'(property "Description" "{desc}" (at 0 0 0) (hide yes) (effects (font (size 1.27 1.27))))\n'
            f'(symbol "{short}_1_1" (rectangle (start {-w/2} {top + 2.54}) (end {w/2} {bottom - 2.54}) '
            f'(stroke (width 0.254) (type default)) (fill (type background))) ' + " ".join(p) + "))"), top


AP_LEFT = [("2", "WL_BT_ANT", "bidirectional"), None, ("10", "XTAL_IN", "input"), ("11", "XTAL_OUT", "output"), None,
           ("24", "LPO", "input"), None, ("12", "WL_REG_ON", "input"), ("13", "WL_HOST_WAKE", "output"),
           ("34", "BT_RST_N", "input"), ("6", "BT_WAKE", "input"), ("7", "BT_HOST_WAKE", "output"), None,
           ("9", "VBAT", "power_in"), ("22", "VDDIO", "power_in"), ("21", "VIN_LDO_OUT", "power_out"),
           ("23", "VIN_LDO", "passive")]
AP_RIGHT = [("17", "SDIO_CLK", "input"), ("16", "SDIO_CMD", "bidirectional"), ("18", "SDIO_D0", "bidirectional"),
            ("19", "SDIO_D1", "bidirectional"), ("14", "SDIO_D2", "bidirectional"), ("15", "SDIO_D3", "bidirectional"),
            None, ("43", "UART_RXD", "input"), ("42", "UART_TXD", "output"), ("44", "UART_CTS_N", "input"),
            ("41", "UART_RTS_N", "output"), None, ("26", "PCM_CLK", "bidirectional"),
            ("28", "PCM_SYNC", "bidirectional"), ("27", "PCM_IN", "input"), ("25", "PCM_OUT", "output"), None]
AP_RIGHT += [(n, "GND", "power_in") for n in ("1", "3", "20", "31", "33", "36")]
# Unused functions are real pins. Leave an explicit no-connect on the schematic.
UNUSED = {"4": ("FM_RX", "input"), "45": ("TP1", "output"), "46": ("TP2", "output"),
          **{str(n): (f"GPIO{41 - n}", "bidirectional") for n in range(37, 41)},
          # Voice audio over PCM is not wired. The chip pulls these pins down out of reset (CYW43438 rev *O, table 20).
          "25": ("PCM_OUT", "output"), "26": ("PCM_CLK", "bidirectional"), "27": ("PCM_IN", "input"), "28": ("PCM_SYNC", "bidirectional")}
AP_RIGHT += [(n, *UNUSED.get(n, ("NC", "no_connect"))) for n in
             ("4", "5", "8", "29", "30", "32", "35", "37", "38", "39", "40", "45", "46", "47")]
AP_NET = {"2": "RF_LINE", "10": "WL_XTAL_IN", "11": "WL_XTAL_OUT", "24": "WL_LPO", "12": "WL_REG_ON",
          "13": "WL_WAKE_AP", "34": "BT_REG_ON", "6": "AP_WAKE_BT", "7": "BT_WAKE_AP", "9": "+3V3", "22": "+3V3",
          "21": "WL_BUCK_LX", "23": "WL_BUCK_OUT", "17": "WL_SDIO_CLK", "16": "WL_SDIO_CMD", "18": "WL_SDIO_D0",
          "19": "WL_SDIO_D1", "14": "WL_SDIO_D2", "15": "WL_SDIO_D3", "43": "BT_UART_RX", "42": "BT_UART_TX",
          "44": "BT_UART_CTS_N", "41": "BT_UART_RTS_N"}
GLOBAL = {"WL_REG_ON", "WL_WAKE_AP", "BT_REG_ON", "AP_WAKE_BT", "BT_WAKE_AP", "WL_SDIO_CLK", "WL_SDIO_CMD",
          "WL_SDIO_D0", "WL_SDIO_D1", "WL_SDIO_D2", "WL_SDIO_D3", "BT_UART_RX", "BT_UART_TX", "BT_UART_CTS_N",
          "BT_UART_RTS_N"}


def build_new(fields):
    old_text = (HW / "ddr3_memory.kicad_sch").read_text()
    lib_r, lib_c = lib_block(old_text, "Device:R"), lib_block(old_text, "Device:C")
    lib_gnd = lib_block(old_text, "power:GND")
    pwr_src = (HW / "power_pmic.kicad_sch").read_text()
    lib_3v3 = lib_block(pwr_src, "power:+3V3")
    # symbols for the kept parts come from the old sheet (Y3, ANT1) or are generic (R, C)
    ap_sym, ap_top = generic_symbol("tau_zero:AP6212", AP_LEFT, AP_RIGHT,
                                    "AMPAK AP6212 Wi-Fi 802.11b/g/n + BT 4.1, BCM43438, 12x12 mm",
                                    "tau_zero:AP6212_12x12_P0.90_AMPAK")
    xt_sym, _ = generic_symbol("tau_zero:X322526MQB4SI", [("1", "OSC1", "passive"), ("2", "GND", "passive")],
                               [("3", "OSC2", "passive"), ("4", "GND", "passive")], "26 MHz 16 pF +-10 ppm 3225",
                               "lcsc:CRYSTAL-SMD_4P-L3.2-W2.5-BL")
    # Y3 and ANT1 keep their own library symbols (copied from the old sheet text before removal)
    old_full = (HW / ".usbc_leds_wifi.orig").read_text()

    def lib_id_of(ref):
        for a, b, blk in top_blocks(old_full, "symbol"):
            if blk.startswith("(symbol (lib_id") and f'"Reference" "{ref}"' in blk:
                return re.match(r'\(symbol \(lib_id "([^"]+)"', blk).group(1)
        raise KeyError(ref)

    y3_id, ant_id = lib_id_of("Y3"), lib_id_of("ANT1")
    libs = [ap_sym, xt_sym, lib_r, lib_c, lib_gnd, lib_3v3, lib_block(old_full, y3_id), lib_block(old_full, ant_id)]
    l_lib = lib_block(old_full, "Device:L")
    i = l_lib.index('(property "ki_fp_filters"')
    l_lib = l_lib[:i] + l_lib[block(l_lib, i)[1]:]
    l_lib = (l_lib.replace('(symbol "Device:L"', '(symbol "tau_zero:L_Power"')
             .replace('"L_0_1"', '"L_Power_0_1"').replace('"L_1_1"', '"L_Power_1_1"'))
    libs.append(l_lib)
    # the same symbols in the project library, so ERC finds them
    tz = HW / "libs" / "tau_zero.kicad_sym"
    t = tz.read_text()
    for blk in (ap_sym, xt_sym, l_lib):
        name = re.match(r'\(symbol "([^"]+)"', blk).group(1)
        short = name.split(":", 1)[1]
        lib_form = blk.replace(f'(symbol "{name}"', f'(symbol "{short}"', 1)
        if f'(symbol "{short}"' in t:
            a, b = block(t, t.index(f'(symbol "{short}"'))
            t = t[:a] + lib_form + t[b:]
        else:
            t = t.rstrip()[:-1] + "\n" + lib_form + "\n)\n"
    tz.write_text(t)
    items = []

    def prop(k, v, x, y, hide=True, size=1.05):
        return f'(property "{k}" "{v}" (at {x} {y} 0) (effects (font (size {size} {size})){" hide" if hide else ""}))'

    used = set()
    for f in HW.glob("*.kicad_sch"):
        if f != NEW:
            used |= set(re.findall(r'"#PWR(\d+)"', f.read_text()))
    pwr_iter = iter(n for n in range(700, 3000) if str(n) not in used)

    def place(lib_id, ref, value, x, y, pins, footprint="", extra=None, rot=0):
        f = [prop("Reference", ref, x + 3.5, y - 1.3, hide=ref.startswith("#")),
             prop("Value", value, x + 3.5, y + 1.3, hide=ref.startswith("#")),
             prop("Footprint", footprint, x, y), prop("Datasheet", "", x, y), prop("Description", "", x, y)]
        for k, v in (extra or {}).items():
            if v:
                f.append(prop(k, v, x, y))
        bom = "no" if ref.startswith("#") else "yes"
        items.append(f'(symbol (lib_id "{lib_id}") (at {x} {y} {rot}) (unit 1) (body_style 1) (exclude_from_sim no) '
                     f'(in_bom {bom}) (on_board {bom}) (in_pos_files yes) (dnp no) (fields_autoplaced no) '
                     f'(uuid "{uid(ref)}")\n' + "\n".join(f) + " " +
                     " ".join(f'(pin "{p}" (uuid "{uid(ref, p)}"))' for p in pins) +
                     f' (instances (project "{PROJECT}" (path "{PATH}" (reference "{ref}") (unit 1)))))')

    def wire(a, b):
        items.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) '
                     f'(uuid "{uid("w", a, b)}"))')

    def label(net, x, y, left):
        ang, just = (180, "right") if left else (0, "left")
        if net in GLOBAL:
            items.append(f'(global_label "{net}" (shape bidirectional) (at {x} {y} {ang}) (fields_autoplaced yes) '
                         f'(effects (font (size 1.05 1.05)) (justify {just})) (uuid "{uid("gl", net, x, y)}") '
                         f'(property "Intersheetrefs" "${{INTERSHEET_REFS}}" (at {x} {y} 0) (effects (font (size 1.0 1.0)) hide)))')
        else:
            items.append(f'(label "{net}" (at {x} {y} {ang}) (fields_autoplaced yes) (effects (font (size 1.05 1.05)) '
                         f'(justify {just} bottom)) (uuid "{uid("l", net, x, y)}"))')

    def power(net, x, y):
        ref = f"#PWR{next(pwr_iter)}"
        place("power:GND" if net == "GND" else "power:+3V3", ref, net, x, y, ["1"])

    def attach(net, x, y, left):
        """stub + label/power at a pin end."""
        sx = round(x + (-2.54 if left else 2.54), 2)
        wire((x, y), (sx, y))
        if net in ("GND", "+3V3"):
            power(net, sx, y)
        else:
            label(net, sx, y, left)

    # AP6212
    ax, ay = 101.6, 127.0
    for side, items_ in ((-1, AP_LEFT), (1, AP_RIGHT)):
        for i, it in enumerate(items_):
            if it is None or it[2] == "no_connect":
                continue
            num, nm, typ = it
            ex = round(ax + side * (25.4 / 2 + 5.08), 2)
            ey = round(ay - (ap_top - i * 2.54), 2)
            if num in UNUSED:
                items.append(f'(no_connect (at {ex} {ey}) (uuid "{uid("nc", "UW1", num)}"))')
                continue
            attach("GND" if nm == "GND" else AP_NET[num], ex, ey, side < 0)
    place("tau_zero:AP6212", "UW1", "AP6212", ax, ay, [p[0] for p in AP_LEFT + AP_RIGHT if p],
          "tau_zero:AP6212_12x12_P0.90_AMPAK", {"LCSC": "C2798300", "MPN": "AP6212", "Manufacturer": "AMPAK"})

    def two_pin(lib, ref, value, x, y, n1, n2, footprint, lcsc, mpn):
        place(lib, ref, value, x, y, ["1", "2"], footprint, {"LCSC": lcsc, "MPN": mpn})
        for (px, py), net, up in (((x, round(y - 3.81, 2)), n1, True), ((x, round(y + 3.81, 2)), n2, False)):
            sy = round(py + (-2.54 if up else 2.54), 2)
            wire((px, py), (px, sy))
            if net in ("GND", "+3V3"):
                power(net, px, sy)
            else:
                label(net, px, sy, left=False)

    C0201 = "lcsc:C_0201_0603Metric"
    R0201 = "lcsc:R_Yageo_RC0201"
    x0 = 180.34
    # crystal
    place("tau_zero:X322526MQB4SI", "YW1", "26MHz", x0 + 20.32, 60.96, ["1", "2", "3", "4"],
          "lcsc:CRYSTAL-SMD_4P-L3.2-W2.5-BL", {"LCSC": "C70573", "MPN": "X322526MQB4SI"})
    xe = 25.4 / 2 + 5.08
    _, xt_top = generic_symbol("x", [("1", "a", "passive"), ("2", "b", "passive")],
                               [("3", "c", "passive"), ("4", "d", "passive")], "", "")
    for num, side, row, net in (("1", -1, 0, "WL_XTAL_IN"), ("2", -1, 1, "GND"), ("3", 1, 0, "WL_XTAL_X2"),
                                ("4", 1, 1, "GND")):
        ex = round(x0 + 20.32 + side * xe, 2)
        ey = round(60.96 - (xt_top - row * 2.54), 2)
        attach(net, ex, ey, side < 0)
    two_pin("Device:C", "CW20", "22pF", x0, 81.28, "WL_XTAL_IN", "GND", C0201, "C272881", "CC0201JRNPO9BN220")
    two_pin("Device:C", "CW21", "22pF", x0 + 10.16, 81.28, "WL_XTAL_X2", "GND", C0201, "C272881", "CC0201JRNPO9BN220")
    two_pin("Device:R", "RW20", "22R", x0 + 20.32, 81.28, "WL_XTAL_X2", "WL_XTAL_OUT", "lcsc:R_0201_0603Metric",
            "C100162", "")
    # internal buck
    two_pin("tau_zero:L_Power", "LW1", "4.7uH", x0 + 30.48, 81.28, "WL_BUCK_LX", "WL_BUCK_OUT",
            "lcsc:IND-SMD_L2.5-W2.0-B", "C2849424", "PNLS252010-4R7M")
    two_pin("Device:C", "CW22", "4.7uF", x0 + 40.64, 81.28, "WL_BUCK_OUT", "GND", "lcsc:C_Samsung_CL05_015", "C368809",
            "CL05A475KP5NRNC")
    # supplies
    for i, (ref, v, l, m, fp) in enumerate([("CW23", "22uF", "C59461", "CL10A226MQ8NRNC", "lcsc:C_0603_1608Metric"),
                                             ("CW24", "100nF", "C85923", "GRM033C71C104KE14D", "lcsc:C_Murata_GRM033_KE14"),
                                             ("CW25", "22uF", "C59461", "CL10A226MQ8NRNC", "lcsc:C_0603_1608Metric"),
                                             ("CW26", "100nF", "C85923", "GRM033C71C104KE14D", "lcsc:C_Murata_GRM033_KE14")]):
        two_pin("Device:C", ref, v, x0 + 55.88 + i * 10.16, 81.28, "+3V3", "GND", fp, l, m)
    # BT_RST_N must not float; keep existing pulls and UART pull-ups with their original references. The SDIO pull-ups are inside U1
    two_pin("Device:R", "RW21", "100k", x0 + 96.52, 81.28, "BT_REG_ON", "GND", R0201, "C106224", "RC0201FR-07100KL")

    def recreate(ref, x, y, n1, n2):
        v, fp, f = fields[ref]
        two_pin("Device:R" if ref[0] == "R" else "Device:C", ref, v, x, y, n1, n2, fp, f.get("LCSC", ""), f.get("MPN", ""))

    y1 = 116.84
    for i, (ref, n1, n2) in enumerate([("R5", "+3V3", "BT_UART_RTS_N"),
                                       ("R6", "+3V3", "BT_UART_CTS_N"), ("R15", "WL_REG_ON", "GND"),
                                       ("R32", "AP_WAKE_BT", "GND"), ("RW9", "WL_LPO_OSC", "WL_LPO"),
                                       ("RW10", "WL_LPO", "GND")]):
        recreate(ref, x0 + (i + 5) * 10.16, y1, n1, n2)
    # 32.768 kHz oscillator Y3 (+3V3 on 1 and 4, GND 2, OUT 3) and the antenna path
    v, fp, f = fields["Y3"]
    old_pins = {"1": "+3V3", "4": "+3V3", "2": "GND", "3": "WL_LPO_OSC"}
    sym_text = lib_block(old_full, y3_id)
    pins = S._lib_pins(["lib_symbols", sx.parse(sym_text)])[y3_id]
    yx, yy = x0 + 20.32, 152.4
    place(y3_id, "Y3", v, yx, yy, [p[1] for p in pins], fp, {"LCSC": f.get("LCSC", ""), "MPN": f.get("MPN", "")})
    for _, num, nm, px, py in pins:
        ex, ey = round(yx + px, 2), round(yy - py, 2)
        attach(old_pins[num], ex, ey, px < 0)
    v, fp, f = fields["R10"]
    two_pin("Device:R", "R10", v, x0 + 50.8, 152.4, "RF_LINE", "ANT_FEED", fp, f.get("LCSC", ""), f.get("MPN", ""))
    v, fp, f = fields["ANT1"]
    sym_text = lib_block(old_full, ant_id)
    pins = S._lib_pins(["lib_symbols", sx.parse(sym_text)])[ant_id]
    ax2, ay2 = x0 + 71.12, 152.4
    place(ant_id, "ANT1", v, ax2, ay2, [p[1] for p in pins], fp, {"LCSC": f.get("LCSC", ""), "MPN": f.get("MPN", "")})
    ant_nets = {"1": "ANT_FEED", "4": "ANT_FEED", "2": "GND", "3": "GND"}
    for _, num, nm, px, py in pins:
        attach(ant_nets[num], round(ax2 + px, 2), round(ay2 - py, 2), px < 0)

    def text(s, x, y, size=1.0, bold=False):
        items.append(f'(text "{s}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {size} {size}){" bold" if bold else ""}) '
                     f'(justify left top)) (uuid "{uid("t", s)}"))')

    text("Wi-Fi 802.11b/g/n + Bluetooth 4.1: AMPAK AP6212 (BCM43438)", 27.94, 24.13, 1.65, True)
    notes = ["1. Replaces the CYW43438 WLBGA-63 (0.4 mm pitch, not fan-out-able on a standard JLC process).",
             "2. AMPAK AP6212 spec rev 1.1 + AMPAK AP6XXX reference (options 1, 2): 26 MHz 16 pF +-10 ppm, 2x 22 pF C0G,",
             "   22R on XTAL_OUT; 4.7 uH VIN_LDO_OUT -> VIN_LDO with 4.7 uF; 22 uF + 100 nF on VBAT and VDDIO.",
             "3. VDDIO = 3.3 V (H616 VCC_PG). LPO: Y3 32.768 kHz, RW9/RW10 divider -> ~2.4 V nominal. Check load, jitter and delay before enable.",
             "4. RF_LINE: 50 ohm F.Cu microstrip (0.155 mm over In1 GND) to R10 (0R match placeholder) and ANT1.",
             "5. BT_RST_N = BT_REG_ON (PG19) with RW21 100k pull-down: must not float."]
    for i, s in enumerate(notes):
        text(s, 180.34, 175.26 + i * 6.35)
    head = ('(kicad_sch (version 20260306) (generator "eeschema") (generator_version "10.0") '
            f'(uuid "{uid("file")}") (paper "A3") (title_block (title "Wi-Fi/BT AP6212") (date "2026-12-19") (rev "2.0"))')
    out = head + "\n(lib_symbols " + "\n".join(libs) + ")\n" + "\n".join(items) + \
        '\n(sheet_instances (path "/" (page "7"))) (embedded_fonts no))\n'
    NEW.write_text(out)
    print("wrote", NEW, len(items), "items")


def add_sheet():
    t = ROOTF.read_text()
    if "wifi_ap6212.kicad_sch" in t:
        return
    sheet = (f'(sheet (at 581.66 66.04) (size 101.6 63.5) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
             f'(fields_autoplaced yes) (stroke (width 0.254) (type solid)) (fill (color 245 248 252 1.0)) (uuid "{SHEET_UUID}")\n'
             f'(property "Sheetname" "Wi-Fi BT AP6212" (at 581.66 64.04 0) (effects (font (size 1.2 1.2) bold) (justify left bottom)))\n'
             f'(property "Sheetfile" "wifi_ap6212.kicad_sch" (at 581.66 131.54 0) (effects (font (size 1.0 1.0)) (justify left top))) '
             f'(instances (project "{PROJECT}" (path "/{ROOT_UUID}" (page "7")))))\n')
    i = t.index("(sheet_instances")
    t = t[:i] + sheet + t[i:]
    t = t.replace('(sheet_instances (path "/" (page "1"))', f'(sheet_instances (path "/" (page "1")) (path "/{SHEET_UUID}" (page "7"))', 1)
    ROOTF.write_text(t)


def main(netxml):
    sys.exit("Stopped: this wrote the first radio sheet and is kept as history. The sheet is drawn by hand since 30 Dec 2026. "
             "A new run would undo that and take out the series resistors RW11 to RW15.")
    fields = fields_of(netxml)
    orig = HW / ".usbc_leds_wifi.orig"
    orig.write_text(OLD.read_text())
    remove_old(set(REMOVE) | set(RECREATE))
    build_new(fields)
    add_sheet()
    orig.unlink()


if __name__ == "__main__":
    main(sys.argv[1])
