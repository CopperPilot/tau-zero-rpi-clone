"""Every land, mask opening and paste opening of every part on the board against our record of it. Anything else than the record is red.

    PYTHONPATH=<rea-hardware>/src python3 tools/rescope/board_lands.py [BOARD.kicad_pcb]

The record of a part is its drawing in rea/critical.json, land_patterns, taken from the maker (judged by the pipeline's gates.lands), or, where it has none, its footprint
in the library that the board names. A land that was widened on the board alone is red until the record says so too, with its reason. The setting for all mask openings
together has to be 0. Parts are never skipped: a part without a drawing and without a library footprint is red.
"""
import json
import math
import os
from pathlib import Path
import sys

from shapely import Polygon, unary_union

from rea_hardware import sexpr as sx
from rea_hardware.gates import GateResult, lands

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
KICAD = Path(os.environ.get("KICAD10_FOOTPRINT_DIR", "/usr/share/kicad/footprints"))
LIBRARIES = {"lcsc": ROOT / "hardware/lcsc.pretty", "tau_zero": ROOT / "hardware/libs/tau_zero.pretty"}
MARGINS = ("solder_mask_margin", "solder_paste_margin", "solder_paste_margin_ratio", "solder_paste_ratio")
PLAIN = {"at", "size", "layers", "uuid", "tstamp", "net", "pinfunction", "pintype", "roundrect_rratio", "drill", "remove_unused_layers", "keep_end_layers", "zone_connect", "zone_layer_connections",
         "thermal_bridge_angle", "thermal_bridge_width", "thermal_gap", "clearance", "teardrops", "property", *MARGINS}      # the rest of a pad is compared as it stands
STEP = .001


def margins(item):
    return {k: sx.num(sx.child(item, k)) for k in MARGINS if sx.child(item, k)}


def faces(names, bottom):
    swap = {"F": "B", "B": "F"}
    return frozenset(f"{swap[n[0]]}{n[1:]}" if bottom and n[0] in swap and n[1] == "." else n for n in names)


def numbers(node):
    """A list of the file with its numbers as numbers, so that 0.10 and 0.1 are the same"""
    if isinstance(node, (list, tuple)):
        return tuple(map(numbers, node))
    try:
        return round(float(node), 4)
    except ValueError:
        return str(node)


def outline(pad, bottom):
    """The drawn copper of a custom pad, or None. Raises for a drawing that is no polygon, so that nobody takes it as read."""
    drawn = sx.child(pad, "primitives")
    if not drawn:
        return None
    shapes = []
    for item in drawn[1:]:
        if item[0] != "gr_poly" or sx.value(sx.child(item, "fill"), default="yes") not in ("yes", "solid"):
            raise ValueError(f"pad {pad[1]}: {item[0]} is not read")
        points = [(float(x), -float(y) if bottom else float(y)) for _, x, y in sx.child(item, "pts")[1:]]
        shapes.append(Polygon(points).buffer(sx.num(sx.child(item, "width")) / 2))
    return unary_union(shapes)


def pads(footprint, placed):
    """[(number, {what: value})] in the frame of the footprint, seen from its own face"""
    angle = sx.num(sx.child(footprint, "at"), 3) if placed else 0.
    bottom = placed and sx.value(sx.child(footprint, "layer")) == "B.Cu"
    common, out = margins(footprint), []
    for pad in sx.children(footprint, "pad"):
        at, size = sx.child(pad, "at"), sx.child(pad, "size")
        turn = (sx.num(at, 3) if len(at) > 3 else 0.) - angle
        x, y, w, h = map(float, (*at[1:3], *size[1:3]))
        own = common | margins(pad)
        special = sorted((numbers(c) for c in pad[4:] if isinstance(c, (list, tuple)) and c[0] not in PLAIN | {"primitives", "options"}), key=str)
        out.append((pad[1], dict(kind=f"{pad[2]} {pad[3]}", x=x, y=-y if bottom else y, w=w, h=h, turn=-turn if bottom else turn, ratio=sx.num(sx.child(pad, "roundrect_rratio")),
                                 drill=numbers(sx.child(pad, "drill") or ()), layers=faces(sx.child(pad, "layers")[1:], bottom), special=special, drawn=outline(pad, bottom),
                                 options=numbers(sx.child(pad, "options") or ("options", ("clearance", "outline"), ("anchor", "circle"))),
                                 **{k: own.get(k, 0.) for k in MARGINS})))
    return out


def same(a, b):
    """What differs between two pads"""
    half = 180. if a["drawn"] is None and a["kind"].split()[-1] != "trapezoid" and not a["special"] else 360.
    def copper(p, q):
        return (p is None) == (q is None) and (p is None or p.hausdorff_distance(q) <= 2 * STEP)

    near = {"drawn": copper, "turn": lambda p, q: abs(math.remainder(p - q, half)) < .01}
    out = []
    for k in a:
        equal = near[k](a[k], b[k]) if k in near else abs(a[k] - b[k]) <= STEP + 1e-9 if isinstance(a[k], float) else a[k] == b[k]
        if not equal:
            out.append(k)
    return out


def against_library(footprint, library):
    """What of this part differs from its library footprint"""
    have, want = pads(footprint, True), pads(library, False)
    if sorted(n for n, _ in have) != sorted(n for n, _ in want):
        yield f"other pads: {len(have)} on the board, {len(want)} in the library"
        return
    left = list(want)
    for number, pad in have:      # a number may stand on several pads: the nearest one of the library counts
        mine = min((w for w in left if w[0] == number), key=lambda w: math.dist((w[1]["x"], w[1]["y"]), (pad["x"], pad["y"])))
        left.remove(mine)
        if diff := same(pad, mine[1]):
            show = lambda v: f"{v:g}" if isinstance(v, float) else f"copper of {v.area:.3f} mm2" if hasattr(v, "area") else str(v)
            yield f"pad {number or 'without number'}: " + ", ".join(f"{k} {show(pad[k])}, record {show(mine[1][k])}" for k in diff)


def library_of(name):
    folder, _, item = name.partition(":")
    path = LIBRARIES.get(folder, KICAD / f"{folder}.pretty") / f"{item}.kicad_mod"
    return sx.load(path) if item and path.is_file() else None


def findings(root, drawings, library=library_of):
    """([what is wrong], parts judged by a drawing, parts judged by the library)"""
    bad, drawn, plain = [], set(), set()
    clearance = sx.num(sx.child(sx.child(root, "setup"), "pad_to_mask_clearance"))
    if clearance:
        bad.append(f"board setup: all mask openings are {clearance:g} mm larger than the record")
    known = {ref for d in drawings.values() for ref in d["parts"]}
    for footprint in sx.children(root, "footprint"):
        ref = sx.prop(footprint, "Reference")
        if ref in known:
            drawn.add(ref)
            continue
        plain.add(ref)
        mine = library(footprint[1])
        bad += [f"{ref}, {footprint[1]}: no drawing and no library footprint"] if mine is None else [f"{ref}, {footprint[1]}: {w}" for w in against_library(footprint, mine)]
    for name, drawing in drawings.items():
        if gone := sorted(drawing["parts"].keys() - drawn):
            bad.append(f"{name}: not on the board: {', '.join(gone)}")
        result = GateResult("lands", "electrical", name)
        lands.check(root, {name: lands.Drawing.model_validate(drawing)}, result)
        if result.status != "PASS":
            bad += [f"{name}: {f.where} {f.message}" for f in result.findings] or [f"{name}: {result.status}"]
    return bad, drawn, plain


def main():
    pcb = Path(sys.argv[1]) if len(sys.argv) > 1 else BOARD
    bad, drawn, plain = findings(sx.load(pcb), json.loads((ROOT / "rea/critical.json").read_text())["land_patterns"])
    print(*(f"FAIL {b}" for b in bad), sep="\n")
    print(f"{len(drawn)} parts against a maker's drawing, {len(plain)} against our own library footprint. {len(bad)} differ from the record")
    print(f"For those {len(plain)} parts this shows only that the board equals our library. It doesn't show that the land is right: the maker's land is compared in tools/land_makers.py and docs/fab/parts-audit.md")
    return bool(bad) or not drawn or not plain


if __name__ == "__main__":
    sys.exit(main())
