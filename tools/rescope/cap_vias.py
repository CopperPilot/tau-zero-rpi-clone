"""Distance from each capacitor pad to the via that takes it to a filled pour, measured the same way on any board.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/cap_vias.py board.kicad_pcb

board.decoupling asks for 0.7 mm to a via that reaches a pour on a plane layer. That limit is the pipeline's own (rea_hardware/decap.py, no source).
The reference board (docs/fab/COMMON_ROWS.md) has four layers and none declared as a plane, so there the same function takes a pour on any layer. This
script asks the function with every copper layer as a plane layer on every board, or the two columns would not compare. (An empty set skips the
function's check of the copper between pad and via.) A pad counts only when its copper leads to the via without leaving a disk of SEARCH_MM round it.
answers.py uses it for draft B11.
"""
import argparse
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from rea_hardware import decap, routing

SEARCH_MM = 6.
# Rails whose capacitors serve slow inputs and outputs. The CPU, SYS and DRAM rails keep the 0.7 mm: every capacitor of D reaches it, and no row may answer them
IO_RAILS = {"+3V3", "+3V3_VCC_IO", "+1V8"}


def measure(board, fills):
    """{(capacitor, net): mm or None}"""
    found, board = {}, replace(board, power_layers=set(board.copper))
    with patch.object(decap, "PAD_VIA_MM", SEARCH_MM):
        report = decap.audit(board)
        decap.pad_vias(board, report, fills=fills, evidence=found)
    refs = {c.ref for c in report.caps}
    rows = {(p.ref, p.net): None for p in board.pads if p.ref in refs and p.net}
    return rows | {(pad.rpartition(".")[0], e["net"]): e["distance_mm"] for pad, e in found.items()}


def limit_name(rail, uF, net):
    """The limit a pad falls under, None where the 0.7 mm of the gate stay. Only the GND side of a small capacitor on a slow rail has one: the reference
    board gives no support for a longer way on the supply side or at capacitors over 1 uF (docs/fab/COMMON_ROWS.md, B10 and B12 refused)."""
    return "decoupling.io.gnd_via_mm" if net == "GND" and rail in IO_RAILS and uF is not None and uF <= decap.HF_MAX_UF else None


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    pcb = cli.add_argument("pcb", type=Path) and cli.parse_args().pcb
    values = decap.values(pcb)
    rows = measure(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb))
    rail = {ref: net for ref, net in rows if net != "GND"}
    for (ref, net), mm in sorted(rows.items(), key=lambda r: (rail.get(r[0][0], ""), r[0])):
        print(f"{ref:6}{values.get(ref, '?'):8}{rail.get(ref, '?'):18}{'gnd' if net == 'GND' else 'supply':8}{'none' if mm is None else format(mm, '.2f')}")
