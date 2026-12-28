"""Copper between the 5 V converter U8 and its first two capacitors: the condition of waivers 19 and 20 (docs/WAIVERS.md).

    PYTHONPATH=<rea-hardware>/src python tools/rescope/u8_capacitors.py [board.kicad_pcb]

The owner allows 2.00 mm of track from U8 to C45 and C46 only if the copper from each capacitor to U8 is at least 0.8 mm wide, narrower only
as far as the pad of U8 requires, and there are ground vias at pin 8 of U8 and at each of the two capacitors (docs/BRIEF.md, 28 Dec).

Width: a disc of 0.8 mm must be able to roll from the land of the capacitor to the pad of U8 inside the copper of the net on the face U8 sits
on. Lands, tracks, vias and the refilled pours count together. Pins 6 and 10 are corner pads, with nothing of U8 beside them on their outer
side, so 0.8 mm copper can reach them. The pad itself is 0.25 mm wide: the wide copper has to touch it over at least that. A way around, more
than 0.8 mm outside the straight strip between the two lands, does not count.
Via: a GND via within MAX_VIA_MM of the land centre, joined to the land by GND copper on the same face that is JOINT_MM wide all the way, and
joined to a GND pour on an inner layer. Each of the three lands needs its own.

The length is not judged here. local_power.py measures it on a track. The plated hole of a via inside the wide copper is not taken off its width.
"""
import argparse
from itertools import product
import math
from pathlib import Path

from shapely import Point, unary_union

if __package__:
    from . import bulk_place
else:
    import bulk_place

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
WIDTH_MM = 0.8                                  # docs/BRIEF.md, owner decision 1
# "At" a pin has no number in the decision. 1.0 mm from land centre to via centre is the project's limit for a ground via at a shunt
# (clamps.max_return_mm, rea/clamps-6l.json) and at a bulk capacitor (bulk_place.MAX_VIA_MM)
MAX_VIA_MM = 1.0
# The decision has no number for the copper from land to via either. 0.25 mm is the track width of GND's net class "Power" in the project file, and
# pin 8 of U8 is itself 0.25 mm wide, so wider copper cannot be asked at its end. Two thinner strips side by side do not add up
JOINT_MM = 0.25
WAYS = {"C45": ("+5V", "U8.10", "C45.1"), "C46": ("+5V1", "U8.6", "C46.1")}
GROUNDS = ("U8.8", "C45.2", "C46.2")
EPS = 1e-3


def pieces(shape):
    return [g for g in getattr(shape, "geoms", [shape]) if not g.is_empty]


def contact(wide, pad):
    """How broad the wide copper meets a land: the longer side of their common area."""
    best = 0.
    for part in pieces(wide.intersection(pad.buffer(EPS))):
        if part.area > 0:
            ring = list(part.minimum_rotated_rectangle.exterior.coords)
            best = max(best, math.dist(ring[0], ring[1]), math.dist(ring[1], ring[2]))
    return best


def narrow_side(pad):
    ring = list(pad.minimum_rotated_rectangle.exterior.coords)
    return min(math.dist(ring[0], ring[1]), math.dist(ring[1], ring[2]))


def joined(copper, chip, cap):
    """Does copper of WIDTH_MM lead from land to land, and touch each one broadly enough?"""
    lane = unary_union([chip, cap]).convex_hull.buffer(WIDTH_MM)
    for centres in pieces(copper.intersection(lane).buffer(-(WIDTH_MM / 2 - EPS / 2), quad_segs=32)):
        wide = centres.buffer(WIDTH_MM / 2 - EPS / 2, quad_segs=32)
        if all(contact(wide, land) >= min(WIDTH_MM, narrow_side(land)) - .01 for land in (chip, cap)):
            return True
    return False


def widest(copper, chip, cap):
    """Width of the way that is there, for the report. The disc only has to arrive, how it meets the lands is not judged."""
    lane = copper.intersection(unary_union([chip, cap]).convex_hull.buffer(WIDTH_MM))
    low, high = 0., 2 * WIDTH_MM
    while high - low > .01:
        mid = (low + high) / 2
        if any(p.buffer(mid / 2 + EPS).intersects(chip) and p.buffer(mid / 2 + EPS).intersects(cap) for p in pieces(lane.buffer(-mid / 2, quad_segs=32))):
            low = mid
        else:
            high = mid
    return low


def ground_vias(board, copper, fills, land, face):
    """The GND vias at one land."""
    near = copper.intersection(Point(land.x, land.y).buffer(MAX_VIA_MM + 1))
    wide = [g.buffer(JOINT_MM / 2, quad_segs=32) for g in pieces(near.buffer(-(JOINT_MM / 2 - EPS), quad_segs=32))]    # where a disc of JOINT_MM can roll
    own = [g for g in wide if contact(g, land.geom()) >= JOINT_MM - .01]
    planes = [g for layer, net, g, *_ in fills if net == "GND" and layer in board.copper[1:-1]]
    out = []
    for i, v in enumerate(board.vias):
        at, ring = Point(v.x, v.y), Point(v.x, v.y).buffer(v.size / 2)
        if (v.net == "GND" and face in board.span(v) and math.dist((v.x, v.y), (land.x, land.y)) <= MAX_VIA_MM + 1e-6
                and any(g.covers(at) for g in own) and any(g.intersects(ring) for g in planes)):
            out.append(i)
    return out


def check(board, fills):
    """(measured rows, problems)."""
    pads, rows, bad = {f"{p.ref}.{p.num}": p for p in board.pads}, {}, []
    wanted = {pin: net for net, *pins in WAYS.values() for pin in pins} | dict.fromkeys(GROUNDS, "GND")
    if wrong := [f"{pin} on {net}" for pin, net in wanted.items() if pin not in pads or pads[pin].net != net]:
        return rows, [f"not on the board: {', '.join(wrong)}"]
    face = next(layer for layer in (board.copper[0], board.copper[-1]) if pads["U8.10"].on(layer))
    if away := [pin for pin in wanted if not pads[pin].on(face)]:
        return rows, [f"{', '.join(away)} not on {face}, the face of U8: copper of 0.8 mm does not pass a via"]
    for ref, (net, pin, cap) in WAYS.items():
        copper = bulk_place.copper(board, fills, net)[face]
        chip, land = pads[pin].geom(), pads[cap].geom()
        ok = joined(copper, chip, land)
        rows[ref] = dict(net=net, face=face, width_mm=widest(copper, chip, land), ok=ok)
        if not ok:
            bad.append(f"{net}: the copper from {cap} to {pin} is under {WIDTH_MM} mm wide, or meets a land on less than the land's own width. Widest way {rows[ref]['width_mm']:.2f} mm")
    ground = bulk_place.copper(board, fills, "GND").get(face)
    found = {pin: ground_vias(board, ground, fills, pads[pin], face) for pin in GROUNDS}
    for pin, vias in found.items():
        rows[pin] = dict(vias=len(vias), nearest_mm=min((math.dist((board.vias[i].x, board.vias[i].y), (pads[pin].x, pads[pin].y)) for i in vias), default=None))
        if not vias:
            bad.append(f"GND: no via to an inner GND pour at {pin}, within {MAX_VIA_MM} mm of its centre and joined to it by copper {JOINT_MM} mm wide")
    if all(found.values()) and not any(len(set(pick)) == len(GROUNDS) for pick in product(*found.values())):
        bad.append(f"GND: {', '.join(GROUNDS)} share a via, each needs its own")
    return rows, bad


def main():
    from rea_hardware import routing
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    rows, bad = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb))
    for ref, row in rows.items():
        print(ref, ", ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in row.items()))
    for line in bad:
        print("ERROR", line)
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
