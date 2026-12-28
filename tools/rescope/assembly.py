"""Hold the gaps between fitted surface-mount parts, body plus lands, by package class.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/assembly.py [board.kicad_pcb]

JLCPCB's table, https://jlcpcb.com/help/article/minimum-spacing-for-smd-components, updated 9 Sep 2026, as it is: 2.0 mm BGA to BGA,
1.0 mm a chip to a BGA or QFN. The working H616 reference board has closer chips and 2.01 mm from SoC to DRAM,
docs/fab/assembly-gaps/README.md. One board of unknown yield does not change the limits.

The table has no row for connectors, switches, crystals, inductors and tantalum capacitors. For them JLCPCB's general figure holds, 0.3 mm
"between adjacent component bodies for standard SMT assembly", https://jlcpcb.com/blog/pcb-layout-process-guide-2026-mastering-pcb-design,
21 Dec 2026, a recommendation in an article. Inductor to QFN stays stricter, 0.64 mm: the closest on the reference board is 0.635.

A gap is the smaller one of bodies and lands, so it is never larger than the gap between the bodies.
Sizes and classes come from rea/critical.json, the kinds without a row and the bodies missing there from rea/assembly-bodies.json. A fitted
part without a body or kind is reported and fails. Test points are bare copper. DP40 has only plated holes, and the table is for SMD parts.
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
NO_ROW = {"connector", "switch", "crystal", "inductor", "tantalum"}
NO_ROW_MM, INDUCTOR_QFN_MM = .3, .64
NEAR_MM = .5
EPS = 1e-6


def limit(a, b):
    if {a, b} == {"inductor", "QFN"}:
        return INDUCTOR_QFN_MM
    return NO_ROW_MM if NO_ROW & {a, b} else smd_spacing._minimum(a, b)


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
    """({side: [(ref, kind, shape)]}, fitted surface-mount parts without a body or kind)."""
    profile = json.loads((ROOT / "rea/critical.json").read_text())["bodies"]
    extra, code = bodies(), codes(pcb)
    sides, unknown = smd_spacing.body_shapes(pcb, sizes={r: v["size_mm"] for r, v in profile.items()},
                                             classes={r: v["spacing_class"] for r, v in profile.items() if v.get("spacing_class")})
    sides = {side: [(r, extra[code[r]]["kind"] if code[r] in extra else kind, g) for r, kind, g in parts] for side, parts in sides.items()}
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
        sides.setdefault(f.side, []).append((ref, row["kind"], unary_union([body, *lands[ref]])))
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
                    out.append(dict(refs=sorted([ref, other]), side=side, gap_mm=round(gap, 4), limit_mm=limit(a, b), table=not NO_ROW & {a, b}))
    return sorted(out, key=lambda p: (p["gap_mm"], p["refs"]))


def near_misses(found):
    """Failures of the table at 0.50 mm or more. They fail all the same. The number is for comparing layouts."""
    return sum(p["table"] and p["gap_mm"] >= NEAR_MM - EPS for p in found)


def measure(pcb):
    sides, missing = shapes(pcb)
    return pairs(sides), missing


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    found, missing = measure(cli.parse_args().pcb)
    for p in found:
        print("FAIL {0[0]}-{0[1]} {1}: {2} mm, at least {3}".format(p["refs"], p["side"], p["gap_mm"], p["limit_mm"]))
    table = [p for p in found if p["table"]]
    print(f"{len(found)} pairs fail, {len(table)} of them by JLCPCB's table; {near_misses(found)} of those have {NEAR_MM:.2f} mm or more. "
          f"No body or kind: {missing or 'none'}")
    raise SystemExit(bool(found or missing))
