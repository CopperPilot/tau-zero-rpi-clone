"""Distance from each capacitor pad to the via that takes it to a filled pour, measured the same way on any board.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/cap_vias.py board.kicad_pcb

board.decoupling asks for 0.7 mm to a via that reaches a pour on a plane layer. That limit is the pipeline's own (rea_hardware/decap.py, no source).
The reference board (docs/fab/COMMON_ROWS.md) has four layers and none declared as a plane, so there the same function takes a pour on any layer. This
script asks the pipeline's function that second way for every board, or the two columns would not compare. A pad counts only when its copper leads to the
via without leaving a disk of SEARCH_MM round it. answers.py uses it for the draft limits of capacitors that are not on a core rail or the DRAM rail.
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
    found, board = {}, replace(board, power_layers=set())
    with patch.object(decap, "PAD_VIA_MM", SEARCH_MM):
        report = decap.audit(board)
        decap.pad_vias(board, report, fills=fills, evidence=found)
    refs = {c.ref for c in report.caps}
    rows = {(p.ref, p.net): None for p in board.pads if p.ref in refs and p.net}
    return rows | {(pad.rpartition(".")[0], e["net"]): e["distance_mm"] for pad, e in found.items()}


def limit_name(rail, uF, net):
    """The limit a pad falls under, None for a capacitor that keeps the 0.7 mm of the gate."""
    if rail not in IO_RAILS or uF is None:
        return None
    kind = "io" if uF <= decap.HF_MAX_UF else "bulk"
    return f"decoupling.{kind}.{'gnd' if net == 'GND' else 'supply'}_via_mm"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    pcb = cli.add_argument("pcb", type=Path) and cli.parse_args().pcb
    values = decap.values(pcb)
    rows = measure(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb))
    rail = {ref: net for ref, net in rows if net != "GND"}
    for (ref, net), mm in sorted(rows.items(), key=lambda r: (rail.get(r[0][0], ""), r[0])):
        print(f"{ref:6}{values.get(ref, '?'):8}{rail.get(ref, '?'):18}{'gnd' if net == 'GND' else 'supply':8}{'none' if mm is None else format(mm, '.2f')}")
