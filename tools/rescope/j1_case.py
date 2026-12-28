"""Solve the DC drop with J1 at its largest load and TYPEC2 at what the accessory budget leaves, and with the whole budget on the 5 V pins of DP40.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/j1_case.py [board.kicad_pcb]

The case in rea/critical.json has 0.5 A on TYPEC2 and next to nothing on J1. The protection gate wants the full load of every port in
every case of that file, and both at once are over the budget. So these cases are solved here, with the mesh of the same gate.
Every row on a 5 V net is judged. J1 has no reserve here: its rows hold the calculated loss in U9 and in the copper.
"""
import argparse
import copy
import json
from pathlib import Path

from rea_hardware import routing
from rea_hardware.gates import GateResult, dc_drop

if __package__:
    from . import five_volt, load_floors, make_critical
else:
    import five_volt
    import load_floors
    import make_critical

ROOT = make_critical.ROOT
BOARD = ROOT / f"hardware/{make_critical.STEM}.kicad_pcb"
NAME = "J1 at its largest load"
HEADER = "DP40 at its largest load"


def loads(guard, usb, j1):
    """The protection profile with these port loads."""
    guard = copy.deepcopy(guard)
    paths = guard["paths"]
    paths["USB host 500 mA"]["loads_A"]["TYPEC2.A4B9"] = usb
    flex = paths["J1 beside TYPEC2"]["loads_A"]
    flex.update(dict.fromkeys(flex, j1 / len(flex)))
    return guard


def profile(design, guard, feedback):
    """dc_drop.Profile of both cases, with the rows on 5 V nets and the nets on their paths."""
    five, cases = load_floors.voltages(design.net), []
    for name, usb, j1, header in ((NAME, five_volt.usb_beside_j1_A(), five_volt.J1_A, 0.), (HEADER, 0., 0., five_volt.DP40_A)):
        row = make_critical.dc_drop(design, loads(guard, usb, j1), feedback, case_name=name, reserve_V=0., header_A=header)
        case, = row["cases"]
        case["budgets"] = [b for b in case["budgets"] if b["path"].keys() & five.keys()]
        nets = {n for b in case["budgets"] for n in b["path"]}
        case["currents_A"] = {n: a for n, a in case["currents_A"].items() if n in nets and any(a.values())}
        case["budgets"] = [b for b in case["budgets"] if b["path"].keys() <= case["currents_A"].keys()]
        cases.append(case)
    return dc_drop.Profile(rails={n: row["rails"][n] for c in cases for n in c["currents_A"]}, cases=cases)


def current_profile():
    design = make_critical.Design(ROOT / f"hardware/{make_critical.STEM}.kicad_sch")
    return profile(design, json.loads((ROOT / "rea/protection-6l.json").read_text()),
                   json.loads((ROOT / "rea/critical.json").read_text())["feedback"]["U3"])


def check(board, cfg):
    result = GateResult("board.j1_case", "electrical", "Largest load on J1 and on DP40")
    dc_drop.check(board, cfg, result)
    return result


def verdict(result, cfg):
    """Exit code: 0 only if every row was solved and holds. An unstable solve or a missing row is a failure."""
    rows = {(c, b): row["margin_mV"] for c, report in result.metrics["dc_drop"].items() for b, row in report["budgets"].items()}
    return int(not result.ok or any(not rows.get((c.name, b.name), 0) > 0 for c in cfg.cases for b in c.budgets))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    cfg = current_profile()
    found = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), cfg)
    for case, name, row in ((c, b, r) for c, report in found.metrics["dc_drop"].items() for b, r in report["budgets"].items()):
        print(f"{case[:4]} "f"{name:24} {row['margin_mV']:8.1f} mV left of {row['available_mV'] - row['fixed_mV']:.1f}, copper {sum(row['path_mV'].values()):.1f}")
    for f in found.findings:
        print(f"{f.severity.upper()} {f.where}: {f.message}")
    raise SystemExit(verdict(found, cfg))
