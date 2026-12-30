"""Loop inductance from U8 to its first capacitors on the real copper: the figures under waivers 19 and 20 (docs/WAIVERS.md).

    PYTHONPATH=<rea-hardware>/src python tools/rescope/u8_loop.py [board.kicad_pcb] [--cell 0.15]

Loop: supply pin of U8, copper of +5V or +5V1, capacitor taken as a short, GND copper, pin 8 of U8. The parts themselves are not in it.
Model: the face of U8 and the two inner layers under it, copper of every net, as sheets without resistance on a square grid (at 1 ns the field stays
out of the copper). Each cell edge is a flat conductor with its partial inductances, each via a round one. A layer on another net takes no net current
but carries eddy currents, which lower the inductance. "Not counted" leaves such layers out: the upper bound.
The part outside a window of 6 x 5 mm is cut off. tools/test_u8_loop_6l.py compares a straight strip with the microstrip formula.
The spike is L x 5.75 A / 1 ns. The nanosecond is assumed, TI publishes no edge time. So this compares places of a capacitor, it does not predict a peak.
"""
import argparse
import math
from pathlib import Path

import numpy as np
from scipy import linalg
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from shapely import Point, affinity, box, contains_xy, prepare, unary_union

if __package__:
    from . import bulk_place
    from .u8_capacitors import BOARD
else:
    import bulk_place
    from u8_capacitors import BOARD

PEAK_A, EDGE_NS = {"normal": 1.4, "limit": 5.75}, 1.       # TPS63802 SLVSEU9D p6; the edge is assumed
# Capacitor: (supply pin, how much nearer TI's drawing has it, docs/WAIVERS.md)
CAPS = {"C45": ("U8.10", .385), "C46": ("U8.6", .245)}
RETURN = "U8.8"
OWN_VIA_MM = 1.             # a GND via this near to the middle of the capacitor's GND land belongs to it and moves with it


def flat(n, h, dz):
    """nH between two h x h cells (mm) with a parallel sheet current, by offset in cells. 1/r over both areas, through their autocorrelation."""
    g, w = np.polynomial.legendre.leggauss(24)
    u = np.r_[(g - 1) / 2 * h, (g + 1) / 2 * h]
    weight = np.r_[w, w] / 2 * h * (h - abs(u))
    fine = (np.arange(800) + .5) / 400 * h - h
    fine_weight = h / 400 * (h - abs(fine))
    out = np.empty((n, n))
    for i in range(n):
        for j in range(n):
            a, b = (fine, fine_weight) if max(i, j) < 2 and dz < h else (u, weight)
            out[i, j] = (b[:, None] * b[None] / np.sqrt((a + i * h)[:, None] ** 2 + (a + j * h)[None] ** 2 + dz * dz)).sum()
    return out / h ** 2 * .1        # u0 / 4 pi = 0.1 nH/mm


def upright(z1, l1, z2, l2, d):
    """nH between two vertical wires from z1 and z2, l1 and l2 long, d apart (Neumann). mm."""
    f = lambda x: x * math.asinh(x / d) - math.hypot(x, d)  # noqa: E731
    a = z2 - z1
    return .1 * (f(a + l2) - f(a + l2 - l1) - f(a) + f(a - l1))


def loop(layers, vias, window, terminals, h):
    """nH between two terminals. layers: [(depth mm, {net: copper})], vias: [(x, y, drill, net)], terminals: [[(net, shape, layer)]], each one a node."""
    x0, y0, x1, y1 = window
    nx, ny = round((x1 - x0) / h), round((y1 - y0) / h)
    X, Y = x0 + (np.arange(nx) + .5) * h, y0 + (np.arange(ny) + .5) * h
    GX, GY = np.meshgrid(X, Y, indexing="ij")
    node, net = {}, []
    for k, (_, copper) in enumerate(layers):
        for name, shape in copper.items():
            prepare(shape)
            for i, j in zip(*np.nonzero(contains_xy(shape, GX, GY))):
                if (k, i, j) not in node:
                    node[k, i, j] = len(net)
                    net.append(name)
    flats = [(way, k, i, j, a, b) for (k, i, j), a in node.items() for way, (di, dj) in enumerate(((1, 0), (0, 1)))
             if (b := node.get((k, i + di, j + dj))) is not None and net[a] == net[b]]
    wires = []
    for vx, vy, drill, name in vias:
        i, j, last = int((vx - x0) // h), int((vy - y0) // h), None
        for k, (depth, _) in enumerate(layers):
            near = [(math.hypot(X[p] - vx, Y[q] - vy), node[k, p, q]) for p in range(max(0, i - 2), min(nx, i + 3)) for q in range(max(0, j - 2), min(ny, j + 3))
                    if (k, p, q) in node and net[node[k, p, q]] == name]
            if near and min(near)[0] < .25:
                if last:
                    wires.append((vx, vy, last[0], depth - last[0], last[1], min(near)[1], drill / 2))
                last = depth, min(near)[1]
    root = list(range(len(net)))
    ends = []
    for terminal in terminals:
        cells = [a for name, shape, k in terminal for (l, i, j), a in node.items() if l == k and net[a] == name and shape.covers(Point(X[i], Y[j]))]
        if len({net[a] for a in cells}) < len({t[0] for t in terminal}):
            raise ValueError(f"No copper at {[t[0] for t in terminal]}")
        for a in cells:
            root[a] = cells[0]
        ends.append(cells[0])
    flats_a = np.array([f[:4] for f in flats])
    L = np.zeros((len(flats) + len(wires),) * 2)
    depth = [d for d, _ in layers]
    table = {(p, q): flat(max(nx, ny) + 1, h, depth[q] - depth[p]) for p in range(len(depth)) for q in range(p, len(depth))}
    for way in 0, 1:
        for p in range(len(depth)):
            for q in range(len(depth)):
                a, b = (np.nonzero((flats_a[:, 0] == way) & (flats_a[:, 1] == k))[0] for k in (p, q))
                if len(a) and len(b):
                    L[np.ix_(a, b)] = table[min(p, q), max(p, q)][abs(flats_a[a, 2][:, None] - flats_a[b, 2]), abs(flats_a[a, 3][:, None] - flats_a[b, 3])]
    for a, v in enumerate(wires, len(flats)):
        for b, w in enumerate(wires, len(flats)):
            d = math.hypot(v[0] - w[0], v[1] - w[1])
            L[a, b] = upright(v[2], v[3], w[2], w[3], d if d > .02 else v[6])
    pairs = np.array([(root[f[4]], root[f[5]]) for f in flats] + [(root[w[4]], root[w[5]]) for w in wires])
    _, part = connected_components(csr_matrix((np.ones(len(pairs)), pairs.T), (len(net),) * 2), False)
    start, stop = ends[:2]
    if part[start] != part[stop]:
        raise ValueError("The loop is open")
    fixed, free = {part[stop]: stop}, {}
    for a in range(len(net)):
        if root[a] == a and fixed.setdefault(part[a], a) != a:
            free[a] = len(free)
    A = np.zeros((len(pairs), len(free)))
    for e, (p, q) in enumerate(pairs):
        if p != q:
            for a, sign in (p, 1), (q, -1):
                if a in free:
                    A[e, free[a]] += sign
    L[np.diag_indices(len(L))] *= 1 + 1e-9
    half = linalg.solve_triangular(linalg.cholesky(L, lower=True, overwrite_a=True), A, lower=True, overwrite_b=True)
    G = half.T @ half
    G[np.diag_indices(len(G))] += 1e-12 * np.trace(G) / len(G)
    drive = np.zeros(len(free))
    drive[free[start]] = 1
    return float(np.linalg.solve(G, drive)[free[start]])


def depths(stack, face):
    """The face of U8 and the two copper layers under it: [(name, mm)] between the facing surfaces. stack: [(name, mm, is copper)] from F to B."""
    out, z = [], 0.
    for name, thick, copper in stack if stack[0][0] == face else stack[::-1]:
        if copper:
            out.append((name, z))
        z += thick if name != face else 0.
    return out[:3]


def measure(board, fills, stack, cap, h, near=0., other=True, ground=False):
    """nH of the loop of one capacitor. near: moved towards U8 with its GND vias. other=False leaves out inner copper that is not GND. ground: GND plane right below U8."""
    pads = {f"{p.ref}.{p.num}": p for p in board.pads}
    pin, back = pads[CAPS[cap][0]], pads[RETURN]
    sign = math.copysign(1, pin.x - pads[f"{cap}.1"].x)
    face = next(layer for layer in (board.copper[0], board.copper[-1]) if pin.on(layer))
    x = sorted((pads[f"{cap}.1"].x, back.x))
    window = (x[0] - 1.9, back.y - 2.65, x[1] + 1.2, back.y + 2.35) if sign > 0 else (x[0] - 1.2, back.y - 2.65, x[1] + 1.9, back.y + 2.35)
    moved = [(pads[f"{cap}.{n}"].net, affinity.translate(pads[f"{cap}.{n}"].geom(), sign * near)) for n in (1, 2)]
    layers = []
    names = {v for v in (p.net for p in board.pads) if v} | {f[1] for f in fills if f[1]}
    every = {net: bulk_place.copper(board, fills, net) for net in names}
    for k, (name, z) in enumerate(depths(stack, face)):
        copper = {net: c for net in names if (c := every[net].get(name)) is not None and c.intersects(box(*window)) and (k == 0 or other or net == "GND")}
        copper = {net: c.intersection(box(*window)) for net, c in copper.items()}
        if k == 1 and ground:
            copper = {"GND": box(*window)}
        if k == 0:
            for net, land in moved:
                copper[net] = unary_union([copper[net], land]) if net in copper else land
        layers.append((z, copper))
    land = pads[f"{cap}.2"]
    own = lambda v: v.net == "GND" and math.hypot(v.x - land.x, v.y - land.y) < OWN_VIA_MM  # noqa: E731
    vias = [(v.x + (sign * near if own(v) else 0), v.y, v.drill, v.net) for v in board.vias if box(*window).covers(Point(v.x, v.y))]
    return loop(layers, vias, window, [[(pin.net, pin.geom(), 0)], [("GND", back.geom(), 0)], [(net, land, 0) for net, land in moved]], h)


def stackup(path):
    """[(name, mm, is copper)] in the board file, from F.Cu to B.Cu."""
    from rea_hardware import sexpr as sx
    rows = [(str(row[1]), sx.num(sx.child(row, "thickness")), sx.value(sx.child(row, "type")) == "copper")
            for row in sx.children(sx.child(sx.child(sx.load(path), "setup"), "stackup"), "layer") if sx.child(row, "thickness")]
    copper = [i for i, r in enumerate(rows) if r[2]]
    return rows[copper[0]:copper[-1] + 1]


def main():
    from rea_hardware import routing
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    cli.add_argument("--cell", type=float, default=.15)
    args = cli.parse_args()
    board = routing.load(args.pcb, args.pcb.with_suffix(".kicad_pro"))
    fills, stack = routing.filled_zones(args.pcb), stackup(args.pcb)
    for cap, (_, nearer) in CAPS.items():
        for name, how in {"as built": {}, "inner copper on other nets not counted": dict(other=False), "with a GND plane right below U8": dict(ground=True)}.items():
            whole = measure(board, fills, stack, cap, args.cell, **how)
            step = 4 * args.cell        # whole cells: a part of a cell would move the edge of the land by a cell or not at all
            extra = (whole - measure(board, fills, stack, cap, args.cell, step, **how)) / step * nearer
            print(f"{cap}, {name}: loop {whole:.2f} nH, {extra:.3f} nH of it from the last {nearer} mm: "
                  + ", ".join(f"{extra * a / EDGE_NS:.2f} V at {a} A" for a in PEAK_A.values()), flush=True)


if __name__ == "__main__":
    main()
