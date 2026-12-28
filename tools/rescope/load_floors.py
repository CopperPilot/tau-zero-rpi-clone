"""Hold every load on a 5 V net to its own sourced minimum at its own pin.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/load_floors.py

The minimums are in section "load_floors" of rea/critical-limits.json. The nets come from the schematic. A pin on one of these nets
that the section does not list fails, and so does a row without a source. The voltages are the lowest that tools/rescope/five_volt.py
gives before the copper of the board. Section dc_drop of rea/critical.json then holds the copper of a layout to what is left at each pin.
"""
import json
from pathlib import Path
import re

from rea_hardware.gates import loadline

if __package__:
    from . import five_volt
else:
    import five_volt

ROOT = Path(__file__).resolve().parents[2]
USBC = "/Dual USB-C Power and Data, Status LEDs/"
TYPEC1, USB1 = USBC + "TYPEC1_VBUS", USBC + "USB1_VBUS"
HDMI = "/Mini-HDMI, MicroSD Slot, 40-Pin GPIO & 24-Pin FPC/HDMI_5V"
PLUG_V = 4.845    # the supply requirement: lowest voltage at the TYPEC1 plug
SHARED_A = .05    # FPC and header together while TYPEC2 takes 0.5 A
CAPACITOR = re.compile(r"C[A-Z]?\d+\.\d")  # judged by voltage rating and bias, not by a lowest voltage


def table():
    return json.loads((ROOT / "rea/critical-limits.json").read_text())["load_floors"]["values"]


def supply():
    return json.loads((ROOT / "rea/critical-limits.json").read_text())["supply"]["values"]


def full_load():
    """Every load at its peak and the shared 5 V budget in use, from the lowest allowed source."""
    return five_volt.solve(PLUG_V, SHARED_A)


def voltages():
    """{net: (lowest, highest or None)} without board copper. +5V also covers the required cases of the load line, from a 5 V source."""
    low, _, high = five_volt.output()
    row, s = full_load(), supply()
    model = loadline.Supply(**{**s, "external_A": five_volt.u8_input(4.5, five_volt.PLANNING), "bus_floor_V": 1.})
    rail = min([row["rail_V"]] + [loadline.solve(model, c)["bus_V"] for c in model.cases if c.role == "required"])
    return {TYPEC1: (PLUG_V - row["input_A"] * five_volt.CONTACT_OHM, None), "+5V": (rail, None), "+5V1": (low, high),
            USB1: (low - five_volt.USB_A * five_volt.SWITCH_OHM, high), HDMI: (low - five_volt.HDMI_A * five_volt.SWITCH_OHM, high)}


def problems(net, tab, volts):
    """[(pin, message)]. ``net`` is {pin: net} of the schematic."""
    out, loads, idle = [], tab["loads"], tab["not_loads"]
    for name in sorted({n for n in net.values() if re.search(r"5V|VBUS", n) and not re.search(r"_EN$|^unconnected-", n)} - volts.keys()):
        out.append((name, "5 V net with no voltage in load_floors.py"))
    for pin, name in sorted(net.items()):
        if name not in volts or CAPACITOR.fullmatch(pin):
            continue
        row = loads.get(pin)
        if row is None:
            if not idle.get(pin, "").strip():
                out.append((pin, f"on {name}, no sourced minimum and no reason why it is not a load"))
        elif not row.get("source", "").strip() or not isinstance(row.get("min_V"), (int, float)):
            out.append((pin, f"on {name}, no sourced minimum"))
        else:
            low, high = volts[name]
            if low <= row["min_V"]:
                out.append((pin, f"{low:.3f} V on {name} is not above, but at or below its minimum of {row['min_V']} V"))
            if "max_V" in row and (high is None or high > row["max_V"]):
                out.append((pin, f"{high} V on {name} is above its maximum of {row['max_V']} V"))
    for pin in sorted(loads.keys() | idle.keys()):
        if net.get(pin) not in volts:
            out.append((pin, f"listed, but on {net.get(pin)}, not on a 5 V net"))
    start = five_volt.enable()[0][1]
    if loads.get("U8.10", {}).get("min_V", start) < start:
        out.append(("U8.10", f"minimum below {start:.3f} V, where the enable divider R52/R53 surely starts U8"))
    return out


def rail_floor(net, tab=None):
    """Lowest +5V at U6 for the load line of the pipeline: the strictest load that really is on +5V, plus the copper to it.

    The 4.75 V of USB 2.0 belongs to TYPEC2. It comes back here by itself if that port is ever put on +5V again."""
    floors = [r["min_V"] for p, r in (tab or table())["loads"].items() if net.get(p) == "+5V"]
    return round(max(floors) + five_volt.EFUSE_MIN_A * five_volt.TO_PMIC_OHM, 3)


if __name__ == "__main__":
    from make_critical import STEM, Design
    design, tab, volts = Design(ROOT / f"hardware/{STEM}.kicad_sch").net, table(), voltages()
    for pin, row in tab["loads"].items():
        low = volts[design[pin]][0]
        print(f"{pin:12} {low:.3f} V lowest, {row['min_V']} V needed, {1000 * (low - row['min_V']):.0f} mV left for copper. {row['source']}")
    print(f"Load line floor on +5V: {rail_floor(design)} V")
    bad = problems(design, tab, volts)
    for pin, message in bad:
        print(f"FAIL {pin}: {message}")
    raise SystemExit(bool(bad))
