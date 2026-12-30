"""H616 Hardware Design Guide V1.0 section 2.9: 2 line widths between a line of the SD card and any other net, GND apart.

    PYTHONPATH=<rea-hardware>/src:tools python tools/rescope/guide_space.py [board.kicad_pcb]

Edge to edge, against tracks, pads, vias and filled pours. Pads are taken with sharp corners, so a gap to a pad can be up to 0.06 mm larger than counted.
The two pieces of the clock, before and after its series resistor, count as one net. Zones must be filled.
"""
import math
from pathlib import Path
import sys

from shapely import LineString, Point, STRtree

from rea_hardware import routing

ROOT = Path(__file__).resolve().parents[2]
CLOCK = ("Net-(U1B-PF2)", "SDC0_CLK")
LINES = (*CLOCK, "SDC0_CMD", "SDC0_D0", "SDC0_D1", "SDC0_D2", "SDC0_D3", "TF_CMD", "TF_D0", "TF_D1", "TF_D2", "TF_D3")


def others(board, fills, layer):
    """[(copper, net or pad, kind)] of everything but GND on one layer"""
    rows = [(LineString([t.a, t.b]).buffer(t.w / 2), t.net, "track") for t in board.tracks if t.layer == layer]
    for p in board.pads:
        if p.on(layer):
            # DP40: the inner lands without a track are taken off (remove_unused_layers), the plated hole stays
            hole = p.ref == "DP40" and layer.startswith("In") and not any(
                t.net == p.net and t.layer == layer and min(math.dist(end, (p.x, p.y)) for end in (t.a, t.b)) < p.w / 2 for t in board.tracks)
            rows.append((Point(p.x, p.y).buffer(p.drill / 2) if hole else p.geom(), p.net or f"{p.ref}.{p.num}", f"pad {p.ref}.{p.num}"))
    rows += [(Point(v.x, v.y).buffer(v.size / 2), v.net, "via") for v in board.vias if layer in board.span(v)]
    return [r for r in [*rows, *((g, net, "fill") for level, net, g, _ in fills if level == layer and net)] if r[1] != "GND"]


def measure(board, fills, lines=LINES, step=.05):
    """{line: (length, mm of it under 2 widths, {(net, kind, layer): [mm, least gap]})}"""
    result, near = {}, {}
    for line in lines:
        own = set(CLOCK) if line in CLOCK else {line}
        total = under = 0.
        runs = {}
        for t in board.tracks:
            if t.net != line:
                continue
            if t.layer not in near:
                rows = others(board, fills, t.layer)
                near[t.layer] = rows, STRtree([r[0] for r in rows])
            rows, tree = near[t.layer]
            n = max(1, round(t.length / step))
            total += t.length
            for i in range(n):
                piece = LineString([[a + (b - a) * k / n for a, b in zip(t.a, t.b, strict=True)] for k in (i, i + 1)])
                close = {}
                for j in tree.query(piece.buffer(2.5 * t.w)):
                    copper, net, kind = rows[j]
                    gap = piece.distance(copper) - t.w / 2
                    if net not in own and gap < 2 * t.w - 1e-6:
                        close[net, kind, t.layer] = min(gap, close.get((net, kind, t.layer), math.inf))
                under += t.length / n if close else 0.
                for key, gap in close.items():
                    mm, least = runs.get(key, (0., math.inf))
                    runs[key] = [mm + t.length / n, min(gap, least)]
        result[line] = total, under, runs
    return result


def main():
    pcb = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
    board = routing.load(pcb, pcb.with_suffix(".kicad_pro"))
    for line, (total, under, runs) in measure(board, routing.filled_zones(pcb)).items():
        print(f"{line}: {total:.1f} mm, under 2 widths on {under:.1f} mm")
        for (net, kind, layer), (mm, least) in sorted(runs.items(), key=lambda r: -r[1][0]):
            print(f"   {net.split('/')[-1]:18} {kind:12} {layer:6} {mm:5.2f} mm, least gap {least:.3f}")


if __name__ == "__main__":
    main()
