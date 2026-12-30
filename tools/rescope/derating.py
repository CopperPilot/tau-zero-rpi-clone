"""Voltage, bias loss and power of every fitted capacitor and resistor, from the schematic. Checklist 02.05.

    PYTHONPATH=<rea-hardware>/src:tools python tools/rescope/derating.py [SCHEMATIC.kicad_sch]

Prints two tables for rea/reviews/02.05/derating.md. Exit code 1 while a part is over its rating or a net or an order code has no figure.
Voltages: highest values of docs/fab/electrical/TABLES.md 1d. A node without a figure of its own takes the highest supply that can reach it.
Capacitance left: makers' typical curves (tools/data/mlcc_impedance.json) with small signal, worst = pdn.WORST_C or WORST_OF on top. The curves end at 5.0 V.
Power of a resistor: an upper bound, the highest voltage of its two nets across it for good. Where that is no useful bound, SPECIAL says what happens.
"""
import argparse
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

if __package__:
    from . import pdn
else:
    import pdn

ROOT = Path(__file__).resolve().parents[2]
FIVE, OUT, V33, IO, V18, AVCC = 5.36, 5.204, 3.401, 3.399, 1.854, 1.818
VOLT = {  # last part of the net name: V
    "TYPEC1_VBUS": 5.5, "TYPEC1_CC1": 5.5, "TYPEC1_CC2": 5.5, "EF_DVDT": 5.5, "+5V": FIVE, "+5V1": OUT, "ACC_5V": OUT, "USB1_VBUS": OUT, "HDMI_5V": OUT, "HDMI_HPD": OUT,
    "+3V3": V33, "WL_LPO_VCC": V33, "+3V3_VCC_IO": IO, "SDC0_DET_N": IO, "+1V8": V18, "Net-(U1C-~{RESET})": V18, "+1V8_AVCC": AVCC, "LRADC": AVCC,
    "+0V9_VDD_CPU": 1.1, "+0V9_VDD_SYS": .99, "+1V35_VCC_DRAM": 1.401, "DDR_VREF": .7005, "WL_BUCK_OUT": 1.5,
    "PWRON": FIVE, "Net-(U2-VREF)": FIVE, "Net-(U2-RTCLDO)": V33,       # PMIC: inside its 5 V input; RTCLDO is 1.8 or 3.3 V by factory option (X p11)
    "Net-(U1C-AC_VRA1)": AVCC, "Net-(U1C-VRA1)": AVCC, "Net-(U1C-VRA2)": AVCC, "Net-(U1C-DXLDO_OUT)": V18, "DXIN": V18, "DXOUT": V18,
    "WL_XTAL_IN": V33, "WL_XTAL_X2": V33, "WL_XTAL_OUT": V33, "RF_LINE": V33, "ANT_FEED": V33, "DDR_CK_P": 1.401, "DDR_CK_N": 1.401,
    "DDR_ZQ": 1.401, "DDR_RST_N": 1.401, "Net-(U1A-SZQ)": 1.401, "Net-(U1C-REXT)": V18, "ILIM": 5.5, "EF_EN": 5.5, "EF_OVLO": 5.5,
    "Net-(U4-ILIM)": OUT, "Net-(U9-ILIM)": OUT, "Net-(U5-ILIM)": OUT, "WL_REG_ON": IO, "BT_REG_ON": IO, "AP_WAKE_BT": IO, "WL_LPO": V33, "AP_RESET_N": V18,
    "USB1_VBUS_EN": V33, "HHPD": IO, "STATUS_LED": IO, "Net-(U1B-PC5)": IO, "UART0_TX_PH0": IO, "UART0_RX_PH1": IO, "HDMI_CEC": IO, "HCEC": IO,
    "WL_SDIO_CLK": IO, "Net-(U1B-PG0)": IO, "SDC0_CLK": IO, "Net-(U1B-PF2)": IO, "Net-(U3-FB)": V33, "Net-(U8-FB)": OUT, "Net-(U3-EN)": IO, "Net-(U8-EN)": FIVE,
    **{f"{bus}_{line}": IO for bus in ("SDC0", "TF", "WL_SDIO", "UW1") for line in ("CMD", "D0", "D1", "D2", "D3")},
}
CAPS = {  # order code: rated V, dielectric, tolerance in % (or pF). Read from the makers' part numbers, see docs/fab/parts-audit.md
    "C62164": (50, "C0G", "5"), "C541209": (50, "NP0", "5"), "C541189": (50, "NP0", "0.25 pF"), "C85901": (50, "C0G", "0.25 pF"), "C285110": (50, "X7R", "10"),
    "C190183": (10, "X5R", "10"), "C326573": (6.3, "X5R", "10"), "C272854": (25, "X7R", "10"), "C170153": (10, "X5R", "20"), "C85923": (16, "X7S", "10"),
    "C76932": (6.3, "X5R", "20"), "C335103": (6.3, "X5R", "20"), "C6204143": (16, "X5R", "20"), "C307331": (50, "X7R", "10"), "C315248": (10, "X5R", "20"),
    "C15525": (6.3, "X5R", "20"), "C368809": (10, "X5R", "10"), "C59461": (6.3, "X5R", "20"), "C86295": (10, "X5R", "20"), "C96446": (25, "X5R", "20"),
    "C140782": (6.3, "X5R", "20"), "C5140319": (6.3, "X6S", "20"), "C2981729": (10, "X6S", "20"), "C2169138": (10, "X6S", "10"), "C161457": (6.3, "X6S", "20"),
    # KEMET T2004_T490 (2026-10-26) p7: at most 5.0 V recommended at any temperature. Rating above 40 C: 5.0 V by the table, by the chart a line from 10 V at 40 C to 5 V at 85 C
    "C696794": (5., "tantalum, MnO2", "20"),
    "C600583": (10, "tantalum, polymer", "20"),      # KEMET T2076_T52X-530 (2026-12-03) p7 and p24: 10 V up to 105 C. Recommended 9.0 V, p32
}
SIZE = {"RC0201": (.050, 125), "RT0201": (.050, 125), "RT0402": (.0625, 155)}      # W up to 70 C, C at which nothing is left. Yageo RC and RT sheets
SPECIAL = {  # ref: (W, what happens)
    "RS4": (.012, "charging of 20 pF at 50 MHz, C V2 f, all of it counted here"), "R33": (.012, "charging of 20 pF at 50 MHz, C V2 f, all of it counted here"),
    "RH6": (.0001, "CEC is open drain, 27 kOhm pull-ups at both ends: at most 0.26 mA"), "RW20": (.001, "in series with the 26 MHz crystal; power assumed"),
    **dict.fromkeys([f"RS1{n}" for n in range(5)] + [f"RW1{n}" for n in range(1, 6)], (.012, "charging of 20 pF at 50 MHz, C V2 f, as for a clock: a data line does at most half of it")),
}


def parts(sch):
    """{ref: (order code, MPN, value, [nets])} of the fitted parts."""
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "net.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", path, sch], check=True, capture_output=True, timeout=120)
        root = ET.parse(path).getroot()
    nets = defaultdict(set)
    for net in root.findall("./nets/net"):
        for node in net.findall("node"):
            nets[node.get("ref")].add(net.get("name").split("/")[-1])
    out = {}
    for comp in root.findall("./components/comp"):
        fields = {f.get("name"): (f.text or "").strip() for f in comp.findall("./fields/field")}
        if not any(p.get("name") == "dnp" for p in comp.findall("property")):
            out[comp.get("ref")] = (fields.get("LCSC") or fields.get("LCSC Part"), fields.get("MPN"), comp.findtext("value"), sorted(nets[comp.get("ref")]))
    names = {code: mpn for code, mpn, *_ in out.values() if code and mpn}
    return {r: (code, mpn or names.get(code), *rest) for r, (code, mpn, *rest) in out.items()}


def highest(nets):
    """The highest voltage a part between these nets can see. GND counts as 0. None without a figure."""
    known = [VOLT[n] for n in nets if n in VOLT]
    return max(known) if known else None


def ohms(text):
    number, unit = re.fullmatch(r"([\d.]+)([RkM])", text).groups()
    return float(number) * {"R": 1, "k": 1e3, "M": 1e6}[unit]


def capacitors(fitted):
    """[(refs, code, mpn, value, net, V, rated V, dielectric, tolerance, typical uF, worst uF, ok)]"""
    rows = defaultdict(list)
    for ref, (code, mpn, value, nets) in fitted.items():
        if code in CAPS or re.match(r"C[A-Z]*\d", ref) and code != "C1329438":       # CW29 is a coil, R10 a capacitor
            rows[code, mpn, value, " / ".join(n for n in nets if n != "GND")].append((ref, highest(nets)))
    out = []
    for (code, mpn, value, net), refs in rows.items():
        volt, (rated, kind, tol) = refs[0][1], CAPS.get(code, (None, "?", "?"))
        left = [pdn.Part(mpn, volt, worst).C * 1e6 if mpn in pdn.PARTS and volt is not None else None for worst in (False, True)]
        out.append((sorted(r for r, _ in refs), code, mpn, value, net, volt, rated, kind, tol, *left, volt is not None and rated is not None and volt <= rated))
    return sorted(out, key=lambda r: (r[-1], -(r[5] or 9) / (r[6] or 1)))


def resistors(fitted):
    """[(refs, code, value, V, W, rated W, C up to which that is allowed, note, ok)], most loaded first."""
    out = []
    for ref, (code, mpn, value, nets) in fitted.items():
        if not re.match(r"R[A-Z]*\d", ref) or code in CAPS:
            continue
        volt = highest(nets)
        rated, end = SIZE[mpn[:6]] if mpn and mpn[:6] in SIZE else SIZE["RC0201"]
        watt, note = SPECIAL.get(ref) or (volt ** 2 / ohms(value) if volt is not None else None, "")
        ok = watt is not None and watt <= rated
        out.append((ref, code, value, volt, watt, rated, end - (end - 70) * watt / rated if ok else None, note, ok))
    return sorted(out, key=lambda r: (r[-1], -(r[4] or 9)))


def text(value, form="{:.2f}"):
    return "-" if value is None else form.format(value)


def main(sch):
    fitted = parts(sch)
    caps, res = capacitors(fitted), resistors(fitted)
    print(f"{sum(len(r[0]) for r in caps)} capacitors, {len(res)} resistors.\n")
    print("| Capacitors | Code, MPN | Value | Net | Highest V | Rated V | Use | Type, tolerance | Left, typical / worst, uF | Result |\n" + "|---" * 10 + "|")
    for refs, code, mpn, value, net, volt, rated, kind, tol, typical, worst, ok in caps:
        use = f"{volt / rated:.0%}" if volt and rated else "-"
        left = "-" if typical is None else f"{typical:.3g} / {worst:.2g}{' (at 5.0 V)' if volt > 5 else ''}"
        tol = f"{tol} %" if tol.isdigit() else tol
        print(f"| {' '.join(refs)} | {code} {mpn} | {value} | {net} | {text(volt)} | {text(rated, '{:g}')} | {use} | {kind}, +/-{tol} | {left} | {'PASS' if ok else '**FAIL**'} |")
    print("\n| Resistor | Code | Value | Highest V | Power, mW | Rated mW at 70 C | Allowed up to, C | Note | Result |\n" + "|---" * 9 + "|")
    for ref, code, value, volt, watt, rated, limit, note, ok in res:
        print(f"| {ref} | {code} | {value} | {text(volt)} | {text(watt and watt * 1e3)} | {rated * 1e3:g} | {text(limit, '{:.0f}')} | {note} | {'PASS' if ok else '**FAIL**'} |")
    return 0 if all(r[-1] for r in [*caps, *res]) else 1


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("schematic", type=Path, nargs="?", default=ROOT / "hardware/tau-zero-rpi-clone.kicad_sch")
    sys.exit(main(cli.parse_args().schematic))
