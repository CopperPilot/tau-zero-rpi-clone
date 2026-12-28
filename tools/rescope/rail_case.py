"""Solve +5V with the whole board and its accessory budget at 4.845, 5.0 and 5.1 V at the TYPEC1 plug.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/rail_case.py [board.kicad_pcb]

The loads take constant power, so less voltage takes more current. The floor of each plug voltage is the +5V at which the input current reaches
the lowest limit of the eFuse U6 (tools/rescope/five_volt.py). Each case has exactly that current in the copper of the layout, plug to U6 to
every load and back through GND. If every pin then has at least the voltage it has at the floor, the board takes less than the limit.
The budget is solved on the 5 V pins, through U8, and on the 3.3 V pins, through U3.
"""
import argparse
import json
from pathlib import Path

from rea_hardware import routing
from rea_hardware.gates import GateResult, dc_drop

if __package__:
    from . import five_volt as fv, j1_case, load_floors, make_critical
else:
    import five_volt as fv
    import j1_case
    import load_floors
    import make_critical

ROOT, BOARD, verdict = make_critical.ROOT, j1_case.BOARD, j1_case.verdict
PLUGS = (load_floors.PLUG_V, 5., 5.1)
FIXED_OHM = fv.CONTACT_OHM + fv.EFUSE_OHM
VBUS = load_floors.TYPEC1


def allowances():
    """{plug: budget, floor of +5V at U6, and the copper it leaves from the plug to U8 and to the PMIC, GND return included}."""
    out = {}
    for plug in PLUGS:
        watts = fv.budget_W(plug)
        floor = fv.rail_need_V(watts)
        row = out[plug] = dict(budget_W=watts, floor_V=floor)
        for name, ohm in (("U8", fv.TO_U8_OHM), ("PMIC", fv.TO_PMIC_OHM)):
            row[f"{name}_mV"] = round(1000 * (plug - floor + fv.EFUSE_MIN_A * (ohm - FIXED_OHM)), 2)
            row[f"{name}_mohm"] = round(row[f"{name}_mV"] / fv.EFUSE_MIN_A, 2)
    return out


def case(design, guard, feedback, plug, row, pins_3V3):
    """The load case of the pipeline with the accessories of this budget, and with the input currents of U2, U3, U8 and U10 at the floor."""
    watts, floor = row["budget_W"], row["floor_V"]
    amps = fv.rail_input_A(floor, watts)
    at_u8, at_pmic = floor - amps * fv.TO_U8_OHM, floor - amps * fv.TO_PMIC_OHM
    acc = 0. if pins_3V3 else fv.acc_5V_A(plug)
    usb = 0. if pins_3V3 else max(0., watts / fv.accessory_W(1.) - acc)
    name = f"{plug} V, budget on {'3.3' if pins_3V3 else '5'} V pins"
    base = make_critical.dc_drop(design, j1_case.loads(guard, usb, acc, 0.), feedback, case_name=name, reserve_V=0.)
    old, = base["cases"]
    five, ground = old["currents_A"]["+5V"], dict(old["currents_A"]["GND"])
    board = {p: a for p, a in five.items() if p.startswith(("U2.", "U3.", "U10."))}
    new = {p: a / sum(board.values()) * fv.BOARD_W / at_pmic for p, a in board.items()}
    high = fv.high_under_load()  # counted for the 3.3 V pins too, where it is not needed, so that every case has the full limit
    new["U8.10"] = fv.u8_input(at_u8, fv.PLANNING, high, fv.BLEEDER_A)
    new["U3.4" if pins_3V3 else "U8.10"] += watts * high / fv.output()[1] / at_pmic
    for pin, cold in (("U2.", "U2.21"), ("U3.", "U3.2"), ("U8.", "U8.8"), ("U10.", "U10.3")):
        ground[cold] -= sum(a for p, a in new.items() if p.startswith(pin)) - sum(a for p, a in five.items() if p.startswith(pin))
    if pins_3V3:  # J1 pin 9 carries 0.4 A at most, the header has the rest
        out = watts / fv.accessory_W(pins_3V3=1.)
        ground["J1.2"] = ground.get("J1.2", 0.) - min(.4, out)
        ground["DP40.6"] = ground.get("DP40.6", 0.) - max(0., out - .4)
        ground["U3.2"] += out
    total = sum(new.values())
    ground["TYPEC1.A1B12"] = total
    currents = {VBUS: {"TYPEC1.A4B9": -total, "U6.5": total}, "+5V": {"U6.6": -total, **new}, "GND": ground}
    if any(abs(sum(rail.values())) > 1e-9 for rail in currents.values()):
        raise ValueError(f"Unbalanced load case {name}")
    returns = {"U2": "U2.21", "U3": "U3.2", "U8": "U8.8", "U10": "U10.3"}
    budgets = [dict(name=pin, available_mV=round(row["U8_mV" if pin == "U8.10" else "PMIC_mV"] + 1000 * total * FIXED_OHM, 6),
                    fixed_mV=1000 * total * FIXED_OHM,
                    path={VBUS: ["TYPEC1.A4B9", "U6.5"], "+5V": ["U6.6", pin], "GND": [returns[pin.split(".")[0]], "TYPEC1.A1B12"]}) for pin in new]
    return {n: base["rails"][n] for n in currents}, {**old, "currents_A": currents, "budgets": budgets}


def current_profile():
    design = make_critical.Design(ROOT / f"hardware/{make_critical.STEM}.kicad_sch")
    guard = json.loads((ROOT / "rea/protection-6l.json").read_text())
    feedback = json.loads((ROOT / "rea/critical.json").read_text())["feedback"]
    rows = [case(design, guard, feedback, plug, row, pins) for plug, row in allowances().items() for pins in (False, True)]
    return dc_drop.Profile(rails=rows[0][0], cases=[c for _, c in rows])


def check(board, cfg):
    result = GateResult("board.rail_case", "electrical", "+5V against the lowest eFuse limit")
    dc_drop.check(board, cfg, result)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    for plug, r in allowances().items():
        print(f"plug {plug} V: budget {r['budget_W']} W, +5V at least {r['floor_V']} V. Copper from the plug and back at {fv.EFUSE_MIN_A} A: "
              f"{r['U8_mV']} mV ({r['U8_mohm']} mOhm) to U8, {r['PMIC_mV']} mV ({r['PMIC_mohm']} mOhm) to U2, U3 and U10")
    cfg = current_profile()
    found = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), cfg)
    for name, report in found.metrics["dc_drop"].items():
        for pin, row in report["budgets"].items():
            print(f"{name:28} {pin:6} {row['margin_mV']:7.1f} mV left, copper {sum(row['path_mV'].values()):.1f}")
    for f in found.findings:
        print(f"{f.severity.upper()} {f.where}: {f.message}")
    raise SystemExit(verdict(found, cfg))
