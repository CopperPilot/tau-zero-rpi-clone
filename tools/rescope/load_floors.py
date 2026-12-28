"""Hold every load on a 5 V net to its own sourced minimum at its own pin.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/load_floors.py

The minimums are in section "load_floors" of rea/critical-limits.json. The nets come from the schematic. A pin on one of these nets
that the section does not list fails, and so does a row without a source. The voltages are the lowest that tools/rescope/five_volt.py
gives before the copper of the board. The voltage of a port is that of the net at the input of its switch, less the loss in the switch. Section dc_drop of rea/critical.json then holds the copper of a layout to what is left at each pin.
"""
import json
from math import isclose
from pathlib import Path
import re

from rea_hardware.gates import loadline, protection
from rea_hardware.gates.sourcing import parse_value

if __package__:
    from . import five_volt
else:
    import five_volt

ROOT = Path(__file__).resolve().parents[2]
USBC = "/Dual USB-C Power and Data, Status LEDs/"
TYPEC1, USB1 = USBC + "TYPEC1_VBUS", USBC + "USB1_VBUS"
HDMI = "/Mini-HDMI, MicroSD Slot, 40-Pin GPIO & 24-Pin FPC/HDMI_5V"
PLUG_V = 4.845    # the supply requirement: lowest voltage at the TYPEC1 plug
ACC = "ACC_5V"    # the 5 V pins of J1 and DP40, behind U9
SWITCHES = {"U4": five_volt.USB_A, "U5": five_volt.HDMI_A, "U9": five_volt.ACC_A}  # largest load of each port switch, B1 in and B2 out
# The net each of these pins belongs on. A pin on another 5 V net can have voltage enough and still miss its switch or its regulator.
WIRING = {**{f"{ref}.B1": "+5V1" for ref in SWITCHES}, "U9.A1": "+5V1", "U4.B2": USB1, "U5.B2": HDMI, "U9.B2": ACC, "U8.10": "+5V", "U8.6": "+5V1",
          "TYPEC2.A4B9": USB1, "TYPEC2.B4A9": USB1, "HDMI1.18": HDMI, **dict.fromkeys(("J1.1", "J1.12", "J1.23", "C52.1", "DP40.2", "DP40.4", "C3.1", "CC4.1"), ACC)}
CONTACTS_A = {"U9": 1.2}  # J1: three contacts of 0.4 A. The two header pins are not weaker


def table():
    return json.loads((ROOT / "rea/critical-limits.json").read_text())["load_floors"]["values"]


def supply():
    return json.loads((ROOT / "rea/critical-limits.json").read_text())["supply"]["values"]


def full_load():
    """The most that the lowest eFuse limit lets through, from the lowest allowed source. The accessory budget stays just under it."""
    amps = five_volt.EFUSE_MIN_A
    return dict(input_A=amps, rail_V=PLUG_V - amps * (five_volt.EFUSE_OHM + five_volt.PATH_OHM))


def voltages(net):
    """{net: (lowest, highest or None)} without board copper, for the nets ``net`` {pin: net} of the schematic.
    +5V also covers the required cases of the load line, from a 5 V source."""
    low, _, high = five_volt.output()
    row, s = full_load(), supply()
    model = loadline.Supply(**{**s, "external_A": five_volt.u8_input(4.5, five_volt.PLANNING), "bus_floor_V": 1.})
    rail = min([row["rail_V"]] + [loadline.solve(model, c)["bus_V"] for c in model.cases if c.role == "required"])
    out = {TYPEC1: (PLUG_V - row["input_A"] * five_volt.CONTACT_OHM, None), "+5V": (rail, None)}
    if net.get("U8.6") == "+5V1" and net.get("U8.10") == "+5V":
        out["+5V1"] = (low, high)
    for ref, amps in SWITCHES.items():
        feed, port = (net.get(f"{ref}.{pin}") for pin in ("B1", "B2"))
        if feed in out and port not in out:
            out[port] = (out[feed][0] - amps * five_volt.SWITCH_OHM, out[feed][1])
    return out


def problems(net, tab, volts, capacitors):
    """[(pin, message)]. ``net`` is {pin: net} of the schematic. ``capacitors`` are judged by rating and bias, not by a lowest voltage."""
    out, loads, idle = [], tab["loads"], tab["not_loads"]
    for name in sorted({n for n in net.values() if re.search(r"5V|VBUS", n) and not re.search(r"_EN$|^unconnected-", n)} - volts.keys()):
        out.append((name, "5 V net with no voltage in load_floors.py"))
    for pin, name in WIRING.items():
        if net.get(pin) != name:
            out.append((pin, f"on {net.get(pin)}, belongs on {name}"))
    for pin, name in sorted(net.items()):
        if name not in volts or pin.split(".")[0] in capacitors:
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


def switch_faults(net, code, value, guard):
    """[(pin or part, message)] for each port switch: its part, its limit resistor, its enable, its ground, its open FLT, its capacitors, a part around
    it, and its limit against its load. A part code stands for its value and rating, so a 6.3 V capacitor at the input fails here.
    ``net`` {pin: net}, ``code`` and ``value`` {ref: text} come from the schematic, ``guard`` is rea/protection-6l.json."""
    out = []
    pins = lambda name: {p for p, n in net.items() if n == name}  # noqa: E731
    for ref, load in SWITCHES.items():
        if ref not in guard["switches"]:
            out.append((ref, "not in the protection profile"))
            continue
        sw = protection.Switch.model_validate(guard["switches"][ref])
        r, limit = sw.resistor, sw.limits()
        for part, want in ((ref, sw.lcsc), (r.ref, r.lcsc)):
            if code.get(part) != want:
                out.append((part, f"{code.get(part)} fitted, expected {want}"))
        if not isclose(parse_value(value.get(r.ref, ""), "R") or 0, r.ohm):
            out.append((r.ref, f"{value.get(r.ref)} fitted, expected {r.ohm:g} ohm"))
        if net.get(r.outside) != "GND":
            out.append((r.ref, f"{r.outside} is on {net.get(r.outside)}, not on ground"))
        if pins(net.get(sw.ilim)) != {sw.ilim, r.junction}:
            out.append((sw.ilim, f"only {r.junction} may be on this net, not {sorted(pins(net.get(sw.ilim)))}"))
        for pin, name in sw.control.items():
            if net.get(pin) != name:
                out.append((pin, f"enable on {net.get(pin)}, expected {name}"))
            if name.startswith("unconnected-") or len(pins(name)) < 2:
                out.append((pin, "enable is open"))
        for pin in sw.unused:
            if len(pins(net.get(pin))) != 1:
                out.append((pin, f"on {net.get(pin)}, must be open"))
        colds = [cap.cold for cap in sw.local.values()]
        for pin in [sw.ground, *colds]:
            if net.get(pin) != "GND":
                out.append((pin, f"on {net.get(pin)}, not on ground"))
        for pin, cap in sw.local.items():
            part = cap.hot.split(".")[0]
            if net.get(cap.hot) != net.get(pin):
                out.append((cap.hot, f"on {net.get(cap.hot)}, expected {net.get(pin)}"))
            if code.get(part) != cap.lcsc:
                out.append((part, f"{code.get(part)} fitted, expected {cap.lcsc}"))
        for part in sorted({p.split(".")[0] for p in pins(net.get(sw.vin))} & {p.split(".")[0] for p in pins(net.get(sw.vout))} - {ref}):
            out.append((part, f"leads around {ref}, from {net.get(sw.vin)} to {net.get(sw.vout)}"))
        if limit["min_A"] <= load:
            out.append((ref, f"lowest limit {limit['min_A']:.3f} A is at or below its load of {load:.3f} A"))
        if ref in CONTACTS_A:
            if limit["max_A"] >= CONTACTS_A[ref]:
                out.append((ref, f"highest limit {limit['max_A']:.3f} A is not under, but at or above {CONTACTS_A[ref]} A of the contacts"))
            if sw.ceiling_A != CONTACTS_A[ref]:
                out.append((ref, f"ceiling_A is {sw.ceiling_A}, the contacts take {CONTACTS_A[ref]} A"))
    return out


def rail_floor(net, tab=None):
    """Lowest +5V at U6 for the load line of the pipeline. The higher one of two: the strictest load on +5V, directly or behind a switch, plus
    the copper to it, and the voltage below which the whole board with the accessory budget takes more than the lowest eFuse limit.

    The 4.75 V of USB 2.0 belongs to TYPEC2. It comes back here if that port or the input of its switch U4 is on +5V again."""
    loss = {"+5V": 0.} | {net.get(f"{ref}.B2"): amps * five_volt.SWITCH_OHM for ref, amps in SWITCHES.items() if net.get(f"{ref}.B1") == "+5V"}
    floors = [r["min_V"] + loss[net[p]] for p, r in (tab or table())["loads"].items() if net.get(p) in loss]
    pins = round(max(floors) + five_volt.EFUSE_MIN_A * five_volt.TO_PMIC_OHM, 3)
    return max(pins, five_volt.rail_need_V(five_volt.budget_W(PLUG_V)))


if __name__ == "__main__":
    from make_critical import STEM, Design
    sch, tab = Design(ROOT / f"hardware/{STEM}.kicad_sch"), table()
    design = sch.net
    volts = voltages(design)
    for pin, row in tab["loads"].items():
        low = volts.get(design.get(pin), (0,))[0]
        print(f"{pin:12} {low:.3f} V lowest, {row['min_V']} V needed, {1000 * (low - row['min_V']):.0f} mV left for copper. {row['source']}")
    print(f"Load line floor on +5V: {rail_floor(design)} V")
    bad = problems(design, tab, volts, sch.capacitors)
    bad += switch_faults(design, sch.code, sch.value, json.loads((ROOT / "rea/protection-6l.json").read_text()))
    for pin, message in bad:
        print(f"FAIL {pin}: {message}")
    raise SystemExit(bool(bad))
