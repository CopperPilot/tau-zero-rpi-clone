"""Read the three warnings beside J1 from the board: "NOT ORANGE PI", "1 +5V" and "24 GND" (checklist R6.15, owner decision of 28 Dec, point 5).

    PYTHONPATH=<rea-hardware>/src python tools/rescope/j1_marks.py [board.kicad_pcb]

A cable or a hat for the Orange Pi Zero 2W fits J1 and has other pins, and J1 carries 5 V at its first pin. So the words must be printed at J1,
readable, and with the right pin number at the right end. Either face passes, also the one that nobody sees while plugging in: the report names
it, and README says where each mark is. KiCad itself draws the letters (pcbnew, system python3), so what is measured is the ink.

Our own choices: a warning is "at J1" within NEAR mm, and the ink keeps INK mm from every opening in the solder mask of a pad.
A part's body is its courtyard and the hull of its drawing on the Fab layer together: some drawings are only a few dots. Test points have none.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
WARNING = "NOT ORANGE PI"
ENDS = {"1 +5V": ("1", "ACC_5V"), "24 GND": ("24", "GND")}
HEIGHT, LINE = 1.0, 0.15        # mm: JLCPCB's least height and line of a text on the silkscreen
INK = 0.15                      # mm from the ink to a pad's opening, JLCPCB
NEAR = 3.0                      # mm, our own choice

READER = r"""
import json, sys
import pcbnew as k
b = k.LoadBoard(sys.argv[1])
mm = k.ToMM
FACES = ((k.F_SilkS, k.F_Mask, k.F_Fab, k.F_CrtYd, "F"), (k.B_SilkS, k.B_Mask, k.B_Fab, k.B_CrtYd, "B"))

def rings(polys):
    return [[[mm(p.x), mm(p.y)] for p in polys.Outline(i).CPoints()] for i in range(polys.OutlineCount())]

def ink(item, layer):
    s = k.SHAPE_POLY_SET()
    item.TransformShapeToPolygon(s, layer, 0, 5000, k.ERROR_OUTSIDE)
    s.Simplify()
    return rings(s)

out = {"texts": [], "bodies": [], "openings": [], "j1": {}, "outline": []}
edge = k.SHAPE_POLY_SET()
b.GetBoardPolygonOutlines(edge, True)
out["outline"] = rings(edge)
texts = [(None, d) for d in b.GetDrawings()]
for f in b.GetFootprints():
    ref = f.GetReference()
    texts += [(ref, d) for d in [*f.GetFields(), *f.GraphicalItems()]]
    for silk, mask, fab, yard, face in FACES:
        own = [ink(d, fab) for d in f.GraphicalItems() if d.GetLayer() == fab and isinstance(d, k.PCB_SHAPE)]
        out["bodies"].append({"ref": ref, "face": face, "drawn": [r for s in own for r in s], "yard": rings(f.GetCourtyard(yard))})
    for p in f.Pads():
        for silk, mask, fab, yard, face in FACES:
            if p.IsOnLayer(mask):
                out["openings"].append({"pad": ref + "." + p.GetNumber(), "face": face, "ink": ink(p, mask)})
        if ref == "J1" and p.GetNumber():
            q = p.GetPosition()
            out["j1"][p.GetNumber()] = {"net": p.GetNetname(), "xy": [mm(q.x), mm(q.y)]}
for ref, d in texts:
    if not hasattr(d, "GetShownText"):
        continue
    for silk, mask, fab, yard, face in FACES:
        if d.GetLayer() == silk:
            out["texts"].append({"ref": ref, "face": face, "text": d.GetShownText(True), "visible": bool(d.IsVisible()), "mirrored": bool(d.IsMirrored()),
                                 "height": mm(d.GetTextHeight()), "width": mm(d.GetTextWidth()), "line": mm(d.GetEffectiveTextPenWidth()),
                                 "knockout": bool(d.IsKnockout()), "ink": ink(d, silk)})
print("\n@@" + json.dumps(out))
"""


def read(board):
    """Texts on the silkscreen, bodies, pad openings, J1's pads and the outline, in board mm."""
    done = subprocess.run(["/usr/bin/python3", "-c", READER, str(board)], capture_output=True, text=True)
    if "\n@@" not in done.stdout:
        raise RuntimeError(f"pcbnew did not read {board}: {done.stderr[-500:]}")
    return json.loads(done.stdout.rsplit("\n@@", 1)[1])


def area(rings, filled=False):
    shape = unary_union([Polygon(r).buffer(0) for r in rings if len(r) > 2])
    return shape.convex_hull if filled else shape


def body(row):
    """The courtyard, and the drawing on the Fab layer, filled. A drawing alone may be much smaller than the part (UW1: three dots)."""
    return area(row["yard"]).union(area(row["drawn"], filled=True))


def judge(seen):
    """[(mark, what is measured, limit, value, passed)]."""
    rows = []
    for mark in (WARNING, *ENDS):
        def add(what, limit, value, ok, mark=mark):
            rows.append((mark, what, limit, value, bool(ok)))

        found = [t for t in seen["texts"] if " ".join(t["text"].split()) == mark and t["visible"]]
        hidden = sum(" ".join(t["text"].split()) == mark for t in seen["texts"]) - len(found)
        add("printed", "once, visible, on a silkscreen layer", f"{len(found)} visible, {hidden} hidden", len(found) == 1)
        if len(found) != 1:
            continue
        text, = found
        face, shape = text["face"], area(text["ink"])
        add("face", "readable from its own face", f"{face}.SilkS, {'mirrored' if text['mirrored'] else 'not mirrored'}", text["mirrored"] == (face == "B"))
        add("letters", f"at least {HEIGHT} mm high, line {LINE} mm, not cut out", f"{text['height']:.2f} mm, {text['line']:.2f} mm{', cut out' if text['knockout'] else ''}",
            text["height"] >= HEIGHT - 1e-6 and text["line"] >= LINE - 1e-6 and not text["knockout"])
        add("on the board", "all of it", "", not shape.is_empty and area(seen["outline"]).contains(shape))
        under = sorted(b["ref"] for b in seen["bodies"] if b["face"] == face and not b["ref"].startswith("TP") and body(b).intersects(shape))
        add("under a part", "none", ", ".join(under) or "none", not under)
        gaps = sorted((area(p["ink"]).distance(shape), p["pad"]) for p in seen["openings"] if p["face"] == face and p["ink"])
        gap, pad = gaps[0] if gaps else (float("inf"), "no pad")
        add("nearest pad opening", f"at least {INK} mm", f"{gap:.3f} mm, {pad}", gap >= INK - 1e-6)
        if mark == WARNING:
            yard = unary_union([area(b["yard"]) for b in seen["bodies"] if b["ref"] == "J1"])
            far = yard.distance(shape)
            add("distance to J1", f"at most {NEAR} mm", f"{far:.2f} mm", not yard.is_empty and far <= NEAR)
            continue
        number, net = ENDS[mark]
        pads = seen["j1"]
        end = pads.get(number, {"net": "no such pad", "xy": [1e6, 1e6]})
        add(f"J1.{number}", net, end["net"], end["net"] == net)
        far = shape.distance(Point(end["xy"]))
        other = shape.distance(Point(pads["24" if number == "1" else "1"]["xy"])) if {"1", "24"} <= set(pads) else 0
        add(f"distance to J1.{number}", f"at most {NEAR} mm, and nearer than the other end", f"{far:.2f} mm, other end {other:.2f} mm", far <= NEAR and far < other)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("board", nargs="?", type=Path, default=BOARD)
    args = parser.parse_args()
    rows = judge(read(args.board))
    for mark, what, limit, value, ok in rows:
        print(f"{'PASS' if ok else 'FAIL'}  {mark}: {what}: {value} (limit: {limit})")
    return 0 if all(r[-1] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
