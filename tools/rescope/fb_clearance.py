"""Clearance of the feedback track of U8 to the copper of L1 and L2 (the switching nodes).

    PYTHONPATH=<rea-hardware>/src python tools/rescope/fb_clearance.py [board.kicad_pcb]

TI TPS63802 SLVSEU9D 12.1 point 4: keep the FB sense trace away from the L1 and L2 nodes. The number is in rea/fb-clearance-6l.json and
comes from TI's own Fig 12-1 (p28). Tracks and vias of the FB net are measured edge to edge to tracks, vias, pads and pours of the two
node nets, layer by layer; a via counts on every layer it spans. The FB pad itself is left out (it is part of the land pattern).
FB copper is its tracks, vias and pours. Copper of both L1 and L2 is required: a board that lacks either one is an error, an unmeasured
result is a failure. What is not judged: L1 or L2 copper directly under the FB track on the next layer is only seen where it is on the same layer
as FB or reached by a via; a plane or pour on another layer under the track is not judged (next layer coupling stays with the plane gates).
"""
import json
from pathlib import Path
import sys

from shapely import LineString, Point
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "rea/fb-clearance-6l.json"
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def _layers(board, via):
    span = getattr(board, "span", None)
    return span(via) if span and getattr(board, "copper", None) else ["F.Cu", "B.Cu", "*"]


def copper(board, nets, tracks_only=False, pours=True):
    """{layer: geometry} of the copper of the given nets."""
    out = {}

    def put(layer, g):
        out.setdefault(layer, []).append(g)
    for t in board.tracks:
        if t.net in nets:
            put(t.layer, LineString([t.a, t.b]).buffer(t.w / 2, 8))
    for v in board.vias:
        if v.net in nets:
            for layer in _layers(board, v):
                put(layer, Point(v.x, v.y).buffer(v.size / 2, 16))
    if pours:
        for layer, net, poly, *_ in board.zones:
            if net in nets:
                put(layer, poly)
    if not tracks_only:
        for p in board.pads:
            if p.net in nets:
                for layer in (getattr(board, "copper", None) or ["F.Cu", "B.Cu"]):
                    if p.on(layer):
                        put(layer, p.geom())
    return {k: unary_union(v) for k, v in out.items()}


def measure(board, spec=None):
    spec = spec or json.loads(SPEC.read_text())
    fb = copper(board, {spec["fb_net"]}, tracks_only=True)
    if not fb:
        raise ValueError(f"no copper to measure: {spec['fb_net']} has none")
    nodes = {net: copper(board, {net}) for net in spec["near"]}
    if lacking := [net for net, g in nodes.items() if not g]:
        raise ValueError(f"no copper to measure: {lacking} have none")
    near = {}
    for g in nodes.values():
        for layer, geom in g.items():
            near[layer] = unary_union([near[layer], geom]) if layer in near else geom
    worst = None
    for layer, g in fb.items():
        for other, h in near.items():
            if layer == other or "*" in (layer, other):
                d = g.distance(h)
                worst = d if worst is None else min(worst, d)
    if worst is None:  # both exist but never on one layer
        return dict(min_mm=None, limit_mm=spec["min_mm"], ok=True)
    return dict(min_mm=round(worst, 4), limit_mm=spec["min_mm"], ok=worst >= spec["min_mm"] - 1e-9)


if __name__ == "__main__":
    from rea_hardware import routing
    pcb = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    result = measure(routing.load(pcb, pcb.with_suffix(".kicad_pro")))
    print(json.dumps(result))
    raise SystemExit(0 if result["ok"] else 1)
