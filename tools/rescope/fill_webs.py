"""Places where a fill hangs together only by a web under 0.09 mm, with what stands on the smaller side.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/fill_webs.py [board.kicad_pcb]

JLCPCB's least track is 0.09 mm on a multilayer board. Its page has no row for a web in a fill, so the limit is our reading of that row.
KiCad's min_connection is off in our project. All copper of one net on one layer is taken together: fills, tracks, lands and vias.
The copper is shrunk in steps up to 0.09 mm, and a piece that falls apart from one step to the next has a web there. Not found: a web beside a
second, wider way round, and a web to a piece of less than 0.001 mm2 after the shrinking, so to any piece that is itself under 0.09 mm wide
all over and falls away in the same step.
Zones must be filled.
"""
import argparse
from collections import defaultdict
from dataclasses import asdict
import json
from pathlib import Path

from shapely import LineString, Point, get_parts, maximum_inscribed_circle, shortest_line, union_all

from rea_hardware import routing
from rea_hardware.gates import GateResult

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
LIMIT = .09
ROUND = 6e-4      # a track of 0.09 mm and the corners of KiCad's polygons are no finding
LEAST = 1e-3      # mm2: smaller crumbs at the corners are no piece


def copper(board, fills):
    """{(layer, net): copper} of every net that has a fill on that layer"""
    out = defaultdict(list)
    for layer, net, shape, *_ in fills:
        out[layer, net].append(shape)
    for t in board.tracks:
        if (t.layer, t.net) in out:
            out[t.layer, t.net].append(LineString([t.a, t.b]).buffer(t.w / 2, 24))
    for v in board.vias:
        for layer in board.copper:
            if (layer, v.net) in out:
                out[layer, v.net].append(Point(v.x, v.y).buffer(v.size / 2, 24))
    for p in board.pads:
        for layer in board.copper:
            if p.kind != "np_thru_hole" and p.on(layer) and (layer, p.net) in out:
                out[layer, p.net].append(p.geom())
    return {key: union_all(shapes) for key, shapes in out.items()}


def webs(shape, limit=LIMIT):
    """[(web in mm at most, place, smaller side)]: thinnest first"""
    out = []
    for whole in get_parts(shape):
        if whole.area < 5 * LEAST:
            continue
        before = [whole]
        for width in (.02, .03, .04, .05, .06, .07, .08, limit - ROUND):
            pieces = [p for p in get_parts(whole.buffer(-width / 2, 16)) if p.area > LEAST]
            for old in before:      # what hung together at the width before and does no longer
                largest, *rest = sorted((p for p in pieces if p.intersects(old)), key=lambda p: -p.area) or [None]
                for p in rest:
                    gap = shortest_line(p, largest)
                    out.append((round(width, 4), gap.centroid.coords[0], p.buffer(width / 2, 16)))
            before = pieces
    return sorted(out, key=lambda w: w[0])


def on_it(board, layer, net, side):
    """Lands, vias and track ends of the net on the smaller side"""
    lands = [f"{p.ref}.{p.num}" for p in board.pads if p.net == net and p.kind != "np_thru_hole" and p.on(layer) and side.intersects(p.geom())]
    vias = [f"via {v.x:.3f}, {v.y:.3f}" for v in board.vias if v.net == net and side.intersects(Point(v.x, v.y).buffer(v.drill / 2))]
    ends = sum(side.intersects(Point(end)) for t in board.tracks if t.layer == layer and t.net == net for end in (t.a, t.b))
    return lands + vias + ([f"{ends} track ends"] if ends else [])


def check(board, fills):
    res = GateResult("board.fill_webs", "electrical", "Webs in fills")
    groups, rows = copper(board, fills), []
    res.metrics.update(fills=len(fills), copper=len(groups), webs=rows)
    if bare := set(board.copper) - {layer for layer, _ in groups}:
        res.error(f"No fill on {', '.join(sorted(bare))}: fill the zones first")
    for (layer, net), shape in sorted(groups.items()):
        for width, (x, y), side in webs(shape):
            row = dict(layer=layer, net=net, web_at_most_mm=width, place=[round(x, 3), round(y, 3)], side_mm2=round(side.area, 3),
                       side_wide_mm=round(maximum_inscribed_circle(side, .01).length * 2, 3), on_it=on_it(board, layer, net, side))
            rows.append(row)
            res.error(f"[requirement] {net} on {layer} at {x:.3f}, {y:.3f}: web of at most {width} mm, {LIMIT} asked. Smaller side {row['side_mm2']} mm2, "
                      f"on it: {', '.join(row['on_it']) or 'nothing'}", f"{layer} {net}")
    return res


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    result = check(routing.load(pcb), routing.filled_zones(pcb))
    print(json.dumps(asdict(result), indent=1, default=str))
    raise SystemExit(result.status != "PASS")
