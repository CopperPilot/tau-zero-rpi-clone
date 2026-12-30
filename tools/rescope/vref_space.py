"""Space round DDR_VREF, the reference voltage of the DRAM: more than 4 track widths to every other net.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/vref_space.py [board.kicad_pcb]

Allwinner H616 Hardware Design Guide V1.0, section 2.4, page 16 of the PDF (printed 15):
    "Vref 走线与其他网络的间距大于 4W": spacing between the Vref trace and other nets greater than 4W. W is the trace width ("W 为线宽", the line above).
What the guide says and what it leaves open:
- "Other nets" has no exception. GND and the DRAM supply count like a signal. They are listed apart, because they do not switch.
- No exception for a ball field or a layer. A piece of VREF that leaves the ball fields is cut there, each part is judged by itself.
- It speaks of the trace, not of a pin. So the tracks and vias of DDR_VREF are judged by it, and its small pours (teardrops). The H616 has no VREF pin.
- Its lands outside the ball fields (the divider, the test pad) need the same 4 widths, by the coordinator's decision of 30 Dec, unless
  rea/vref-lands-6l.json names the pad beside them with its gap and the reason. A named gap may not shrink, and no pour, via or track can be named.
- Its lands in the ball fields (both VREF balls of the DRAM and its capacitors) need 0.40 mm to every net, by the same decision. A smaller gap
  passes only when the file names it, by pad or by kind of copper and net, and an accepted row `vref.land.gap_mm` allows that much. Beside
  each stands the same gap on the reference board: run this script on that board to read them again.
- Whose width is not said. It is that of the VREF track itself, of each segment. Anything else counts with the widest VREF track that meets it.
Neighbours are the tracks, lands and refilled pours of every other net on the same layer, and the vias.

A smaller gap passes only by an accepted row of docs/WAIVERS.md, read in answers.py (Answers.vref). No such row exists. The draft is in
docs/fab/COMMON_ROWS.md.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from shapely import LineString, Point, STRtree, box, shortest_line, unary_union

from rea_hardware import hispeed, routing

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
NET, WIDTHS = "DDR_VREF", 4.0       # the guide's 4W. No softer number of our own
QUIET = {"GND", "+1V35_VCC_DRAM"}   # the two that do not switch. Every other net, also another supply, is a signal here
EPS = 1e-4                          # mm. "Greater than": a gap of exactly 4 W does not pass
NAMED = ROOT / "rea/vref-lands-6l.json"
LAND, ROW = .40, "vref.land.gap_mm"     # mm, for the lands in the ball fields
GND_LEAST = .2                          # mm, the least gap to GND that can be named there
OPEN = 1e-6                         # mm2. Smaller remains of a cut are nothing


def field(board):
    """The ball fields as in routing.neck_zone: boxes round the arrays with 1 mm, gaps under 2 mm closed."""
    boxes = [box(*a.bbox).buffer(routing.NECK_ZONE_MARGIN, join_style="mitre") for a in routing.arrays(board)]
    return unary_union(boxes).buffer(1, join_style="mitre").buffer(-1, join_style="mitre")


def shapes(board, fills):
    """(net, kind, name, shape, layers, track width or None) of all copper."""
    for t in board.tracks:
        yield t.net, "track", "track", (LineString((t.a, t.b)) if t.a != t.b else Point(t.a)).buffer(t.w / 2, quad_segs=32), {t.layer}, t.w
    for v in board.vias:
        yield v.net, "via", "via", Point(v.x, v.y).buffer(v.size / 2, quad_segs=32), set(board.span(v)), None
    for p in board.pads:
        yield p.net, "pad", f"pad {p.ref}.{p.num}", p.geom(), {n for n in board.copper if p.on(n)}, None
    for layer, net, shape, *_ in fills:
        yield net, "pour", "pour", shape, {layer}, None


def places(board, fills, quiet=QUIET):
    """(every place with 4 widths or less between a piece of VREF and one of another net, {kind of neighbour: mm of VREF track in and outside the fields})."""
    ours, others = [], []
    for net, *rest in shapes(board, fills):
        name = hispeed.bare(net or "no net")
        (ours if name == NET else others).append((name, *rest))
    tracks = [(g, w, on) for _, kind, _, g, on, w in ours if kind == "track"]
    tree, zone, out = STRtree([o[3] for o in others]), field(board), []
    for _, kind, own, shape, layers, w in ours:
        w = w or max((v for g, v, on in tracks if on & layers and g.intersects(shape)), default=max((v for _, v, _ in tracks), default=0))
        for outside, part in ((False, shape.intersection(zone)), (True, shape.difference(zone))):
            if part.area <= OPEN:
                continue
            reach = max(WIDTHS * w, LAND if kind == "pad" else 0)          # a land needs LAND also under a thin track
            for j in tree.query(part, predicate="dwithin", distance=reach + EPS):
                net, what, name, other, on, _ = others[j]
                if both := layers & on:
                    gap = part.distance(other)
                    x, y = shortest_line(part, other).coords[0]
                    out.append(dict(net=net, own=own, other=name, kind=what, land=kind == "pad", outside=outside, mm=gap, widths=gap / w, width_mm=w,
                                    layer=min(both, key=board.copper.index), at=(round(x, 2), round(y, 2)), quiet=net in quiet))
    low, length = defaultdict(list), {}
    for t in board.tracks:
        if hispeed.bare(t.net or "") == NET:
            line, reach = LineString((t.a, t.b)), WIDTHS * t.w + t.w / 2
            close = [others[j] for j in tree.query(line, predicate="dwithin", distance=reach) if t.layer in others[j][4]]
            for key, some in (("total", None), ("all", close), ("signal", [o for o in close if o[0] not in quiet]), ("quiet", [o for o in close if o[0] in quiet])):
                low[key, t.layer].append(line if some is None else line.intersection(unary_union([o[3].buffer(reach, quad_segs=32) for o in some])))
    for (key, _), parts in low.items():                 # tracks that lie on each other count once
        whole, (a, b) = unary_union(parts), length.get(key, (0., 0.))
        length[key] = (a + whole.intersection(zone).length, b + whole.difference(zone).length)
    return out, length


def text(p):
    return (f"{NET} to {p['net']}: {p['mm']:.3f} mm = {p['widths']:.3f} widths of its {p['width_mm']:g} mm track, {p['own']} to {p['other']} on {p['layer']} near {p['at']}, "
            f"{'outside' if p['outside'] else 'in'} the ball fields ({'does not switch' if p['quiet'] else 'signal'})")


def worst(rows):
    """The nearest of each neighbour net, in and outside the fields, to its pads and to its other copper. By widths, and by mm where that is another place."""
    best = {}
    for p in rows:
        for unit in ("widths", "mm"):
            key = p["net"], p["outside"], p["kind"] == "pad", unit
            if key not in best or p[unit] < best[key][unit]:
                best[key] = p
    seen = {id(p): p for p in best.values()}
    return sorted(seen.values(), key=lambda p: p["widths"])


def check(board, fills, waived=None):
    """(all places, lengths, problems, places that an accepted row answers)."""
    if __package__:
        from .answers import Answers
    else:
        from answers import Answers
    rows, length = places(board, fills)
    if not length:
        return rows, length, [f"{NET} has no track on this board, nothing to measure"], []
    bad = ["the zones of this board have no filled copper, pours are not measured"] if not fills and any(not z[3] for z in getattr(board, "zones", [])) else []
    answers = Answers(ROOT, waived=waived)
    said = [(p, answers.vref(p)) for p in rows if not p["land"]]
    bad += [f"{text(p)}. The H616 guide asks more than {WIDTHS:g}" for p in worst(p for p, a in said if not (a and a[0]))]
    return rows, length, bad, [f"{text(p)}: {a[1]}" for p, a in said if a and a[0]]


def unsupported(row, gnd):
    """Why a name does not hold in the ball fields, or None. The coordinator, 30 Dec: signals and supplies only where the reference board is as near, GND never under 0.2 mm."""
    if not (row.get("reference") or "").strip() or "reference_mm" not in row:
        return "has no figure of the reference board"
    if gnd:
        return None if row["mm"] >= GND_LEAST else f"GND needs {GND_LEAST:g} mm"
    return None if row["mm"] >= (row["reference_mm"] or float("inf")) else "is nearer than on the reference board, or not found there"


def names(path=NAMED):
    """{(land of VREF, pad beside it): row} of the gaps under 4 widths that stay."""
    rows = json.loads(path.read_text())
    out = {(row["land"], row["pad"]): row for row in rows}
    if len(out) != len(rows) or not all(row["reason"].strip() and row["mm"] > 0 for row in rows):
        raise ValueError(f"{path.name}: a pair twice, or a row without its gap or reason")
    for (land, other), row in out.items():
        gnd = other.endswith(" GND") or other.split(".")[0] == land.split(".")[0]
        if row.keys() & {"reference", "reference_mm"} and (why := unsupported(row, gnd)):       # lands() asks it again of every place that it measures in the fields
            raise ValueError(f"{path.name}: {land} to {other}, {row['mm']:g} mm, {why}")
    return out


def lands(rows, named, least=None):
    """Problems at the lands of VREF: the nearest of each net and kind of copper, each pad by itself. ``least`` is the accepted row for the ball fields, mm."""
    near = {}
    for p in rows:
        if p["land"] and (p["outside"] or p["mm"] <= LAND + EPS):
            key = p["own"], p["other"], p["net"], p["outside"]
            near[key] = min(near.get(key, p), p, key=lambda q: q["mm"])
    bad, met = [], set()
    for (own, other, net, outside), p in sorted(near.items(), key=lambda i: i[1]["mm"]):
        pair = own.removeprefix("pad "), other.removeprefix("pad ") if p["kind"] == "pad" else f"{other} {net}"
        row = named.get(pair) if (p["kind"] == "pad" if outside else p["kind"] != "pad" or net == "GND") else None
        if row:
            met.add(pair)
        if not row:
            bad.append(f"{text(p)}. A land of VREF needs more than {f'{WIDTHS:g} there too' if outside else f'{LAND:.2f} mm, or a name in {NAMED.name}'}")
        elif not outside and (why := unsupported(row, net == "GND")):
            bad.append(f"{text(p)}. The name in {NAMED.name} {why}")
        elif p["mm"] < row["mm"] - EPS:
            bad.append(f"{text(p)}. {NAMED.name} names {row['mm']:g} mm")
        elif not outside and (least is None or p["mm"] < least - EPS):
            bad.append(f"{text(p)}. Named, but no accepted row {ROW} of docs/WAIVERS.md allows it" + (f", it allows {least:g} mm" if least else ""))
    return bad + [f"{NAMED.name} names {a} beside {b}, but there is no gap to judge" for a, b in named if (a, b) not in met]


def main():
    if __package__:
        from . import limits
    else:
        import limits
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    rows, length, bad, answered = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb))
    if length:
        for key, what in (("total", "track of DDR_VREF"), ("all", "of it at 4 widths or less from a net"), ("signal", "from a signal"), ("quiet", "from GND or +1V35_VCC_DRAM")):
            print(f"{sum(length[key]):6.2f} mm {what}: {length[key][0]:.2f} in the ball fields, {length[key][1]:.2f} outside")
    named = names()
    bad = bad + lands(rows, named, limits.waived(ROOT).get(ROW))
    for p in worst(p for p in rows if p["land"] and (p["outside"] or p["mm"] <= LAND + EPS)):
        print("a land of VREF:", text(p))
    for (land, other), row in named.items():
        there = row.get("reference_mm")
        print(f"named: {land} to {other}, {row['mm']:g} mm" + (f". Reference board: {f'{there:g} mm, ' if there else ''}{row['reference']}" if "reference" in row else ""))
    for line in answered:
        print("answered:", line)
    for line in bad:
        print("ERROR", line)
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
