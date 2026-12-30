"""Distance from each capacitor pad to the via that takes it to a filled pour, measured the same way on any board.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/cap_vias.py board.kicad_pcb

board.decoupling asks for 0.7 mm to a via that reaches a pour on a plane layer. That limit is the pipeline's own (rea_hardware/decap.py, no source).
A board that declares plane layers is measured on those, as the gate does. The reference board (docs/fab/COMMON_ROWS.md) has four layers and none declared,
so there a pour on any layer counts: its column is a rough figure, and may also miss a via our rule would find.
A pad counts only when its copper leads to the via without leaving a disk of SEARCH_MM round it.
answers.py uses it for draft B11, and OWN below for drafts B28 to B31: one row for one capacitor.
"""
import argparse
from dataclasses import dataclass, replace
import heapq
import math
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
from shapely import LineString, Point, contains_xy, prepare, union_all

from rea_hardware import decap, routing
from rea_hardware.gates.dc_drop import land_polygon

SEARCH_MM = 6.
# Rails whose capacitors serve slow inputs and outputs. The CPU, SYS and DRAM rails keep the 0.7 mm: every capacitor of D reaches it, and no row may answer them
IO_RAILS = {"+3V3", "+3V3_VCC_IO", "+1V8"}


@dataclass(frozen=True)
class Own:
    """What a row for one capacitor rests on: its rail, its least value and the pin that it serves."""
    net: str
    uF: float
    pin: str
    limit: str


# Drafts B28 to B31 in docs/fab/COMMON_ROWS.md. Every other capacitor keeps the 0.7 mm of the gate
OWN = {"CS19": Own("+3V3_VCC_IO", 1., "U1.E18", "decoupling.CS19.ball_way_mm"), "CS13": Own("+1V8", .1, "U1.D12", "decoupling.CS13.supply_via_mm"),
       "CD11": Own("+1V35_VCC_DRAM", .1, "UD1.N9", "decoupling.CD11.supply_via_mm"), "CC6": Own("+3V3", .1, "DP40.1", "decoupling.CC6.supply_via_mm")}

# Steps of way() on its grid in 32 directions, each with the cells that it crosses: a slanted way comes out at most 1.4 % too long
STEPS = [(math.hypot(a, b), a, b, {(f(a * k / m), f(b * k / m)) for m in [max(abs(a), abs(b))] for k in range(1, m) for f in (math.floor, math.ceil)}
          | {(f(a * k / m), g(b * k / m)) for m in [max(abs(a), abs(b))] for k in range(1, m) for f, g in ((math.floor, math.ceil), (math.ceil, math.floor))})
         for a in range(-3, 4) for b in range(-3, 4) if math.gcd(a, b) == 1]


def way(board, fills, start, goal, reach, step=.025):
    """mm from the centre of one pad to that of another through the tracks, vias, lands and pours of their net. inf when there is no way inside a square
    of reach round the start. It goes over a grid and does not see a gap in the copper smaller than one step. A via's height counts as nothing."""
    net, n = start.net, round(2 * reach / step) + 1
    x, y = np.meshgrid(start.x - reach + step * np.arange(n), start.y - reach + step * np.arange(n))
    copper = {}
    for layer in board.copper:
        metal = union_all([LineString([t.a, t.b]).buffer(t.w / 2) for t in board.tracks if t.net == net and t.layer == layer]
                          + [land_polygon(p) for p in board.pads if p.net == net and p.on(layer)]
                          + [Point(v.x, v.y).buffer(v.size / 2) for v in board.vias if v.net == net and layer in board.span(v)]
                          + [g for level, name, g, _ in fills if name == net and level == layer])
        prepare(metal)
        copper[layer] = contains_xy(metal, x, y)

    def cell(q):
        return round((q.y - start.y + reach) / step), round((q.x - start.x + reach) / step)
    joined = {}
    for hole, layers in [(v, board.span(v)) for v in board.vias if v.net == net] + [(p, board.copper) for p in board.pads if p.net == net and p.drill]:
        joined.setdefault(cell(hole), set()).update(layers)
    ends = {(layer, *cell(goal)) for layer in board.copper if goal.on(layer)}
    queue = [(0., (layer, *cell(start))) for layer in board.copper if start.on(layer)]
    best = {place: 0. for _, place in queue}
    while queue:
        mm, place = heapq.heappop(queue)
        if place in ends:
            return mm
        if mm > best[place]:
            continue
        layer, i, j = place
        metal = copper[layer]
        near = [(mm + step * long, (layer, i + a, j + b)) for long, a, b, crossed in STEPS if 0 <= i + a < n and 0 <= j + b < n and metal[i + a, j + b]
                and all(metal[i + c, j + d] for c, d in crossed)]
        for total, there in near + [(mm, (other, i, j)) for other in joined.get((i, j), ())]:
            if total < best.get(there, math.inf):
                best[there] = total
                heapq.heappush(queue, (total, there))
    return math.inf


def own_mm(board, fills, uF, ref):
    """mm that the row of this one capacitor holds, or None when what the row rests on is not there.

    CS13, CD11 and CC6: from the supply pad to its via, measured as the gate does. CS19: its via serves its ball alone and meets no pour, so its row
    holds the way to that ball, and only with a via of its own within 0.7 mm."""
    own = OWN[ref]
    pads = [p for p in board.pads if p.ref == ref and p.net == own.net]
    pins = [p for p in board.pads if f"{p.ref}.{p.num}" == own.pin and p.net == own.net]
    if len(pads) != 1 or len(pins) != 1 or uF is None or uF < own.uF - 1e-9 or math.dist((pads[0].x, pads[0].y), (pins[0].x, pins[0].y)) > decap.LIMIT_MM:
        return None
    pad, pin = pads[0], pins[0]
    if ref != "CS19":
        found = {}
        with patch.object(decap, "PAD_VIA_MM", SEARCH_MM):
            decap.pad_vias(board, SimpleNamespace(caps=[SimpleNamespace(ref=ref)]), fills=fills, evidence=found)
        return found.get(f"{ref}.{pad.num}", {}).get("distance_mm")
    if any(v.net == own.net and math.dist((v.x, v.y), (pad.x, pad.y)) <= decap.PAD_VIA_MM
           and any(pad.on(layer) and decap._entry(board, pad, v, layer, fills) for layer in board.span(v)) for v in board.vias):
        mm = way(board, fills, pad, pin, reach=decap.LIMIT_MM)
        return mm if mm < math.inf else None
    return None


def measure(board, fills):
    """{(capacitor, net): mm or None}"""
    found, board = {}, replace(board, power_layers=board.power_layers or set(board.copper))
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
