"""JLCPCB's limits at the holes of parts, at lands and mask openings, and the three that board.critical measured with jlc_hdi on the ten-layer board:
slot rings, drill edges and BGA land-to-track gaps.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/process_checks.py [board.kicad_pcb]

jlc_hdi accepts only JLC's ten-layer HDI stacks, so it cannot run on JLC06101H-1080B, and neither board.jlc_6l nor
board.via_lands measures those three. The parts that do not depend on the stack are called from the same pipeline module.
Copper of another net near a plated hole of a part, slots too: 0.28 mm to a track on the faces, 0.3 mm to tracks, vias and fills on the inner layers. Measured
from the hole as drawn, not from its ring: on an inner layer the ring may be gone. JLCPCB does not say whether it means the finished or the drilled hole.
KiCad has both as rules of the .kicad_dru; this check does not depend on that file and has the vias, which KiCad's rule leaves out. Zones must be filled.
Limits: section "process" of rea/critical-limits.json.
"""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path

from shapely import LineString, Point, STRtree, box
from shapely.affinity import rotate, translate

from rea_hardware import routing
from rea_hardware import sexpr as sx
from rea_hardware.gates import GateResult, hdi

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def limits():
    return json.loads((ROOT / "rea/critical-limits.json").read_text())["process"]["values"]


FACES = ("F.Cu", "B.Cu")
BALLS = {"U4", "U5", "U9"}      # JLCPCB lets a track come to 0.09 mm "locally for BGA pads", which the DRC holds. U1 and UD1 have bga_trace_gap_mm
REACH = .6      # mm: gaps up to this are measured, so that the least gap is known on a good board too


def mask_margins(pcb):
    """How far the mask opening of each pad reaches over its land, mm, in the order of routing.load(pcb).pads"""
    root = sx.load(pcb)
    whole = sx.num(sx.child(sx.child(root, "setup"), "pad_to_mask_clearance"))
    own = lambda item, other: other if (m := sx.child(item, "solder_mask_margin")) is None else sx.num(m)
    return [own(pad, own(fp, whole)) for fp in sx.children(root, "footprint") for pad in sx.children(fp, "pad")]


def hole(pad):
    return LineString(pad.slot_centerline()) if pad.slot_length else Point(pad.x, pad.y)


def land(pad):
    """(shape, radius to add round it): exact at round corners, where Pad.geom() is a box"""
    r = {"circle": min(pad.w, pad.h) / 2, "oval": min(pad.w, pad.h) / 2, "roundrect": min(pad.w, pad.h) * (pad.corner_ratio or 0.), "rect": 0.}.get(pad.shape)
    if r is None or pad.has_padstack or pad.drill_offset != (0., 0.):
        return pad.geom(), 0.
    x, y = pad.w / 2 - r, pad.h / 2 - r
    core = box(-x, -y, x, y) if x > 1e-9 and y > 1e-9 else LineString([(-x, -y), (x, y)]) if max(x, y) > 1e-9 else Point(0, 0)
    return translate(rotate(core, -pad.rot, origin=(0, 0)), pad.x, pad.y), r


def line(track):
    return LineString([track.a, track.b])


def hole_copper(board, fills):
    """[(mm, "REF.PIN", net, layer)] of the copper of another net within REACH of the wall of a plated part hole, nearest first"""
    holes, found = [(p, hole(p)) for p in board.pads if p.kind == "thru_hole" and p.drill], {}
    for layer in board.copper:
        face = layer in FACES
        copper = [(line(t), t.w / 2, t.net) for t in board.tracks if t.layer == layer]
        if not face:
            copper += [(Point(v.x, v.y), v.size / 2, v.net) for v in board.vias] + [(shape, 0., net) for on, net, shape, *_ in fills if on == layer]
        tree, wide = STRtree([c[0] for c in copper]), max((c[1] for c in copper), default=0.)
        for pad, wall in holes:
            for i in tree.query(wall, predicate="dwithin", distance=pad.drill / 2 + wide + REACH):
                shape, r, net = copper[i]
                mm, key = wall.distance(shape) - pad.drill / 2 - r, (f"{pad.ref}.{pad.num}", net, layer)
                if (not pad.net or net != pad.net) and mm < REACH:
                    found[key] = min(mm, found.get(key, mm))
    return sorted((round(mm, 4), *key) for key, mm in found.items())


def near_pairs(shapes):
    """[(mm, i, j)] of [(shape, radius)] within REACH of each other, nearest first"""
    tree, wide = STRtree([s for s, _ in shapes]), max((r for _, r in shapes), default=0.)
    out = []
    for i, (shape, r) in enumerate(shapes):
        for j in tree.query(shape, predicate="dwithin", distance=r + wide + REACH):
            if i < j and (mm := shape.distance(shapes[j][0]) - r - shapes[j][1]) < REACH:
                out.append((mm, i, int(j)))
    return sorted(out)


def small_lands(board, least):
    """[("REF.PIN", width, length)] of SMD lands under `least` in either direction, without the ball lands, which have their own row"""
    out = []
    for p in board.pads:
        if p.kind != "smd" or not (p.on("F.Cu") or p.on("B.Cu")) or p.ref in BALLS or p.ref in limits()["bgas"]:
            continue
        w, h = p.w, p.h
        if p.shape == "custom":      # w and h are those of its anchor
            (a, b, c, *_) = p.geom().minimum_rotated_rectangle.exterior.coords
            w, h = math.dist(a, b), math.dist(b, c)
        if min(w, h) < least - 1e-6:
            out.append((f"{p.ref}.{p.num}", round(w, 4), round(h, 4)))
    return out


def parts(board, cfg, fills, margins, res):
    """JLCPCB's limits at part holes, SMD lands and mask openings"""
    name = lambda p: f"{p.ref}.{p.num}"
    holes = [p for p in board.pads if p.kind in ("thru_hole", "np_thru_hole") and p.drill]
    res.metrics["part_holes"] = sum(p.kind == "thru_hole" for p in holes)
    if not res.metrics["part_holes"]:
        res.error("No plated part hole found: DP40, HDMI1, TYPEC1 and TYPEC2 have some")
    if bare := set(board.copper) - set(FACES) - {on for on, *_ in fills}:
        res.error(f"No fill on {', '.join(sorted(bare))}: fill the zones first")
    least = res.metrics["least_mm"] = {}      # up to REACH, the figures for rea/evidence/fabrication.md
    near = hole_copper(board, fills)
    limit = lambda layer: cfg["hole_track_mm" if layer in FACES else "hole_inner_copper_mm"]
    for mm, pad, net, layer in near:
        least.setdefault(f"part hole to copper, {layer}", (mm, pad, net))
    bad = res.metrics["part_hole_to_copper_mm"] = [row for row in near if row[0] < limit(row[3]) - 1e-6]
    for mm, pad, net, layer in bad:
        res.error(f"[requirement] {mm} mm from the hole to copper of {net or 'no net'} on {layer}, JLCPCB asks {limit(layer)} mm", pad)
    rings = sorted(((min(p.w, p.h) - p.drill) / 2, name(p)) for p in holes if p.kind == "thru_hole" and not p.slot_length)
    least["ring of a round part hole"] = rings[:1]
    for ring, where in rings:
        if ring < cfg["slot_ring_mm"] - 1e-6:
            res.error(f"[requirement] {ring:.4f} mm part ring, JLCPCB asks {cfg['slot_ring_mm']} mm", where)
        elif ring < cfg["slot_ring_target_mm"] - 1e-6:
            res.warn(f"[recommendation] {ring:.4f} mm part ring, JLCPCB recommends {cfg['slot_ring_target_mm']} mm", where)

    def judge(what, rows, limit):
        """rows: (mm, where), nearest first"""
        least[what] = rows[:1]
        for mm, where in rows:
            if mm < limit - 1e-6:
                res.error(f"[requirement] {mm:.4f} mm {what}, JLCPCB asks {limit} mm", where)

    judge("between the holes", [(mm, f"{name(holes[i])}, {name(holes[j])}") for mm, i, j in near_pairs([(hole(p), p.drill / 2) for p in holes])], cfg["hole_hole_mm"])
    # KiCad's hole_to_hole leaves out every slot (drc_test_provider_hole_to_hole.cpp of 10.0: "Slots are generally milled _after_ drilling, so we ignore them").
    # It does not leave out pairs on one net. Tried with 10.0.4, bores 0.05 mm apart: round holes, plated or not, and vias are found, a plated slot is not.
    # JLCPCB's page: "Plated slot is made by drill tools."
    tree, wide = STRtree([Point(v.x, v.y) for v in board.vias]), max((v.drill / 2 for v in board.vias), default=0.)
    rows = [(hole(p).distance(Point(v.x, v.y)) - (p.drill + v.drill) / 2, f"{name(p)}, via at ({v.x:.3f}, {v.y:.3f})")
            for p in holes for v in (board.vias[i] for i in tree.query(hole(p), predicate="dwithin", distance=p.drill / 2 + wide + REACH))]
    judge("between the hole of a part and the bore of a via", sorted(rows), cfg["via_part_hole_mm"])
    small = res.metrics["small_lands"] = small_lands(board, cfg["land_mm"])
    for ref in sorted({where.rsplit(".", 1)[0] for where, *_ in small}):
        rows = [row for row in small if row[0].rsplit(".", 1)[0] == ref]
        res.error(f"[requirement] {len(rows)} lands under {cfg['land_mm']} x {cfg['land_mm']} mm, least {min(min(r[1:]) for r in rows)} mm", ref)
    for layer in board.copper:
        tracks = [(line(t), t.w / 2, t.net) for t in board.tracks if t.layer == layer]
        tree, wide = STRtree([t[0] for t in tracks]), max((t[1] for t in tracks), default=0.)
        rows = {}
        for p in board.pads:
            if p.kind == "np_thru_hole" or not p.on(layer) or p.ref in BALLS or p.ref in cfg["bgas"]:
                continue
            shape, r = land(p)
            for i in tree.query(shape, predicate="dwithin", distance=r + wide + REACH):
                wire, half, net = tracks[i]
                if net != p.net or not net:
                    mm, where = shape.distance(wire) - r - half, f"{name(p)}, {net}"
                    rows[where] = min(mm, rows.get(where, mm))
        judge(f"between a land and a track on {layer}", sorted((mm, where) for where, mm in rows.items()), cfg["pad_track_mm"])
    for face in FACES:
        smd = [p for p in board.pads if p.kind == "smd" and p.on(face)]
        judge(f"between the lands on {face}", [(mm, f"{name(smd[i])}, {name(smd[j])}") for mm, i, j in near_pairs([land(p) for p in smd]) if smd[i].net != smd[j].net], cfg["land_land_mm"])
        tracks = [(line(t), t.w / 2, t.net) for t in board.tracks if t.layer == face]
        tree, wide = STRtree([t[0] for t in tracks]), max((t[1] for t in tracks), default=0.)
        rows = []
        for p, margin in zip(board.pads, margins, strict=True):
            if p.on(face) and p.kind != "np_thru_hole":
                shape, r = land(p)
                rows += sorted((shape.distance(tracks[i][0]) - r - margin - tracks[i][1], f"{name(p)}, {tracks[i][2]}")
                               for i in tree.query(shape, predicate="dwithin", distance=r + margin + wide + REACH) if tracks[i][2] != p.net)[:1]
        judge(f"from the mask opening to a track on {face}", sorted(rows), cfg["mask_track_mm"])
        # JLCPCB's page says "neighboring traces". Fills and via lands are our stricter reading.
        other = [(shape, 0., net) for on, net, shape, *_ in fills if on == face] + [(Point(v.x, v.y), v.size / 2, v.net) for v in board.vias]
        tree, wide = STRtree([c[0] for c in other]), max((c[1] for c in other), default=0.)
        rows = {}
        for p, margin in zip(board.pads, margins, strict=True):
            if p.on(face) and p.kind != "np_thru_hole":
                shape, r = land(p)
                for i in tree.query(shape, predicate="dwithin", distance=r + margin + wide + REACH):
                    if other[i][2] != p.net:
                        mm, where = shape.distance(other[i][0]) - r - margin - other[i][1], f"{name(p)}, {other[i][2]}"
                        rows[where] = min(mm, rows.get(where, mm))
        judge(f"from the mask opening to a fill or via land on {face}", sorted((mm, where) for where, mm in rows.items()), cfg["mask_track_mm"])


def check(board, cfg, fills, margins):
    res = GateResult("board.process", "electrical", "Slot rings, drill edges, BGA land gaps, part holes, lands and mask openings")
    hdi._plated_slots(board, res)
    hdi._slot_rings(board, res)
    for row in res.metrics["plated_slot_rings"]:  # the pipeline value is a constant, so hold it to ours as well
        if row["minimum_mm"] < cfg["slot_ring_mm"] - 1e-8 and not any(f.where == row["pad"] and f.severity == "error"
                                                                       for f in res.findings):
            res.error(f"[requirement] {row['minimum_mm']} mm plated slot ring below {cfg['slot_ring_mm']} mm", row["pad"])
    if not res.metrics["plated_slot_rings"]:
        res.error("No plated slot found: HDMI1, TYPEC1 and TYPEC2 have some")
    pads = [p for p in board.pads if p.kind == "smd" and (p.on("F.Cu") or p.on("B.Cu"))]
    hdi.drill_edges(board, pads, STRtree([p.geom() for p in pads]), res)
    parts(board, cfg, fills, margins, res)
    risk = res.metrics["bga_trace_gap_mm"] = {}
    for ref, count in cfg["bgas"].items():
        balls = [p for p in pads if p.ref == ref]
        faces = {face for p in balls for face in ("F.Cu", "B.Cu") if p.on(face)}
        if len(balls) != count or any(p.shape != "circle" for p in balls) or len(faces) != 1:
            res.error(f"Expected {count} round lands on one face, found {len(balls)}", ref)
            continue
        tracks = [t for t in board.tracks if t.layer in faces]
        lines = [LineString([t.a, t.b]) for t in tracks]
        tree = STRtree(lines)
        reach = max((t.w for t in tracks), default=0) / 2 + cfg["bga_trace_gap_mm"]
        for p in balls:
            at = Point(p.x, p.y)
            gap = min((at.distance(lines[i]) - (p.w + tracks[i].w) / 2
                       for i in tree.query(at, predicate="dwithin", distance=p.w / 2 + reach)
                       if not p.net or tracks[i].net != p.net), default=1)
            if gap < cfg["bga_trace_gap_mm"] - 1e-8:
                risk[f"{ref}.{p.num}"] = round(gap, 7)
    if risk:
        res.error(f"[heuristic] {len(risk)} BGA lands closer than {cfg['bga_trace_gap_mm']} mm to a track", ", ".join(sorted(risk)[:8]))
    return res


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    result = check(routing.load(pcb), limits(), routing.filled_zones(pcb), mask_margins(pcb))
    print(json.dumps(asdict(result), indent=1, default=str))
    raise SystemExit(result.status not in ("PASS", "WARN"))
