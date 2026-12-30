"""Noise that the switch nodes of U2 put into the 2.4 GHz feed, from the copper of a board file.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/lx_coupling.py board.kicad_pcb

Known: 3 MHz (AXP313A v1.0 p10 and p18, typical, no tolerance), sensitivities and highest input (AMPAK AP6212 p9 and p10).
Assumed: linear edges of 1, 2 or 5 ns from 0 to 5.36 V, 5 dB noise figure (3 to 8). Two cases, because the current of a node at 2.4 GHz is unknown:
high: current as on a matched line along the feed, all nodes in step, every harmonic at its envelope, the antenna returns half of the voltage (6 dB,
the limit of its sheet). low: electric coupling only, nodes and harmonics add as power, nothing returns.
Not calculated: ringing of the nodes, the field of the coils LP2 and LP3, noise over the supply, and what the antenna itself picks up.
"""
import argparse
from math import log10, pi, sqrt
from pathlib import Path

import numpy as np
from shapely import LineString, Point, unary_union

from rea_hardware import routing
from rea_hardware.quasitem import C0, EPS0, _axis, _energy

FEED, NODES = "/Wi-Fi BT AP6212/RF_LINE", [f"Net-(U2-LX{i})" for i in (1, 2, 3)]
FS, SWING, RISES = 3e6, 5.36, (1e-9, 2e-9, 5e-9)
BAND, CHANNEL, OHM, BACK = 2.4e9, 20e6, 50., .5      # the lower band edge has the strongest harmonics
FIGURE = (3., 5., 8.)
REACH = 25.                                          # mm. At 2 mm the switch nodes came out up to 0.3 dB too low
GAPS = np.array([.1, .15, .2, .26, .35, .5, .75, 1., 1.5, 2., 3., 5., 8., 12., 25.])


def section(stack, gap, other=1., width=.122, mask=.01, mask_dk=3.8, resolution=12, box=None):
    """(Cm F/mm, Lm H/mm, C of the feed F/mm, ohm of the node) of the feed beside wide copper on the same face.

    box: mm of free space round the lines. It grows with the gap, twice as much changes the result by less than 1 %. Until 30 Dec 2026 it was 15 h + 1, 2.1 mm:
    too small from 0.5 mm of gap on. Checked against a way without a box in tools/test_line_coupling_6l.py."""
    h, dk = stack.gaps[0]
    t = stack.cu_t["F.Cu"]
    far, a, b = box or 20 + 10 * gap, width, width + gap
    x = _axis([-far, -mask, 0, a, a + mask, b - mask, b, b + other, b + other + mask, b + other + far], h / resolution)
    y = _axis([0, h, h + mask, h + t, h + t + mask, h + t + far], h / resolution)
    X, Y = np.meshgrid(x, y)
    metal = (Y >= h - 1e-9) & (Y <= h + t + 1e-9)
    feed, node = (metal & (X >= p - 1e-9) & (X <= q + 1e-9) for p, q in ((0, a), (b, b + other)))
    cx, cy = np.meshgrid((x[:-1] + x[1:]) / 2, (y[:-1] + y[1:]) / 2)
    near = ((cx > -mask) & (cx < a + mask)) | ((cx > b - mask) & (cx < b + other + mask))
    er = np.where(cy < h, dk, np.where((cy < h + mask) | (near & (cy < h + t + mask)), mask_dk, 1.))

    def matrix(e):
        def energy(v1, v2):
            bc = np.full_like(X, np.nan)
            bc[0, :] = 0
            bc[feed], bc[node] = v1, v2
            return float(_energy(x, y, e, bc).sum()) * EPS0 * 1e-3
        c1, c2 = energy(1, 0), energy(0, 1)
        m = (energy(1, 1) - c1 - c2) / 2
        return np.array([[c1, m], [m, c2]])
    c, air = matrix(er), matrix(np.ones_like(er))
    ind = np.linalg.inv(air) / (C0 * 1e3) ** 2
    return -c[0, 1], ind[0, 1], c[0, 0], sqrt(ind[1, 1] / c[1, 1])


def table(stack):
    rows = np.array([section(stack, g) for g in GAPS])
    return lambda gap: [float(np.exp(np.interp(np.log(max(gap, GAPS[0])), np.log(GAPS), np.log(rows[:, k])))) for k in range(4)]


def copper(board, net):
    shapes = [LineString((t.a, t.b)).buffer(t.w / 2) for t in board.tracks if t.net == net and t.layer == "F.Cu"]
    shapes += [p.geom() for p in board.pads if p.net == net and p.on("F.Cu")]
    return unary_union(shapes + [z[2] for z in board.zones if z[1] == net and z[0] == "F.Cu"])


def beside(board, step=.02):
    """For each node: smallest gap, feed within 0.5 mm, and the gaps along the feed as (mm, gap)."""
    tracks = [t for t in board.tracks if t.net == FEED]
    if not tracks or any(t.layer != "F.Cu" for t in tracks):
        raise ValueError("Expected the feed on F.Cu only")
    lands = [p.geom() for p in board.pads if p.net == FEED]
    out = {}
    for net in NODES:
        metal, rows = copper(board, net), []
        for t in tracks:
            line = LineString((t.a, t.b))
            n = max(1, round(line.length / step))
            for k in range(n):
                p = Point(line.interpolate((k + .5) / n, normalized=True))
                gap = metal.distance(p) - t.w / 2
                gap = min([gap, *(metal.distance(g) for g in lands if g.covers(p))])
                if gap <= REACH:
                    rows.append((line.length / n, gap))
        out[net] = rows
    return out


def parts(rows, per_mm):
    """(F, H per ohm) between a node and the feed, summed along the feed."""
    each = [(mm, *per_mm(gap)) for mm, gap in rows]
    return sum(e[0] * e[1] for e in each), sum(e[0] * e[2] / e[4] for e in each)


def couplings(nodes, per_mm, hz):
    """Voltage at the module for 1 V on every node: (low, high). See the assumptions above."""
    sums = [parts(rows, per_mm) for rows in nodes]
    w, cm, lm = 2 * pi * hz, sum(c for c, _ in sums), sum(m for _, m in sums)
    high = w * (cm * OHM / 2 + lm / 2 + BACK * abs(cm * OHM / 2 - lm / 2))
    return w * OHM / 2 * sqrt(sum(c * c for c, _ in sums) / 2), high, cm


def harmonic(hz, rise):
    """Peak voltage of the harmonics near hz, envelope of a trapezoid with linear edges."""
    return 2 * SWING * FS / (pi ** 2 * hz ** 2 * rise)


def noise_dBm(coupling, rise, hz=BAND):
    lines = CHANNEL / FS
    return 10 * log10((coupling * harmonic(hz, rise)) ** 2 / 2 / OHM * lines * 1e3)


def floor(figure):
    return -174 + 10 * log10(CHANNEL) + figure


def loss(noise, figure):
    return 10 * log10(1 + 10 ** ((noise - floor(figure)) / 10))


def low(cm, c_feed, rise):
    """At 3 MHz: peak to peak into an open feed, peak of the edges and first harmonic into 25 ohm."""
    return SWING * cm / (cm + c_feed), cm * SWING / rise * OHM / 2, 2 * pi * FS * cm * 2 * SWING / pi * OHM / 2


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", type=Path)
    args = cli.parse_args()
    board = routing.load(args.pcb, args.pcb.with_suffix(".kicad_pro"))
    per_mm = table(board.stack)
    c_feed = per_mm(1.)[2] * sum(t.length for t in board.tracks if t.net == FEED)
    for g in (.15, .26, .35, .5):
        c, ind, _, ohm = per_mm(g)
        print(f"gap {g:.2f} mm: Cm {c * 1e15:.3f} fF/mm, Lm {ind * 1e12:.2f} pH/mm, node {ohm:.1f} ohm")

    def show(name, nodes):
        *cases, cm = couplings(nodes, per_mm, BAND)
        a, e, h = low(cm, c_feed, RISES[0])
        print(f"{name}: Cm {cm * 1e15:.2f} fF, node to module {20 * log10(cases[0]):.1f} to {20 * log10(cases[1]):.1f} dB at 2.4 GHz")
        print(f"   3 MHz: {a * 1e3:.1f} mVpp into an open feed. Into 50 ohm: edges of 1 ns {e * 1e3:.2f} mV, first harmonic {h * 1e6:.0f} uV")
        for rise in RISES:
            n = [noise_dBm(k, rise) for k in cases]
            print(f"   {rise * 1e9:.0f} ns: {n[0]:.1f} to {n[1]:.1f} dBm in 20 MHz, sensitivity loss {loss(n[0], FIGURE[1]):.1f} to {loss(n[1], FIGURE[1]):.1f} dB"
                  f" (noise figure 8 to 3 dB: {loss(n[0], FIGURE[2]):.1f} to {loss(n[1], FIGURE[0]):.1f})")
    found = beside(board)
    print("thermal noise with a figure of 3, 5, 8 dB: " + ", ".join(f"{floor(f):.0f}" for f in FIGURE) + " dBm in 20 MHz")
    for net, rows in found.items():
        near = sum(mm for mm, gap in rows if gap <= .5)
        show(f"{net}, smallest gap {min((g for _, g in rows), default=9):.3f} mm, {near:.2f} mm within 0.5 mm", [rows])
    show("ALL NODES", list(found.values()))
    for mm in (2.23, 2.87):
        for gap in (.15, .26, .5, 1.):
            show(f"one node, {mm} mm at {gap} mm", [[(mm, gap)]])


if __name__ == "__main__":
    main()
