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

from shapely import LineString, Point, unary_union

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import GateResult, rf_path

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


def straight_feed(board, net, face, width, shunts, result):
    """Everything on the feed must lie between its fitted pads. A branch or a stub to a tuning pad is an error."""
    fitted = [p for p in board.pads if p.net == net and f"{p.ref}.{p.num}" not in shunts]
    tracks = [t for t in board.tracks if t.net == net and t.length > 0]
    row = result.metrics.setdefault("feeds", {})[net] = dict(pads=sorted(f"{p.ref}.{p.num}" for p in fitted))
    if any(v.net == net for v in board.vias) or any(t.layer != face or abs(t.w - width) > 1e-7 for t in tracks):
        result.error("[RF] Feed changed width, layer or via count", net)
    lines = unary_union([LineString((t.a, t.b)) for t in tracks]) if tracks else LineString()
    lines = [g for g in getattr(lines, "geoms", [lines]) if not g.is_empty]
    stubs = []
    while True:
        ends = [c for g in lines for c in (g.coords[0], g.coords[-1])]
        loose = {c for c in ends if ends.count(c) == 1 and not any(p.geom().covers(Point(c)) for p in fitted)}
        cut = [g for g in lines if {g.coords[0], g.coords[-1]} & loose]
        if not cut:
            break
        stubs += cut
        lines = [g for g in lines if g not in cut]
    path, stub = unary_union(lines), sum(g.length for g in stubs)
    row.update(length_mm=round(sum(g.length for g in lines), 6), stub_mm=round(stub, 6))
    if open_pads := [f"{p.ref}.{p.num}" for p in fitted if not lines or p.geom().distance(path) > 0]:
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
        straight_feed(board, net, face, cfg.width_mm, {p: shunts[p] for p in known}, result)
    return replace(board, pads=[p for p in board.pads if f"{p.ref}.{p.num}" not in known])


def screen(pcb):
    cfg = profile(pcb)
    board = routing.load(pcb)
    result = GateResult("antenna", "electrical", "AP6212 launch and feed")
    orientation(board, pcb, cfg.antenna, result)
    rf_path.check(without_shunts(board, pcb, cfg, result), sexpr.load(pcb), cfg, result)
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
