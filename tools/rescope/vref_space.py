"""Space round DDR_VREF, the reference voltage of the DRAM: more than 4 track widths to every other net.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/vref_space.py [board.kicad_pcb]

Allwinner H616 Hardware Design Guide V1.0, section 2.4, page 16 of the PDF (printed 15):
    "Vref 走线与其他网络的间距大于 4W": spacing between the Vref trace and other nets greater than 4W. W is the trace width ("W 为线宽", the line above).
What the guide says and what it leaves open:
- "Other nets" has no exception. GND and the DRAM supply count like a signal. They are listed apart, because they do not switch.
- No exception for a ball field or a layer. The length below the limit is given inside and outside the ball fields.
- It speaks of the trace, not of a pin. So the tracks and vias of DDR_VREF are judged. Its lands (both VREF balls of the DRAM, the divider, its
  capacitors, the test pad) are measured to the same neighbours and shown, but not judged. The H616 has no VREF pin.
- Whose width is not said. It is that of the VREF track itself, of each segment. A via counts with the widest VREF track that meets it.
Neighbours are tracks on the same layer and vias. Foreign lands and pours are not measured: a capacitor has its own GND land beside its VREF land.
"""
import argparse
from collections import defaultdict
from pathlib import Path
import re

from shapely import LineString, Point, box, shortest_line, unary_union

from rea_hardware import hispeed, routing

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
NET, WIDTHS = "DDR_VREF", 4.0       # the guide's 4W. No softer number of our own
EPS = 1e-4                          # mm. "Greater than": a gap of exactly 4 W does not pass


def static(net):
    return bool(re.search(r"^GND$|^\+|VCC_DRAM$", hispeed.bare(net)))


def field(board):
    """The ball fields as in routing.neck_zone: boxes round the arrays with 1 mm, gaps under 2 mm closed."""
    boxes = [box(*a.bbox).buffer(routing.NECK_ZONE_MARGIN, join_style="mitre") for a in routing.arrays(board)]
    return unary_union(boxes).buffer(1, join_style="mitre").buffer(-1, join_style="mitre")


def measure(board):
    """(the nearest place of each neighbour net, the same for the lands, mm of VREF track that is too near). Nearest is in widths."""
    ours = lambda x: bool(x.net) and hispeed.bare(x.net) == NET  # noqa: E731
    line = lambda t: LineString((t.a, t.b)) if t.a != t.b else Point(t.a)  # noqa: E731
    tracks = [t for t in board.tracks if ours(t)]
    pieces = [("track", line(t).buffer(t.w / 2, quad_segs=32), t.w, {t.layer}) for t in tracks]

    def width(shape, layers):
        return max((w for _, g, w, on in pieces[:len(tracks)] if on & layers and g.intersects(shape)), default=max((t.w for t in tracks), default=0))

    for v in board.vias:
        if ours(v):
            shape, layers = Point(v.x, v.y).buffer(v.size / 2, quad_segs=32), set(board.span(v))
            pieces.append(("via", shape, width(shape, layers), layers))
    for p in board.pads:
        if ours(p):
            layers = {n for n in board.copper if p.on(n)}
            pieces.append((f"{p.ref}.{p.num}", p.geom(), width(p.geom(), layers), layers))
    others = [(t.net, "track", line(t).buffer(t.w / 2, quad_segs=32), {t.layer}) for t in board.tracks if not ours(t)]
    others += [(v.net, "via", Point(v.x, v.y).buffer(v.size / 2, quad_segs=32), set(board.span(v))) for v in board.vias if not ours(v)]
    near, lands, low = {}, {}, defaultdict(list)
    for kind, shape, w, layers in pieces:
        for net, what, other, on in others:
            if w and layers & on and (gap := shape.distance(other)) <= WIDTHS * w + EPS:
                name, out = hispeed.bare(net or "no net"), near if kind in ("track", "via") else lands
                if name not in out or gap / w < out[name]["widths"]:
                    at = Point(shortest_line(shape, other).coords[0])
                    out[name] = dict(widths=gap / w, mm=gap, width_mm=w, own=kind, other=what, layer=min(layers & on, key=board.copper.index),
                                     at=(round(at.x, 2), round(at.y, 2)), static=static(net or ""))
    for t in tracks:
        close = [(net, other) for net, _, other, on in others if t.layer in on and line(t).distance(other) <= (WIDTHS + .5) * t.w + EPS]
        for key, some in (("supply", [g for n, g in close if static(n or "")]), ("signal", [g for n, g in close if not static(n or "")]), ("all", [g for _, g in close])):
            low[key, t.layer].append(line(t).intersection(unary_union(some).buffer((WIDTHS + .5) * t.w, quad_segs=32)) if some else Point())
        low["total", t.layer].append(line(t))
    zone, length = field(board), {}
    for (key, _), parts in low.items():                 # tracks that lie on each other count once
        whole = unary_union(parts)
        a, b = length.get(key, (0., 0.))
        length[key] = (a + whole.intersection(zone).length, b + whole.difference(zone).length)
    return near, lands, length


def check(board):
    near, lands, length = measure(board)
    if not length:
        return near, lands, length, [f"{NET} has no track on this board, nothing to measure"]
    bad = [f"{NET} to {net}: {r['mm']:.3f} mm = {r['widths']:.3f} widths of its {r['width_mm']:g} mm track, {r['own']} to {r['other']} on {r['layer']} near {r['at']}. "
           f"The H616 guide asks more than {WIDTHS:g} ({'does not switch' if r['static'] else 'signal'})" for net, r in sorted(near.items(), key=lambda x: x[1]["widths"])]
    return near, lands, length, bad


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    near, lands, length, bad = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")))
    if length:
        for key, text in (("total", "track of DDR_VREF"), ("all", "of it at 4 widths or less from a net"), ("signal", "from a signal"), ("supply", "from GND or a supply")):
            print(f"{sum(length[key]):6.2f} mm {text}: {length[key][0]:.2f} in the ball fields, {length[key][1]:.2f} outside")
    for net, r in sorted(lands.items(), key=lambda x: x[1]["widths"]):
        print(f"not judged, land {r['own']}: {net} {r['mm']:.3f} mm, {r['widths']:.3f} widths")
    for text in bad:
        print("ERROR", text)
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
