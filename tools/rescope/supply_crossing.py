"""Check the lower 3.3 V bypass and the DDR-adjacent 1.8 V path on both the saved board and a freshly filled copy."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from math import dist
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from shapely import Point, box, union_all
from shapely.ops import nearest_points

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import GateResult, plane_path
from rea_hardware.gates.reference import filled_planes

if __package__:
    from .frame import Frame, layer
else:
    from frame import Frame, layer

BOARD = Path(__file__).resolve().parents[2] / "hardware/tau-zero-rpi-clone.kicad_pcb"
# Engineering reserve of twice the 0.15 mm minimum fill width past DP40.15 and DP40.16.
# In the header land frame. The contacts are midway between the rows, at DP40.17/18 and DP40.13/14.
BYPASS_WINDOW = (-11.5, -3.01, -2.5, 3.24)
BYPASS_ENDS = (("DP40.17", "DP40.18"), ("DP40.13", "DP40.14"))
BYPASS_MM = .30
# Keep at least 0.25 mm of the original 0.270 mm route between CS13 and the main 1.8 V pour near CS12.
# The window is the box of both lands plus the smallest margin of the first layout. A longer detour does not count.
TAPS = ("CS13.1", "CS12.1")
TAPS_MARGIN = .665
TAPS_MM = .25
REACH = 1.0  # mm from the tap via to a point where the required width fits


def _probe(board, fill, pin, window, width):
    """The plane point nearest the supply via of ``pin`` that clears every bore by half the required width."""
    pad, = [p for p in board.pads if f"{p.ref}.{p.num}" == pin]
    vias = [v for v in board.vias if v.net == pad.net]
    if not vias:
        raise ValueError(f"No {pad.net} via for {pin}")
    via = min(vias, key=lambda v: dist((v.x, v.y), (pad.x, pad.y)))
    bores = union_all([Point(v.x, v.y).buffer(v.drill / 2) for v in board.vias]
                      + [Point(p.x, p.y).buffer(p.drill / 2) for p in board.pads if p.drill])
    room = fill.intersection(box(*window)).difference(bores).buffer(-width / 2 - .002)
    if room.is_empty or room.distance(Point(via.x, via.y)) > REACH:
        raise ValueError(f"No {width} mm wide {pad.net} plane at the via of {pin}")
    near = nearest_points(room, Point(via.x, via.y))[0]
    return (round(near.x, 6), round(near.y, 6))


def corridors(pcb, probe=True):
    """The two required plane paths at the pins of this board.

    ``probe=False`` ends the 1.8 V path at the lands themselves, for a board whose supply vias or fill are still missing.
    """
    board, plane = routing.load(pcb), layer("In4.Cu", pcb)
    pins = {f"{p.ref}.{p.num}": (p.x, p.y) for p in board.pads}
    start, end = ([sum(v) / 2 for v in zip(*(pins[p] for p in pair), strict=True)] for pair in BYPASS_ENDS)
    header = plane_path.Corridor(net="+3V3", layer=plane, window_mm=Frame.of(pcb, "DP40").box(BYPASS_WINDOW),
                                 start_mm=start, end_mm=end, min_width_mm=BYPASS_MM)
    xs, ys = zip(*(pins[p] for p in TAPS), strict=True)
    window = (min(xs) - TAPS_MARGIN, min(ys) - TAPS_MARGIN, max(xs) + TAPS_MARGIN, max(ys) + TAPS_MARGIN)
    ends = [pins[p] for p in TAPS]
    if probe:
        fill = filled_planes(sexpr.load(pcb), "+1V8", [plane]).get(plane)
        if fill is None:
            raise ValueError(f"No +1V8 fill on {plane}")
        ends = [_probe(board, fill, p, window, TAPS_MM) for p in TAPS]
    taps = plane_path.Corridor(net="+1V8", layer=plane, window_mm=window, start_mm=ends[0], end_mm=ends[1],
                               min_width_mm=TAPS_MM)
    return {"DP40_15_16": header, "CS13_1V8": taps}


def measure(pcb=BOARD):
    def screen(path):
        result = GateResult("plane", "electrical", "Preserve +3V3 and +1V8 crossings")
        plane_path.check(routing.load(path), sexpr.load(path), required, result)
        return asdict(result) | {"board_sha256": sha256(path.read_bytes()).hexdigest()}

    required = corridors(pcb)  # the same probes before and after the refill
    original = screen(pcb)
    with TemporaryDirectory() as tmp:
        copy = Path(tmp) / pcb.name
        for ext in (".kicad_pro", ".kicad_dru", ".kicad_pcb"):
            shutil.copyfile(pcb.with_suffix(ext), copy.with_suffix(ext))
        kicad.refill_zones(kicad.Project(copy.parent, copy.with_suffix(".kicad_pro"),
                                        copy.with_suffix(".kicad_sch"), copy))
        fresh = screen(copy)
    match = original["metrics"] == fresh["metrics"]
    passed = original["status"] == fresh["status"] == "PASS" and match
    return dict(passes=passed, stable=match, saved=original, refill=fresh)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    result = measure(parser.parse_args().pcb)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passes"] else 1)
