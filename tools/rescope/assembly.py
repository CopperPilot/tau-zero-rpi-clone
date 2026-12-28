"""Hold the gaps between fitted surface-mount parts, body plus lands, by package class.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/assembly.py [board.kicad_pcb]

Chip to BGA, chip to QFN: the smallest gaps on the working H616 reference board, docs/fab/assembly-gaps/README.md. JLCPCB recommends
1.0 mm. BGA to BGA: the routed SoC and DRAM cluster, 1.985 mm against 2.0; the reference has 1.21. Draft D2 in docs/WAIVERS.md.
Every other pair: JLCPCB's table, https://jlcpcb.com/help/article/minimum-spacing-for-smd-components, updated 9 Sep 2026.

Sizes and classes come from rea/critical.json. rea/assembly-bodies.json adds the parts that have none there. The table has no row for
connectors, switches, crystals, inductors or tantalum capacitors, so that file names the row used and why. A fitted part without a body
or class is reported and fails. Test points are bare copper. DP40 has only plated holes, and the table is for SMD parts.
"""
import argparse
import json
from pathlib import Path

from shapely import STRtree, box, unary_union
from shapely.affinity import rotate, translate

from rea_hardware import kicad, routing, sexpr as sx, smd_spacing

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
BODIES = ROOT / "rea/assembly-bodies.json"
CHIPS = {"0201", "0402", "0603", "0805", "1206"}
CHIP_BGA_MM, CHIP_QFN_MM, BGA_BGA_MM = .45, .49, 1.985
EPS = 1e-6


def limit(a, b):
    kinds = {a, b}
    if kinds & CHIPS and "BGA" in kinds:
        return CHIP_BGA_MM
    if kinds & CHIPS and "QFN" in kinds:
        return CHIP_QFN_MM
    return BGA_BGA_MM if kinds == {"BGA"} else smd_spacing._minimum(a, b)


def too_close(a, b, gap):
    return gap < limit(a, b) - EPS


def bodies():
    return json.loads(BODIES.read_text())["parts"]


def codes(pcb):
    """Supplier code of each footprint."""
    out = {}
    for fp in sx.children(sx.load(pcb), "footprint"):
        fields = {str(p[1]).strip('"'): str(p[2]).strip('"') for p in sx.children(fp, "property")}
        out[fields["Reference"]] = fields.get("LCSC") or None
    return out


def shapes(pcb):
    """({side: [(ref, class, shape)]}, fitted surface-mount parts without a body or class)."""
    profile = json.loads((ROOT / "rea/critical.json").read_text())["bodies"]
    extra, code = bodies(), codes(pcb)
    sides, unknown = smd_spacing.body_shapes(pcb, sizes={r: v["size_mm"] for r, v in profile.items()},
                                             classes={r: v["spacing_class"] for r, v in profile.items() if v.get("spacing_class")})
    fitted = {f.ref: f for f in kicad.load_board(pcb).footprints}
    lands, missing = {}, []
    for p in routing.load(pcb).pads:
        if p.on(fitted[p.ref].layer):
            lands.setdefault(p.ref, []).append(p.geom())
    for ref in unknown:
        f, row = fitted[ref], extra.get(code[ref])
        if ref.startswith("TP") and code[ref] is None:
            continue
        if row is None:
            missing.append(ref)
            continue
        x0, y0, x1, y1 = row["body_mm"]
        # KiCad stores a footprint on the bottom mirrored in y.
        body = box(x0, y0, x1, y1) if f.side == "top" else box(x0, -y1, x1, -y0)
        body = translate(rotate(body, -f.rot, origin=(0, 0)), f.x, f.y)
        sides[f.side].append((ref, row["spacing_class"], unary_union([body, *lands[ref]])))
    return sides, sorted(missing)


def pairs(sides):
    """Pairs under their limit, the narrowest first."""
    out = []
    for side, parts in sides.items():
        tree = STRtree([g for _, _, g in parts])
        for i, (ref, a, shape) in enumerate(parts):
            for j in tree.query(shape.buffer(2).envelope):
                other, b, geom = parts[j]
                gap = shape.distance(geom)
                if j > i and too_close(a, b, gap):
                    out.append(dict(refs=sorted([ref, other]), side=side, gap_mm=round(gap, 4), limit_mm=limit(a, b)))
    return sorted(out, key=lambda p: (p["gap_mm"], p["refs"]))


def measure(pcb):
    sides, missing = shapes(pcb)
    return pairs(sides), missing


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    found, missing = measure(cli.parse_args().pcb)
    for p in found:
        print("FAIL {0[0]}-{0[1]} {1}: {2} mm, at least {3}".format(p["refs"], p["side"], p["gap_mm"], p["limit_mm"]))
    print(f"{len(found)} pairs too close, no body or class: {missing or 'none'}")
    raise SystemExit(bool(found or missing))
