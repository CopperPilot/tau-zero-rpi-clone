"""Longest gap in the GND plane next to each line of the SD card and of the radio's SDIO.

    PYTHONPATH=<rea-hardware>/src:tools python tools/rescope/sd_plane.py [board.kicad_pcb]

H616 Hardware Design Guide V1.0 section 2.9, Card (PDF p18): "the reference plane of the signal lines is complete". It gives no length and does not
say GND. The limits are what the reference board has (Kononenko-K H616_DDR3, 4 layers, card lines on both faces, GND under all of them), read with the
same ruler, exits of the vias counted: clock 0.43 mm, CMD 0.86, D0 and D1 none, D2 0.52, D3 0.79.
D0 and D1 have no via there. Where ours change the layer, the exit of their own via may be as long as that of the clock there, 0.43 mm.
The limits of the SDIO lines are our own choice (30 Dec 2026), taken from the SD card lines of the reference board: the guide has no such line for
SDIO (section 2.10), and the reference has no radio on it.

The nearest plane counts: In1 for F.Cu, In3 for In2, In4 for B.Cu. In2 also has In1, 0.3 mm away instead of 0.09: what is missing in both is shown, and
does not excuse a gap. A line on In3 lies 0.09 mm from In2 and 0.3 mm from In4: where a zone of In2 is beside it, that one counts, and only where In2 has
none, In4 does. A gap over a supply plane is named with that supply. Zones must be filled.
"""
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
import sys

from shapely import LineString, Point, line_merge, unary_union

from rea_hardware import routing

ROOT = Path(__file__).resolve().parents[2]
NEAR = {"F.Cu": "In1.Cu", "In2.Cu": "In3.Cu", "In3.Cu": "In2.Cu", "In4.Cu": "In3.Cu", "B.Cu": "In4.Cu"}
ELSE = {"In3.Cu": "In4.Cu"}      # counts where the nearest layer has no zone
FAR = {"In2.Cu": "In1.Cu"}
# Both sides of the series resistor. A board without the resistors of 30 Dec has no TF_ and UW1_ nets.
LINES = {"SD CLK": ("SDC0_CLK", "Net-(U1B-PF2)"), **{f"SD {n}": (f"SDC0_{n}", f"TF_{n}") for n in ("CMD", "D0", "D1", "D2", "D3")},
         "SDIO CLK": ("WL_SDIO_CLK", "Net-(U1B-PG0)"), **{f"SDIO {n}": (f"WL_SDIO_{n}", f"UW1_{n}") for n in ("CMD", "D0", "D1", "D2", "D3")}}
LIMIT = {"CLK": .43, "CMD": .86, "D0": 0., "D1": 0., "D2": .52, "D3": .79}
EXIT = .43
SUM = {"CLK": 2.03, "CMD": 1.30, "D0": 0., "D1": 0., "D2": 1.81, "D3": 2.67}      # all gaps of the line there: shown, no limit
READ = .01      # the figures above are read to 0.01 mm


@dataclass
class Gap:
    mm: float
    layer: str
    at: tuple
    own_via: bool
    both: float      # of it without GND on the far neighbour as well
    over: dict = field(default_factory=dict)      # {supply: mm}


def pieces(shape):
    shape = line_merge(shape) if shape.geom_type == "MultiLineString" else shape
    return [g for g in getattr(shape, "geoms", [shape]) if g.geom_type == "LineString" and g.length > 1e-4]


def beside(planes, layer, near):
    """{net: its copper that counts for a line on this layer}"""
    first = {net: shape for (on, net), shape in planes.items() if on == near.get(layer)}
    if layer not in ELSE:
        return first
    taken = unary_union(list(first.values()))
    second = {net: shape.difference(taken) for (on, net), shape in planes.items() if on == ELSE[layer]}
    return {net: unary_union([d[net] for d in (first, second) if net in d]) for net in first | second}


def measure(board, fills, lines=None, near=None):
    """{line: (length of its track, [Gap], longest first)}"""
    near, planes = near or NEAR, defaultdict(list)
    for layer, net, shape, *_ in fills:
        planes[layer, net].append(shape)
    planes = {key: unary_union(shapes) for key, shapes in planes.items()}
    out = {}
    for name, nets in (lines or LINES).items():
        total, gaps = 0., []
        for layer in dict.fromkeys(t.layer for t in board.tracks if t.net in nets):
            run = unary_union([LineString((t.a, t.b)) for t in board.tracks if t.net in nets and t.layer == layer and tuple(t.a) != tuple(t.b)])
            total += run.length
            copper, far = beside(planes, layer, near), FAR.get(layer)
            for gap in pieces(run.difference(copper.get("GND", Point()))):
                middle = gap.interpolate(.5, normalized=True)
                over = {net or "no net": gap.intersection(shape).length for net, shape in copper.items() if net != "GND"}
                gaps.append(Gap(gap.length, layer, (round(middle.x, 2), round(middle.y, 2)),
                                any(v.net in nets and gap.distance(Point(v.x, v.y)) < .3 for v in board.vias),
                                gap.difference(planes.get((far, "GND"), Point())).length, {n: mm for n, mm in over.items() if mm > .05}))
        out[name] = total, sorted(gaps, key=lambda g: -g.mm)
    return out


def failures(found):
    """{line: its gaps over the limit}. A line without any track is one, too."""
    bad = {}
    for name, (total, gaps) in found.items():
        limit = LIMIT[name.split()[-1]]
        over = [g for g in gaps if g.mm > (max(limit, EXIT) if g.own_via else limit) + READ]
        if over or not total:
            bad[name] = over
    return bad


def main():
    pcb = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
    found = measure(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb))
    bad = failures(found)
    for name, (total, gaps) in found.items():
        print(f"{'FAIL' if name in bad else 'ok':5}{name:9} {total:5.1f} mm, longest gap {gaps[0].mm if gaps else 0:.2f}, reference {LIMIT[name.split()[-1]]:.2f}; "
              f"all gaps {sum(g.mm for g in gaps):.2f}, reference {SUM[name.split()[-1]]:.2f}")
        for g in bad.get(name, ()):
            supply = ", ".join(f"{net} {mm:.2f}" for net, mm in sorted(g.over.items(), key=lambda r: -r[1]))
            print(f"         {g.mm:6.2f} mm on {g.layer:6} at {g.at}" + (f", over {supply}" if supply else "") + (", own via" if g.own_via else "")
                  + (f", {g.both:.2f} of it without In1 GND too" if g.layer in FAR else ""))
    print("The limits of the SDIO lines are our own choice, taken from the SD card lines of the reference board. Neither the guide nor that board has one for SDIO.")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
