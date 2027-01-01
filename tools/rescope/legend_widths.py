"""JLCPCB prints no legend line under 0.15 mm safely, and the plot cuts the legend at lands and holes. Two rules:

    PYTHONPATH=<rea-hardware>/src:tools python tools/rescope/legend_widths.py [board.kicad_pcb] [--zip gerbers.zip]

  - Every shape on F.SilkS and B.SilkS is drawn at least 0.15 mm wide. The DRC looks at text only.
  - With the zip: every pin 1 mark still shows ink at least 0.15 mm thick on the plot, and each part with a direction has one, or a dot on the board itself.
The dots of rea/tau-zero-rpi-clone.legend.json are held whole by the gate fab.package. This adds the marks inside the footprints.
Limit: https://jlcpcb.com/capabilities/pcb-capabilities, "Minimum Line Width", 0.15 mm, read on 1 Jan 2027.
"""
import argparse
from dataclasses import asdict
import json
import math
from pathlib import Path
import zipfile

from shapely import Point, Polygon, get_parts, maximum_inscribed_circle

from jlc_preview import SYMMETRIC
from rea_hardware import kicad, routing, sexpr as sx
from rea_hardware.gates import GateResult
from rea_hardware.gates.legend import exposures
from rea_hardware.gates.sourcing import lcsc_of

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
MARKS = ROOT / "rea/tau-zero-rpi-clone.legend.json"
LIMIT = .15
SHAPES = ("line", "circle", "arc", "poly", "rect", "curve")
# Two equal ends by the maker's sheet: jlc_preview.SYMMETRIC, and these, which the preview still lists to be looked at
NO_DIRECTION = {**SYMMETRIC,
                "C970028": "bidirectional clamp, drawn so between pins 1 and 2: TechPublic TPESD0P2RF-02LS p1",
                "C2905641": "bidirectional clamp, '1-Line Bi-directional TVS Diode': Amazing Microelectronic AZ5825-01F p1"}
ELSEWHERE = {"J1"}          # its mark is held by j1_marks.py


def shapes(pcb):
    """[(ref or "board", kind, side, width, filled, place, ink as drawn or None)] of both legend layers, board coordinates"""
    root, out = sx.load(pcb), []
    for owner in (root, *sx.children(root, "footprint")):
        ref, turn, prefix = "board", lambda x, y: (x, y), "gr"
        if owner is not root:
            ref, prefix, at = next(p[2] for p in sx.children(owner, "property") if p[1] == "Reference"), "fp", sx.child(owner, "at")
            x0, y0, angle = sx.num(at, 1), sx.num(at, 2), math.radians(sx.num(at, 3) if len(at) > 3 else 0.)
            turn = lambda x, y, x0=x0, y0=y0, c=math.cos(angle), s=math.sin(angle): (x0 + x * c + y * s, y0 - x * s + y * c)
        for kind in SHAPES:
            for item in sx.children(owner, f"{prefix}_{kind}"):
                layer = str(sx.value(sx.child(item, "layer")))
                if layer not in ("F.SilkS", "B.SilkS"):
                    continue
                point = lambda key: turn(*(sx.num(sx.child(item, key), i) for i in (1, 2)))
                width, filled, ink = sx.num(sx.child(sx.child(item, "stroke"), "width")), sx.value(sx.child(item, "fill")) in ("yes", "solid"), None
                if kind == "circle":
                    place = point("center")
                    r = math.dist(place, point("end"))
                    ink = Point(place).buffer(r + width / 2, 64)
                    if not filled and r > width / 2:
                        ink = ink.difference(Point(place).buffer(r - width / 2, 64))
                elif kind == "poly":
                    ring = Polygon([turn(sx.num(p, 1), sx.num(p, 2)) for p in sx.children(sx.child(item, "pts"), "xy")])
                    ink, place = ring.buffer(width / 2) if filled else ring.exterior.buffer(width / 2), ring.centroid.coords[0]
                else:
                    place = point("start") if sx.child(item, "start") is not None else (0., 0.)
                out.append((ref, kind, layer[0], width, filled, place, ink))
    return out


def directed(pcb):
    """Parts that need a pin 1 mark, in the footprint or as a dot on the board that stands in MARKS: all but those shown to have none.
    None needed: two lands and a part number in NO_DIRECTION, each with the maker's sheet. A new number asks for the mark again."""
    lands = {}
    for pad in routing.load(pcb).pads:
        if pad.num:
            lands.setdefault(pad.ref, set()).add(pad.num)
    out = set()
    for f in kicad.load_board(pcb).footprints:
        code, n = lcsc_of(f.fields), len(lands.get(f.ref, ()))
        bare = not code and (f.dnp or n < 2)          # not fitted, test point, hole
        if not bare and not (n == 2 and code in NO_DIRECTION) and f.ref not in ELSEWHERE:
            out.add(f.ref)
    return out


def thick(ink):
    """Widest place of the thickest piece, mm"""
    return max((maximum_inscribed_circle(p, .001).length * 2 for p in get_parts(ink) if p.area > 1e-4), default=0.)


def registered():
    """Parts whose pin 1 dot stands on the board itself. The gate fab.package holds those dots whole on the plot"""
    return {m["ref"].rsplit(".", 1)[0] for m in json.loads(MARKS.read_text())["marks"]}


def check(drawn, marked, plots=None, registered=frozenset()):
    """marked: the parts of directed(). plots: {"F": ink, "B": ink} as plotted, or None for the drawn widths alone"""
    res = GateResult("board.legend_widths", "mechanical", "Legend: width of the shapes, pin 1 marks left on the plot")
    res.metrics.update(shapes=len(drawn), plot_read=plots is not None, marks={})
    if not drawn:
        res.error("No shape found on the legend layers")
    thin = {}
    for ref, kind, side, width, filled, place, ink in drawn:
        if (thick(ink) if filled and ink is not None else width) < LIMIT - 1e-3:
            thin.setdefault((ref, side), []).append((width, kind, place))
    for (ref, side), rows in sorted(thin.items()):
        width, kind, place = min(rows)
        res.error(f"[requirement] {len(rows)} legend shapes under {LIMIT} mm on {side}.SilkS, least {width:g} mm ({kind} at {place[0]:.2f}, {place[1]:.2f})", ref)
    marks = [row for row in drawn if row[0] in marked and row[1] in ("circle", "poly")]
    for ref in sorted(marked - {row[0] for row in marks} - set(registered)):
        res.error("[requirement] no pin 1 mark: none in the footprint and no dot registered in rea/tau-zero-rpi-clone.legend.json", ref)
    for ref, kind, side, width, filled, place, ink in marks if plots is not None else []:
        mm = thick(plots[side].intersection(ink.buffer(.002)))
        res.metrics["marks"].setdefault(ref, []).append([round(mm, 3), side, *(round(v, 3) for v in place)])
        if mm < LIMIT - 5e-3:      # two boundaries of .002 mm and the .001 of the circle
            res.error(f"[requirement] pin 1 mark at {place[0]:.2f}, {place[1]:.2f}: {mm:.3f} mm of ink left on the plot, {LIMIT} asked", ref)
    return res


def read_plots(archive):
    with zipfile.ZipFile(archive) as z:
        out = {}
        for side, end in (("F", ".gto"), ("B", ".gbo")):
            name, = [n for n in z.namelist() if n.lower().endswith(end)]
            out[side] = exposures(z.read(name), side, "Legend")
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    cli.add_argument("--zip", type=Path)
    args = cli.parse_args()
    result = check(shapes(args.pcb), directed(args.pcb), args.zip and read_plots(args.zip), registered())
    print(json.dumps(asdict(result), indent=1, default=str))
    raise SystemExit(result.status != "PASS")
