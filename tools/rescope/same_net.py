"""Hold tracks of one net to JLCPCB's same-net track spacing: 0.25 mm between two parallel runs, such as a meander's legs.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/same_net.py [board.kicad_pcb]

https://jlcpcb.com/capabilities/pcb-capabilities, section "Traces", row "Same-net track spacing | 0.25mm", read 27 Dec 2026.
The row names no layer count. Its picture shows the legs of a meander and two tracks of one net that leave a joint, and coils
have a row of their own. It is a JLC limit, so docs/WAIVERS.md cannot loosen it.

A run beside a pad or via of its own net is not in that row. It is listed, and fails under the 0.09 mm trace spacing.
route_gaps in the pipeline only pairs tracks that are parallel to the nanometre and stops at a segment of zero length.
"""
import argparse
from collections import defaultdict
import json
import math
from pathlib import Path

from shapely import STRtree, shortest_line
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

from rea_hardware import pours, routing

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
RUN_MM, TRACE_MM = .25, .09
SLOPE = math.sin(math.radians(5))  # runs up to 5 degrees apart count as parallel
MIN_RUN_MM = .05
NM = 1e-6


def beside(a, b, copper, wa, wb):
    """Length over which ``b`` runs beside ``a``, and the gap there. None if they are not parallel or copper joins them."""
    (x0, y0), (x1, y1) = a.coords
    ux, uy = (x1 - x0) / a.length, (y1 - y0) / a.length
    (p0, q0), (p1, q1) = [((x - x0) * ux + (y - y0) * uy, (y - y0) * ux - (x - x0) * uy) for x, y in b.coords]
    if abs(q1 - q0) > SLOPE * b.length:
        return None
    lo, hi = max(min(p0, p1), 0), min(max(p0, p1), a.length)
    if hi - lo <= MIN_RUN_MM:
        return None
    link = shortest_line(a.interpolate((lo + hi) / 2), b)
    if copper.contains(link.interpolate((wa + link.length - wb) / 2)):
        return None
    return hi - lo, a.distance(b) - (wa + wb) / 2


def measure(pcb):
    """(runs under RUN_MM, tracks under RUN_MM from a pad or via of their net), on copper that KiCad refilled."""
    board, poured = routing.load(pcb), pours.load(pcb)
    if poured is None:
        raise ValueError("KiCad returned no filled copper")
    tracks, lands, runs, entries = defaultdict(list), defaultdict(list), [], []
    for t in board.tracks:
        if t.net and t.length > NM:
            tracks[t.net, t.layer].append(t)
    for net, layer in tracks:
        lands[net, layer] = [(f"via at ({v.x:.2f}, {v.y:.2f})", Point(v.x, v.y).buffer(v.size / 2)) for v in board.vias
                             if v.net == net and layer in board.span(v)]
        lands[net, layer] += [(f"{p.ref}.{p.num}", p.geom()) for p in board.pads if p.net == net and p.on(layer)]
    for (net, layer), items in tracks.items():
        lines = [LineString([t.a, t.b]) for t in items]
        shapes = [line.buffer(t.w / 2) for line, t in zip(lines, items)]
        fill = poured.fills.get(layer, {}).get(net)
        copper = unary_union([*shapes, *(g for _, g in lands[net, layer]), *([fill] if fill is not None else [])])
        tree, widest = STRtree(lines), max(t.w for t in items)
        for i, (a, t) in enumerate(zip(lines, items)):
            for j in tree.query(a, predicate="dwithin", distance=RUN_MM + (t.w + widest) / 2):
                gap = a.distance(lines[j]) - (t.w + items[j].w) / 2
                if j > i and NM < gap < RUN_MM - NM and (found := beside(a, lines[j], copper, t.w, items[j].w)):
                    x, y = a.interpolate(.5, normalized=True).coords[0]
                    runs.append(dict(net=net, layer=layer, mm=round(found[0], 3), gap_mm=round(gap, 4), at=[round(x, 2), round(y, 2)]))
        for name, land in lands[net, layer]:
            for i in tree.query(land, predicate="dwithin", distance=RUN_MM + widest / 2):
                gap = shapes[i].distance(land)
                if NM < gap < RUN_MM - NM and not copper.contains(shortest_line(shapes[i], land).interpolate(.5, normalized=True)):
                    entries.append(dict(net=net, layer=layer, land=name, gap_mm=round(gap, 4)))
    return runs, entries


def failures(runs, entries):
    return ([f"{r['net']}: {r['mm']} mm on {r['layer']} at {r['at']} runs {r['gap_mm']} mm from its own net" for r in runs]
            + [f"{e['net']}: track on {e['layer']} is {e['gap_mm']} mm from {e['land']}" for e in entries if e["gap_mm"] < TRACE_MM - NM])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    runs, entries = measure(cli.parse_args().pcb)
    print(json.dumps(dict(runs=len(runs), run_mm=round(sum(r["mm"] for r in runs), 1), nets=sorted({r["net"] for r in runs}),
                          entries=len(entries), failures=failures(runs, entries)), indent=1))
    raise SystemExit(bool(failures(runs, entries)))
