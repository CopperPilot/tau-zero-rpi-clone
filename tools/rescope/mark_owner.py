"""Each pin 1 mark of the silkscreen has to lie nearer to pin 1 of its own part than to any other pin on that side.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/mark_owner.py [board.kicad_pcb] [--record legend.json]

JLCPCB: "If the silkscreen markings conflict with the rotation specified in the CPL file, the silkscreen markings take precedence by default."
https://jlcpcb.com/help/article/how-to-check-and-confirm-parts-placement-before-assembly, read on 1 Jan 2027. So a dot at a wrong pin can turn a part.
Distance: middle of the mark to the edge of the land. Pins of all parts count, also of resistors, capacitors and test points.
Marks: the dots on the board, by their row in rea/tau-zero-rpi-clone.legend.json, and the marks inside the footprints of the parts that need one, legend_widths.directed().
"""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import re
from typing import NamedTuple

from shapely import Point

from rea_hardware import routing
from rea_hardware.gates import GateResult

if __package__:
    from . import legend_widths, process_checks
else:
    import legend_widths
    import process_checks

# Shapes that look like a pin 1 mark and are none. Shown in the output
NO_PIN_1_MARK = {("TF1", "poly"): "arrow at the card mouth, 30 Dec 2026. Its pin 1 mark is the dot beside contact 1"}
EQUAL = .01     # mm. Two pins this close to even are no answer to whose mark it is
LOOK = .1       # mm. Our own choice, no published limit: with a smaller lead the eye has to judge, and the legend print shifts too


class Mark(NamedTuple):
    name: str | None        # part and pin, None for a dot without a row in the record
    side: str
    place: tuple
    reason: str = ""          # why it cannot lie better, from "no_room" in the record. It is shown and the error stays


def pin_1(ref, pads):
    """The name of pin 1. A USB-C socket: A1B12, the land its contacts A1 and B12 share; its lands 1 to 4 are at the shell"""
    nums = {p.num for p in pads if p.ref == ref}
    return f"{ref}.{next((n for n in ('A1B12', '1', 'A1') if n in nums), '1')}"


def read(pcb, record=legend_widths.MARKS):
    pads, rows = routing.load(pcb).pads, json.loads(Path(record).read_text())["marks"]
    marks, directed = [], legend_widths.directed(pcb)
    for ref, kind, side, _, filled, place, _ in legend_widths.shapes(pcb):
        if (ref, kind) in NO_PIN_1_MARK:
            continue
        reason = ""
        if ref == "board" and kind in ("circle", "poly"):
            row = next((m for m in rows if m["layer"] == side and math.dist(m["xy"], place) < .02), {})
            name, reason = row.get("ref"), row.get("no_room", "")
        elif ref in directed and kind in ("circle", "poly"):
            name = pin_1(ref, pads)
        else:
            continue
        marks.append(Mark(name, side, tuple(place), reason))
    return marks, pads


def check(marks, pads):
    res = GateResult("board.mark_owner", "mechanical", "Legend: every pin 1 mark lies nearest to its own pin 1")
    res.metrics.update({"marks": {}, "not pin 1 marks": {" ".join(k): v for k, v in NO_PIN_1_MARK.items()}})
    if not marks:
        res.error("No pin 1 mark found")
    lands = {side: [(f"{p.ref}.{p.num}", *process_checks.land(p)) for p in pads if p.num and {f"{side}.Cu", "*.Cu"} & set(p.layers)] for side in "FB"}
    for name, side, (x, y), reason in marks:
        spot = f"{side} {x:.2f}, {y:.2f}"
        if name is None:
            res.error("[requirement] a dot on the board without a row in the legend record: nobody can say whose pin 1 it marks", spot)
            continue
        if name != pin_1(name.rsplit(".", 1)[0], pads):
            res.error(f"[requirement] the record names {name} for the mark at {spot}, which is not pin 1", name)
            continue
        near = {}
        for pin, shape, r in lands[side]:
            near[pin] = min(near.get(pin, math.inf), max(shape.distance(Point(x, y)) - r, 0.))
        if name not in near:
            res.error(f"[requirement] the mark at {spot} belongs to a pin that is not on this side", name)
            continue
        own, (mm, other) = near.pop(name), min(((mm, pin) for pin, mm in near.items()), default=(math.inf, "no other pin"))
        res.metrics["marks"].setdefault(name, []).append([spot, round(own, 3), other, round(mm, 3)])
        if mm < own + EQUAL:
            res.error(f"[requirement] mark at {spot}: {own:.3f} mm to its own pin, {other} is at {mm:.3f} mm" + (f". Reason given: {reason}" if reason else ""), name)
        elif mm - own < LOOK - 1e-6:
            res.warn(f"[recommendation] look at it: mark at {spot}, {own:.3f} mm to its own pin, {other} at {mm:.3f} mm, lead under {LOOK} mm (our own choice)", name)
    return res


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=legend_widths.BOARD)
    cli.add_argument("--record", type=Path, default=legend_widths.MARKS)
    args = cli.parse_args()
    result = check(*read(args.pcb, args.record))
    print(json.dumps(asdict(result), indent=1, default=str))
    raise SystemExit(not result.ok)
