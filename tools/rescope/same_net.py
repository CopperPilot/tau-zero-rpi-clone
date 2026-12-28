"""Hold tracks of one net to JLCPCB's same-net track spacing: 0.25 mm edge to edge, on every copper layer.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/same_net.py [board.kicad_pcb]

https://jlcpcb.com/capabilities/pcb-capabilities, section "Traces", row "Same-net track spacing | 0.25mm", read 27 Dec 2026.
The row names no layer count. Its picture shows the legs of a meander and two tracks of one net that leave a joint, and coils
have a row of their own. It is a JLC limit, so docs/WAIVERS.md cannot loosen it.

Two tracks that touch are joined and not compared, whatever their angle. Pieces of one straight track count as one. Any
other two fail where bare laminate narrower than 0.25 mm lies between them. The inside of a chamfered corner or of a small
sideways step is no gap either: there the way along the track is under 1.5 times the straight way. It is 1.41 times at a right
angle and at least 2 times where the track turns back by 120 degrees or more.

A track beside a pad or via of its own net is held to the row "Pad to track clearance (1oz)" of the same page: "Min. 0.1 mm (stay well
above if possible). Min. 0.09 mm locally for BGA pads". The page does not exempt pads of the same net. Read 28 Dec 2026.
Tracks that meet at 45 degrees or less touch, so the gap that opens between them is not compared. sharp() lists them for a look. They
do not fail: JLCPCB gives no angle.
A run is one pair of straight tracks, so a tight meander of five legs has a dozen. Runs of one net and layer whose narrow stretches come within 0.25 mm of
each other are one place, which is one spot to redraw. Both are counted. Every run fails.
route_gaps in the pipeline only pairs tracks that are parallel to the nanometre and stops at a segment of zero length.
"""
import argparse
from collections import defaultdict
from itertools import combinations
import json
import math
from pathlib import Path

import networkx as nx
from shapely import STRtree, shortest_line
from shapely.geometry import LineString, MultiLineString, MultiPoint, Point
from shapely.ops import unary_union

from rea_hardware import pours, routing

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
RUN_MM, PAD_MM, BGA_PAD_MM = .25, .1, .09
BGA = {"U1", "U4", "U5", "U9", "UD1"}
SHARP_DEG = 45
STEP_MM = .02
DETOUR = 1.5
NM = 1e-6


def straight(tracks):
    """(line, width) of the tracks of one net and layer, with collinear pieces that touch joined into one."""
    lines = [(LineString([t.a, t.b]), t.w) for t in tracks]
    merged = True
    while merged:
        merged = False
        tree = STRtree([line for line, _ in lines])
        for i, (a, w) in enumerate(lines):
            for j in tree.query(a, predicate="dwithin", distance=NM):
                b, v = lines[j]
                hull = MultiPoint([*a.coords, *b.coords])
                ends = max(combinations(hull.geoms, 2), key=lambda p: p[0].distance(p[1]))
                whole = LineString(ends)
                if j != i and w == v and max(whole.distance(p) for p in hull.geoms) < NM:
                    lines = [x for k, x in enumerate(lines) if k not in (i, j)] + [(whole, w)]
                    merged = True
                    break
            if merged:
                break
    return lines


class Ways:
    """Shortest way along the centre lines of one net and layer, up to the longest that DETOUR can excuse."""

    def __init__(self, lines, widest):
        graph = nx.Graph()
        pieces = unary_union([line for line, _ in lines])
        for piece in getattr(pieces, "geoms", [pieces]):
            for a, b in zip(piece.coords, piece.coords[1:]):
                graph.add_edge(a, b, weight=math.dist(a, b))
        self.longest = DETOUR * (RUN_MM + widest)
        self.nodes = list(graph)
        self.near = dict(nx.all_pairs_dijkstra_path_length(graph, cutoff=self.longest))
        self.tree = STRtree([Point(n) for n in self.nodes])

    def on(self, line):
        return [self.nodes[k] for k in self.tree.query(line, predicate="dwithin", distance=NM)]

    def length(self, p, on_a, q, on_b):
        return min((math.dist(p, m) + self.near[m][n] + math.dist(n, q) for m in on_a for n in on_b if n in self.near[m]), default=math.inf)


def between(a, b, copper, wa, wb, ways):
    """(length, narrowest gap, its point, area) of the laminate narrower than RUN_MM between two tracks that do not touch."""
    near = a.intersection(b.buffer((wa + wb) / 2 + RUN_MM))
    on_a, on_b, found = ways.on(a), ways.on(b), []
    for part in (g for g in getattr(near, "geoms", [near]) if not g.is_empty):
        count = max(2, math.ceil(part.length / STEP_MM) + 1) if part.length else 1
        for k in range(count):
            point = part.interpolate(k / max(count - 1, 1), normalized=True) if part.length else part
            link = shortest_line(point, b)
            gap = link.length - (wa + wb) / 2
            if (NM < gap < RUN_MM - NM and not copper.contains(link.interpolate(wa / 2 + gap / 2))
                    and ways.length(point.coords[0], on_a, link.coords[1], on_b) > DETOUR * link.length):
                found.append((gap, point, link))
    if not found:
        return None
    gap, point, _ = min(found, key=lambda row: row[0])
    return len(found) * STEP_MM, gap, point, MultiLineString([link for *_, link in found])


def number(areas, first):
    """One number per area, from ``first``. Areas that come within RUN_MM of each other, also over a third one, share it."""
    graph = nx.Graph()
    graph.add_nodes_from(range(len(areas)))
    tree = STRtree(areas)
    graph.add_edges_from((i, int(j)) for i, a in enumerate(areas) for j in tree.query(a, predicate="dwithin", distance=RUN_MM))
    return {i: first + k for k, group in enumerate(nx.connected_components(graph)) for i in group}


def measure(pcb):
    """(places where tracks run under RUN_MM apart, tracks under RUN_MM from a pad or via of their net), on copper that KiCad refilled."""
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
        lines = straight(items)
        shapes = [line.buffer(w / 2) for line, w in lines]
        fill = poured.fills.get(layer, {}).get(net)
        copper = unary_union([*shapes, *(g for _, g in lands[net, layer]), *([fill] if fill is not None else [])])
        tree, widest = STRtree([line for line, _ in lines]), max(w for _, w in lines)
        ways, areas, before = Ways(lines, widest), [], len(runs)
        for i, (a, w) in enumerate(lines):
            for j in tree.query(a, predicate="dwithin", distance=RUN_MM + (w + widest) / 2):
                b, v = lines[j]
                if j <= i or a.distance(b) < (w + v) / 2 + NM:
                    continue
                # From both sides: the nearest points of a slanted or shorter track are found from its own samples.
                rows = [r for r in (between(a, b, copper, w, v, ways), between(b, a, copper, v, w, ways)) if r]
                if rows:
                    mm, gap, point, _ = max(rows, key=lambda r: r[0])
                    runs.append(dict(net=net, layer=layer, mm=round(mm, 2), gap_mm=round(min(r[1] for r in rows), 4),
                                     at=[round(point.x, 2), round(point.y, 2)]))
                    areas.append(unary_union([r[3] for r in rows]))
        for i, place in number(areas, 1 + max((r["place"] for r in runs[:before]), default=0)).items():
            runs[before + i]["place"] = place
        for name, land in lands[net, layer]:
            for i in tree.query(land, predicate="dwithin", distance=RUN_MM + widest / 2):
                gap = shapes[i].distance(land)
                if NM < gap < RUN_MM - NM and not copper.contains(shortest_line(shapes[i], land).interpolate(.5, normalized=True)):
                    entries.append(dict(net=net, layer=layer, land=name, gap_mm=round(gap, 4)))
    return runs, entries


def places(runs):
    """One row per place: its net, layer and narrowest spot, how many runs it holds and their length together."""
    groups = defaultdict(list)
    for r in runs:
        groups[r["place"]].append(r)
    out = []
    for place, rows in groups.items():
        worst = min(rows, key=lambda r: r["gap_mm"])
        out.append(dict(place=place, net=worst["net"], layer=worst["layer"], at=worst["at"], gap_mm=worst["gap_mm"], runs=len(rows),
                        mm=round(sum(r["mm"] for r in rows), 2)))
    return sorted(out, key=lambda p: p["gap_mm"])


def failures(runs, entries):
    return ([f"{r['net']}: {r['mm']} mm on {r['layer']} at {r['at']} runs {r['gap_mm']} mm from its own net" for r in runs]
            + [f"{e['net']}: track on {e['layer']} is {e['gap_mm']} mm from {e['land']}" for e in entries
               if e["gap_mm"] < (BGA_PAD_MM if e["land"].split(".")[0] in BGA else PAD_MM) - NM])


def sharp(tracks):
    """Places where two tracks of one net and layer meet at SHARP_DEG or less, the smallest angle first."""
    groups, out = defaultdict(list), []
    for t in tracks:
        if t.net and t.length > NM:
            groups[t.net, t.layer].append(t)
    for (net, layer), items in groups.items():
        lines = [line for line, _ in straight(items)]
        tree = STRtree(lines)
        for i, a in enumerate(lines):
            for j in tree.query(a, predicate="dwithin", distance=NM):
                if j <= i:
                    continue
                p = shortest_line(a, lines[j]).coords[0]
                rays = [[math.atan2(y - p[1], x - p[0]) for x, y in line.coords if math.dist(p, (x, y)) > 1e3 * NM] for line in (a, lines[j])]
                turns = [abs((u - v + math.pi) % (2 * math.pi) - math.pi) for u in rays[0] for v in rays[1]]
                deg = math.degrees(min(turns, default=math.pi))
                # Zero is one track over another of a different width, without a gap.
                if .1 < deg <= SHARP_DEG + 1e-3:
                    out.append(dict(net=net, layer=layer, deg=round(deg, 2), at=[round(c, 3) for c in p]))
    return sorted(out, key=lambda r: r["deg"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    runs, entries = measure(pcb)
    joints = sharp(routing.load(pcb).tracks)
    print(json.dumps(dict(places=len(places(runs)), runs=len(runs), run_mm=round(sum(r["mm"] for r in runs), 1), nets=sorted({r["net"] for r in runs}),
                          entries=len(entries), sharp_joints=len(joints), sharpest=joints[:20], by_place=places(runs), failures=failures(runs, entries)), indent=1))
    raise SystemExit(bool(failures(runs, entries)))
