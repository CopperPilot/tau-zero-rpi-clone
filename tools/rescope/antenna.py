"""Test every layer of the ANT1 window and the AP6212 RF feed as separate requirements.

The profile holds the Johanson window in the ANT1 land frame. The Abracon antenna fitted now has the same land (rea/antenna-6l.json). It is projected through the fitted part, so the same
requirement applies wherever the antenna goes, on either face.
"""
import argparse
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from shapely import LineString, Point, box, unary_union

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import GateResult, rf_path
from rea_hardware.gates.package_keepout import _obstacles
from rea_hardware.gates.reference import filled_planes

if __package__:
    from .frame import Frame, parts
else:
    from frame import Frame, parts

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def config():
    return json.loads((ROOT / "rea/antenna-6l.json").read_text())


def orientation(board, pcb, ref, result):
    """The board edge must run along the GND side of the window, as on the Johanson board.

    rf_path accepts any side of the window on the edge, so an antenna turned by 180 degrees passed with its feed there.
    """
    spec, frame = config()["board_edge"], Frame.of(pcb, ref)
    x, y, u, v = spec["line_mm"]
    side = LineString([frame.board((x, y)), frame.board((u, v))])
    if board.outline is None or not board.outline.boundary.buffer(1e-3).covers(side):
        result.error("[RF] The GND side of the antenna window is not on the board edge", ref, spec["source"])
        return
    for pin, (net, xy) in config()["terminals"].items():
        want = spec["ground_mm"] if net == "GND" else spec["feed_mm"]
        gap = Point(frame.board(xy)).distance(side)
        if abs(gap - want) > .01:
            result.error(f"[RF] Pad {pin} lies {gap:.3f} mm from the board edge, {want} mm in the drawing", ref, spec["source"])


def straight_feed(board, net, face, width, shunts, result, patch=None):
    """Everything on the feed must lie between its fitted pads. A branch or a stub to a tuning pad is an error.

    ``patch`` is the area under the feed pins of the antenna, which loop() judges. Tracks inside it are one land, not part of the line.
    """
    fitted = [p for p in board.pads if p.net == net and f"{p.ref}.{p.num}" not in shunts]
    spots = {f"{p.ref}.{p.num}": p.geom() for p in fitted}
    within = [LineString((t.a, t.b)).buffer(t.w / 2) for t in board.tracks if t.net == net and t.layer == face and t.length > 0]
    within = [g for g in within if patch and patch.covers(g)]
    if within:
        land = unary_union(within)
        land = unary_union([land, *(p.geom() for p in board.pads if f"{p.ref}.{p.num}" in shunts and p.net == net and p.geom().intersects(land))])
        spots = {name: land if g.intersects(land) else g for name, g in spots.items()}
    tracks = [t for t in board.tracks if t.net == net and t.length > 0 and not (patch and t.layer == face and patch.covers(LineString((t.a, t.b)).buffer(t.w / 2)))]
    row = result.metrics.setdefault("feeds", {})[net] = dict(pads=sorted(f"{p.ref}.{p.num}" for p in fitted))
    if any(v.net == net for v in board.vias) or any(t.layer != face or abs(t.w - width) > 1e-7 for t in tracks):
        result.error("[RF] Feed changed width, layer or via count", net)
    lines = unary_union([LineString((t.a, t.b)) for t in tracks]) if tracks else LineString()
    lines = [g for g in getattr(lines, "geoms", [lines]) if not g.is_empty]
    stubs = []
    while True:
        ends = [c for g in lines for c in (g.coords[0], g.coords[-1])]
        loose = {c for c in ends if ends.count(c) == 1 and not any(g.covers(Point(c)) for g in spots.values())}
        cut = [g for g in lines if {g.coords[0], g.coords[-1]} & loose]
        if not cut:
            break
        stubs += cut
        lines = [g for g in lines if g not in cut]
    path, stub = unary_union(lines), sum(g.length for g in stubs)
    row.update(length_mm=round(sum(g.length for g in lines), 6), stub_mm=round(stub, 6))
    if open_pads := [name for name, g in spots.items() if not lines or g.distance(path) > 0]:
        result.error("[RF] Feed does not reach its pads", ", ".join(open_pads))
    if stub > 1e-6:
        result.error(f"[RF] {stub:.3f} mm of stub on the feed", net, "Put the tuning pad on the feed itself")
    for pin in (p for p, n in shunts.items() if n == net):
        pad, = [p for p in board.pads if f"{p.ref}.{p.num}" == pin]
        gap = pad.geom().distance(path) if lines else None
        row[pin] = gap
        if gap is None or gap > 0:
            result.error(f"[RF] Tuning pad is not on the {net} feed", pin)


def beside(pcb, nets, face):
    """The switching nets that can have a gap to the feed: those with copper on its face.

    rf_path measures gaps on the face of the antenna and calls a net without copper there an error, so that a renamed net does not go
    unseen. A net whose pads, tracks, vias and fills are all on the other outer face has the ground planes between it and the feed. A net
    that is not on the board at all stays in the list and fails there.
    """
    board = routing.load(pcb)
    known = {p.net for p in board.pads}
    here = {t.net for t in board.tracks if t.layer == face} | {p.net for p in board.pads if p.on(face)}
    here |= {v.net for v in board.vias if face in board.span(v)} | {net for layer, net, _, rule in board.zones if layer == face and not rule}
    return [net for net in nets if net in here or net not in known]


def profile(pcb):
    raw = config()
    raw.pop("shunts")
    raw.pop("fitted_shunts")
    raw.pop("board_edge")
    raw.pop("loop")
    frame = Frame.of(pcb, raw["antenna"])
    if raw["reference"] != "In1.Cu":
        raise ValueError("Expected the ground plane next to the antenna face")
    raw["isolation"]["nets"] = beside(pcb, raw["isolation"]["nets"], frame.layer)
    # The adjacent plane must be ground on either face. A power plane there leaves uncovered feed area and fails.
    raw.update(window_mm=frame.box(raw["window_mm"]),
               launch_mm={net: frame.box(area) for net, area in raw["launch_mm"].items()},
               terminals={pin: (net, frame.board(xy)) for pin, (net, xy) in raw["terminals"].items()},
               reference="In1.Cu" if frame.layer == "F.Cu" else "In4.Cu")
    return rf_path.Profile.model_validate(raw)


def patch_area(pcb, cfg, net):
    """Where the feed patch may lie: its rectangle and what joins it to the tuning pad beside the window. None for another net."""
    if net != cfg.terminals["1"][0]:
        return None
    x, y, u, v = config()["loop"]["patch_mm"]
    return box(*Frame.of(pcb, cfg.antenna).box((x, y, u, v + .25))).buffer(1e-6)


def loop(board, root, pcb, cfg, result):
    """The ground loop of the makers' drawings: long strip, slit between the two ground pins, feed patch.

    The clear window alone passed for months on boards without the strip, where the loop of the antenna was open.
    """
    spec, frame = config()["loop"], Frame.of(pcb, cfg.antenna)
    face, row, tol = frame.layer, result.metrics.setdefault("loop", {}), 1e-3
    shapes = {}
    for shape, radius, _, _, net in _obstacles(board, root, face):
        shapes.setdefault(net, []).append(shape.buffer(radius, 32) if radius else shape)
    window, side = box(*cfg.window_mm), config()["window_mm"]
    everything = unary_union([g for group in shapes.values() for g in group])
    slit = everything.intersection(box(*frame.box(spec["slit_mm"])))
    row["slit_mm2"] = round(slit.area, 6)
    if slit.area > 1e-5:
        result.error(f"[RF] {slit.area:.4f} mm2 of copper in the slit between pins 2 and 3 of the antenna", cfg.antenna, spec["source"])
    # Between the lands the makers' 0.1 mm, between our own tracks JLCPCB's row "Same-net track spacing". same_net.py measures the tracks themselves.
    lands = unary_union([p.geom() for p in board.pads if p.ref == cfg.antenna and p.net == cfg.ground]).buffer(1e-4)
    drawn = everything.intersection(box(*frame.box(spec["track_slit_mm"]))).difference(lands)
    row["track_slit_mm2"] = round(drawn.area, 6)
    if drawn.area > 1e-5:
        _, y, _, v = spec["track_slit_mm"]
        result.error(f"[RF] {drawn.area:.4f} mm2 of our own copper in the slit of {v - y:g} mm between the tracks at pins 2 and 3 of the antenna",
                     cfg.antenna, spec["track_slit_source"])
    ground = unary_union(shapes.get(cfg.ground, []))
    plane = filled_planes(root, cfg.ground, {cfg.reference}).get(cfg.reference)
    reach = spec["via_reach_mm"]
    for name, start, need in (("strip", side[1], spec["strip_vias"]), ("near", side[3], spec["near_vias"])):
        beyond = sorted((start, start - reach if name == "strip" else start + reach))
        area = window.union(box(*frame.box((side[0], beyond[0], side[2], beyond[1]))))
        pin, = [p for p in board.pads if f"{p.ref}.{p.num}" == f"{cfg.antenna}.{spec['pins'][name]}"]
        pieces = ground.intersection(area)
        piece = unary_union([g for g in getattr(pieces, "geoms", [pieces]) if g.intersects(pin.geom())])
        ends = [v for v in board.vias if v.net == cfg.ground and face in board.span(v) and cfg.reference in board.span(v)
                and beyond[0] <= frame.local((v.x, v.y))[1] <= beyond[1] and piece.intersects(Point(v.x, v.y))
                and plane is not None and plane.distance(Point(v.x, v.y)) <= v.size / 2]
        row[name + "_vias"] = len({(v.x, v.y) for v in ends})
        if row[name + "_vias"] < need:
            result.error(f"[RF] Pin {pin.num} of the antenna reaches {row[name + '_vias']} ground vias within {reach:g} mm beyond the window, "
                         f"{need} wanted" + (": the loop along the board edge is open" if name == "strip" else ""), cfg.antenna, spec["source"])
        if name == "strip":
            cuts, y = [], spec["strip_from_mm"]
            while y > start + .02:  # the pour beyond the window may begin at its side
                line = LineString([frame.board((side[0], y)), frame.board((spec["slit_mm"][2] + spec["gap_mm"] - 2 * tol, y))])
                cut = piece.intersection(line)
                ends_x = [frame.local(c)[0] for g in getattr(cut, "geoms", [cut]) if not g.is_empty for c in g.coords]
                cuts.append((round(min(ends_x), 4), round(max(ends_x), 4), round(cut.length, 4)) if ends_x else (0, 0, 0))
                y -= .05
            widths = [c[2] for c in cuts]
            row["strip_width_mm"] = [min(widths), max(widths)]
            if min(widths) < spec["strip_width_mm"] - tol:
                result.error(f"[RF] The ground strip along the board edge is {min(widths):.3f} mm wide at its narrowest, "
                             f"{spec['strip_width_mm']:g} mm wanted", cfg.antenna, spec["source"])
            elif any(abs(a - b) > 2 * tol for k in range(3) for a, b in ((min(c[k] for c in cuts), max(c[k] for c in cuts)),)):
                result.error(f"[RF] The ground strip along the board edge changes its width or place, {min(widths):.3f} to {max(widths):.3f} mm",
                             cfg.antenna, spec["source"])
    feed = unary_union(shapes.get(cfg.terminals["1"][0], []))
    want = box(*frame.box(spec["patch_mm"]))
    r = spec["patch_corner_mm"]
    missing = want.buffer(-r).buffer(r, 32).difference(feed.buffer(tol))
    row["patch_missing_mm2"] = round(missing.area, 6)
    if missing.area > .01:  # the round ends of the tracks that draw it
        result.error(f"[RF] {missing.area:.3f} mm2 of the feed patch under pins 4 and 1 missing", cfg.antenna, spec["source"])
    gap = feed.intersection(window).distance(ground.intersection(window))
    row["gap_mm"] = round(gap, 4)
    if gap < spec["gap_mm"] - tol:
        result.error(f"[RF] {gap:.3f} mm between the feed patch and the ground strip, {spec['gap_mm']:g} mm wanted", cfg.antenna, spec["source"])


def without_shunts(board, pcb, cfg, result):
    """The board with the tuning pads taken off both feeds, so the gate sees their ends. A fitted one has to lie on its feed just the same."""
    shunts, fitted, feet = config()["shunts"], config()["fitted_shunts"], parts(pcb)
    face = feet[cfg.antenna].layer
    known = []
    for pin, net in shunts.items():
        pads = [p for p in board.pads if f"{p.ref}.{p.num}" == pin]
        if len(pads) != 1 or pads[0].net != net or feet[pin.rsplit(".", 1)[0]].dnp == (pin in fitted) or not pads[0].on(face):
            result.error(f"[RF] Expected one {'fitted' if pin in fitted else 'unfitted'} tuning pad on {net}", pin)
        else:
            known.append(pin)
    for net in dict.fromkeys(shunts.values()):
        straight_feed(board, net, face, cfg.width_mm, {p: shunts[p] for p in known}, result, patch_area(pcb, cfg, net))
    return replace(board, pads=[p for p in board.pads if f"{p.ref}.{p.num}" not in known])


def screen(pcb):
    cfg = profile(pcb)
    board = routing.load(pcb)
    result = GateResult("antenna", "electrical", "AP6212 launch and feed")
    orientation(board, pcb, cfg.antenna, result)
    root = sexpr.load(pcb)
    loop(board, root, pcb, cfg, result)
    rf_path.check(without_shunts(board, pcb, cfg, result), root, cfg, result)
    layers = result.metrics["rf_path"].get("aperture", {})
    clear = (len(layers) == 6 and set(layers) == set(board.copper)
             and all(row["complete"] and row["unexpected_mm2"] == 0 for row in layers.values()))
    return asdict(result) | {"board_sha256": sha256(pcb.read_bytes()).hexdigest(), "window_clear": clear}


def measure(pcb=BOARD):
    saved = screen(pcb)
    with TemporaryDirectory() as tmp:
        copy = Path(tmp) / pcb.name
        for ext in (".kicad_pro", ".kicad_dru", ".kicad_pcb"):
            shutil.copyfile(pcb.with_suffix(ext), copy.with_suffix(ext))
        kicad.refill_zones(kicad.Project(copy.parent, copy.with_suffix(".kicad_pro"),
                                        copy.with_suffix(".kicad_sch"), copy))
        fresh = screen(copy)
    stable = all(saved[key] == fresh[key] for key in ("metrics", "status", "findings"))
    clear = stable and saved["window_clear"] and fresh["window_clear"]
    return dict(passes=clear and saved["status"] == fresh["status"] == "PASS",
                window_clear=clear, stable=stable, saved=saved, refill=fresh)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    result = measure(parser.parse_args().pcb)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passes"] else 1)
