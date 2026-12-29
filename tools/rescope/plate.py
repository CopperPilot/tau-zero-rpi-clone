"""How much the board bends when plugs and HATs push on it, and the strain that reaches the lands of U1 and UD1.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/plate.py BOARD.kicad_pcb

Our plate model, not measured: a thin elastic plate of 65 x 30 mm (Kirchhoff, rectangular elements of 1 mm with 12 degrees of freedom), held under the four screw
heads, without connectors, parts or holes. Parts make the real board stiffer, and the corners of a BGA see more than the mean of a 1 mm cell.
Thickness and places come from the board file. Two bounds: bare laminate, and copper at half of each layer. It judges nothing.

Forces: USB-C 20 N insertion and 0.75 Nm perpendicular to the plug (USB Type-C R2.5, 3.8.1.1 and 3.8.1.7, up/down). HDMI 44 N: assumed, the text is
not public. HAT: 40 contacts at 1.3 N (socket BL 6 20) and at 2.0 N (Harwin M20, the highest per contact).

Reference line: sqrt(2.35 / thickness in mm) x (1900 - 300 log10(strain rate per second)) microstrain. We have this only from an excerpt of a page of HBK
that names IPC/JEDEC-9704. We have not read the standard; its Rev A is said to set no pass or fail values. So it is a yardstick, not a limit."""
import argparse
import math
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

from rea_hardware import routing

E_FR4, E_CU, NU = 22e3, 110e3, .15             # MPa; FR-4 in bending 20 to 24 GPa, assumed
HEAD, MOUTH, RATES = 1.5, 1.7, (1e3, 5e3, 1e4)   # mm radius held by a screw, mm height of a plug over the board, microstrain per second: pressing by hand to fast (assumed)
SPACER = 16                                     # mm of the header row that a stiff spacer carries
CORNERS = (0, 0), (1, 0), (1, 1), (0, 1)


def w(x, y):
    return np.array([1, x, y, x*x, x*y, y*y, x**3, x*x*y, x*y*y, y**3, x**3*y, x*y**3])


def slopes(x, y):
    return np.array([[0, 1, 0, 2*x, y, 0, 3*x*x, 2*x*y, y*y, 0, 3*x*x*y, y**3], [0, 0, 1, 0, x, 2*y, 0, x*x, 2*x*y, 3*y*y, x**3, 3*x*y*y]])


def bend(x, y):
    return np.array([[0, 0, 0, 2, 0, 0, 6*x, 2*y, 0, 0, 6*x*y, 0], [0, 0, 0, 0, 0, 2, 0, 0, 2*x, 6*y, 0, 6*x*y], [0, 0, 0, 0, 2, 0, 0, 4*x, 4*y, 0, 6*x*x, 6*y*y]])


INV = np.linalg.inv(np.vstack([np.vstack([w(*c), slopes(*c)]) for c in CORNERS]))


class Plate:
    """Stiffness 1 Nmm. Divide deflections and curvatures by the real one."""

    def __init__(self, nx, ny, held):
        self.nx, self.ny = nx, ny
        law = np.array([[1, NU, 0], [NU, 1, 0], [0, 0, (1 - NU) / 2]])
        g = [(.5 - math.sqrt(.15), 5 / 18), (.5, 8 / 18), (.5 + math.sqrt(.15), 5 / 18)]
        one = sum(a * b * (bend(x, y) @ INV).T @ law @ (bend(x, y) @ INV) for x, a in g for y, b in g)
        self.dof = np.array([[3 * self.node(i + a, j + b) + k for a, b in CORNERS for k in range(3)] for i in range(nx) for j in range(ny)])
        self.size = 3 * (nx + 1) * (ny + 1)
        k = coo_matrix((np.tile(one.ravel(), len(self.dof)), (np.repeat(self.dof, 12, 1).ravel(), np.tile(self.dof, (1, 12)).ravel())), (self.size,) * 2).tocsc()
        self.free = np.setdiff1d(np.arange(self.size), [3 * self.node(i, j) for i, j in held])
        self.lu = splu(k[self.free][:, self.free])

    def node(self, i, j):
        return i * (self.ny + 1) + j

    def solve(self, loads):
        f = np.zeros(self.size)
        for x, y, force in loads:
            i, j = min(max(int(x), 0), self.nx - 1), min(max(int(y), 0), self.ny - 1)
            f[self.dof[i * self.ny + j]] += force * (w(x - i, y - j) @ INV)
        q = np.zeros(self.size)
        q[self.free] = self.lu.solve(f[self.free])
        return q

    def curvature(self, q, box):
        """Largest principal curvature at the middle of the cells in the box."""
        most = 0.
        for i in range(self.nx):
            for j in range(self.ny):
                if box[0] <= i + .5 <= box[2] and box[1] <= j + .5 <= box[3]:
                    kx, ky, kxy = bend(.5, .5) @ INV @ q[self.dof[i * self.ny + j]]
                    most = max(most, abs(kx + ky) / 2 + math.hypot((kx - ky) / 2, kxy / 2))
        return most


def stiffness(copper, gaps, share):
    """Thickness and plate stiffness (Nmm). share: part of each copper layer that is copper."""
    t = sum(copper) + sum(gaps)
    z, d = -t / 2, E_FR4 * t**3 / 12
    for i, cu in enumerate(copper):
        d += share * (E_CU - E_FR4) * cu * (z + cu / 2) ** 2
        z += cu + (gaps[i] if i < len(gaps) else 0)
    return t, d / (1 - NU**2)


def yardstick(t, rate):
    return math.sqrt(2.35 / t) * (1900 - 300 * math.log10(rate))


def main(pcb):
    board = routing.load(pcb)
    size = 65, 30
    pads = {}
    for p in board.pads:
        pads.setdefault(p.ref, []).append(p)
    holes = [(p.x, p.y) for r in ("H1", "H2", "H3", "H4") for p in pads[r]]
    x0, y0 = sum(x for x, _ in holes) / len(holes) - size[0] / 2, sum(y for _, y in holes) / len(holes) - size[1] / 2
    nodes = [(i, j) for i in range(size[0] + 1) for j in range(size[1] + 1)]
    held = [(i, j) for i, j in nodes if any(math.hypot(i + x0 - x, j + y0 - y) <= HEAD for x, y in holes)]
    pins = [(p.x - x0, p.y - y0) for p in pads["DP40"]]
    cx, cy = (sum(p[k] for p in pins) / len(pins) for k in (0, 1))
    middle = min(nodes, key=lambda n: math.hypot(n[0] - cx, n[1] - cy))
    spacer = [(i, j) for i, j in nodes if abs(i - cx) <= SPACER / 2 and any(abs(j - y) <= .5 for _, y in pins)]
    box = {r: (min(p.x for p in pads[r]) - x0, min(p.y for p in pads[r]) - y0, max(p.x for p in pads[r]) - x0, max(p.y for p in pads[r]) - y0) for r in ("U1", "UD1")}

    def tabs(ref, moment):
        """The moment (Nmm) of a plug as two pairs of forces, at the front and the back tabs of the shell."""
        shell = [p for p in pads[ref] if p.drill and "np" not in p.kind]
        mid = sum(p.y for p in shell) / len(shell)
        front, back = [p for p in shell if p.y < mid], [p for p in shell if p.y >= mid]
        arm = sum(p.y for p in back) / len(back) - sum(p.y for p in front) / len(front)
        return [(p.x - x0, p.y - y0, s * moment / arm / len(group)) for group, s in ((front, -1), (back, 1)) for p in group]

    st = board.stack
    copper, gaps = [st.cu_t[n] for n in st.copper], [h for h, _ in st.gaps]
    t, bare = stiffness(copper, gaps, 0)
    half = stiffness(copper, gaps, .5)[1]
    free, propped, carried = Plate(*size, held), Plate(*size, held + [middle]), Plate(*size, held + spacer)
    arm = MOUTH + t / 2
    cases = [(f"{r} plugged in, {n:g} N", free, tabs(r, n * arm)) for r, n in (("HDMI1", 44), ("TYPEC1", 20), ("TYPEC2", 20))]
    cases += [(f"plug in {r} bent up or down, 0.75 Nm", free, tabs(r, 750)) for r in ("HDMI1", "TYPEC1", "TYPEC2")]
    for each in (1.3, 2.):
        cases += [(f"HAT pressed on or pulled off, {40 * each:g} N, {how}", plate, [(x, y, each) for x, y in pins])
                  for how, plate in (("held by the screws only", free), ("one point held at the middle of the header (pulling: held down by hand)", propped),
                                    (f"stiff spacer under the middle {SPACER} mm of the header (pulling: held down by hand)", carried))]
    print(f"{Path(pcb).name}: {t:.3f} mm. **Our plate model, not measured.** Strain on the surface in microstrain, copper at half of each layer to bare laminate."
          + " Yardstick: " + ", ".join(f"{yardstick(t, r):.0f} at {r:g}/s" for r in RATES) + ".\n")
    print("| Case | U1 | UD1 | Board bends by, mm |\n|---|---|---|---|")
    for name, plate, loads in cases:
        q = plate.solve(loads)
        cell = [" to ".join(f"{1e6 * plate.curvature(q, box[r]) * t / 2 / d:.0f}" for d in (half, bare)) for r in ("U1", "UD1")]
        print(f"| {name} | {cell[0]} | {cell[1]} | {' to '.join(f'{abs(q[::3]).max() / d:.2f}' for d in (half, bare))} |")
    return 0


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("board", type=Path)
    raise SystemExit(main(cli.parse_args().board))
