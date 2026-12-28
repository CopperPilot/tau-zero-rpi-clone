"""The parameters of docs/fab/COMMON_ROWS.md on any board, with the functions of the gates and of tools/rescope/answers.py.

    PYTHONPATH=<rea-hardware>/src:tools python docs/fab/common-rows/measure.py board.kicad_pcb [its own schematic.kicad_sch]

The reference board is H616_DDR3 of Kononenko-K with our net names and its arcs as short segments: ../ddr-limits/make_ref.py and linearise.py.
Its capacitors are measured on the unchanged file with its own schematic, because the renamed copy has none.
"""
from pathlib import Path
import sys

import yaml

from rea_hardware import decap, hispeed, routing
from rea_hardware.spec import HighSpeedGroup
from rescope import command_space, decap_loads
from rescope.answers import ROOT, Answers

pcb, a = Path(sys.argv[1]), Answers(pcb=sys.argv[1])
if len(sys.argv) > 2:
    loads = decap_loads.load(pcb, sys.argv[2])
    values = decap.values(pcb)
    for ref, (pin, gap, _) in sorted(loads.caps.items(), key=lambda x: -x[1][1])[:8]:
        print(f"{ref} {values[ref]}: {gap:.2f} mm to {pin}")
    fills = routing.filled_zones(pcb)
    ground = [r for r in decap.pad_vias(a.board, decap.audit(a.board), fills=fills) if decap.GND.search(r[1]) and r[2]]
    print("GND pads without a via of their own, farthest:", sorted(((round(d, 2), ref) for ref, _, d in ground), reverse=True)[:5])
    raise SystemExit
for x in [*a.board.tracks, *a.board.vias, *a.board.pads]:
    if x.net and hispeed.bare(x.net).startswith("DDR_"):
        x.net = hispeed.bare(x.net)
pairs = {n: g for n, g in a.gaps.items() if command_space.required(n, "", 1.) == 4}
for name, rows in (("single", {n: g for n, g in a.gaps.items() if n not in pairs}), ("pair", pairs)):
    print(f"smallest gap, {name}, in track widths:", [(n, round(g, 3)) for n, g in sorted(rows.items(), key=lambda r: r[1])[:4]])
print(f"farthest signal via to a GND via: {a.returns:.3f} mm")
spec = yaml.safe_load((ROOT / "rea/spec.yaml").read_text())["electrical"]["high_speed"]
for name, g in routing.quality(a.board, [HighSpeedGroup.model_validate(g) for g in spec if g["name"].startswith("DDR")])["groups"].items():
    detours = sorted(((d["detour"], n) for n, d in g["nets"].items() if d["detour"]), reverse=True)[:4]
    print(f"{name}: main layer {g['main_layer_share']:.1%}, via counts differ by {g['via_spread']}, detours {detours}")
