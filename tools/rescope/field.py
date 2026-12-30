"""Temperature map of the whole board, steady and in time: python tools/rescope/field.py BOARD.kicad_pcb [--png MAP.png] [--cell 0.5]

Calculated, not measured. Prints the tables of TABLES.md 5d. It judges nothing: a condition above a limit is a line for README, not an error.

How: each copper layer is a grid of cells. The saved fills, tracks, lands and vias are read on pixels of 0.05 mm, and the heat a cell passes to the next
one lies between two bounds: heat that never leaves its row of pixels (least copper), and heat that spreads across the row at once (most). The middle is
used, the bounds go into the range. Layers are joined by the laminate and by each plated barrel. Both faces lose heat by natural convection and
radiation, each cell at its own temperature. Parts sit on their lands with the resistances of their data sheets.
"""
import argparse
import hashlib
import math
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import LinearOperator, cg, splu

import five_volt as fv
import thermal
from rea_hardware import routing
from rea_hardware import sexpr as sx
from rea_hardware.gates.reference import filled_contour

PIXEL = .05                                     # mm
COPPER, WALL = .37, .020                        # W/(mm K) at 85 C as in necks.py; mm of copper in a barrel
SIGMA, GRAVITY = 5.670e-14, 9.81                # W/(mm2 K4), m/s2
LIMIT = {"U1": 105, "UD1": 95, "U2": 125, "U3": 125, "U8": 125, "UW1": 125}    # C. U1: shutdown by the firmware. UD1: its case (D p44)

# C/W from the junction to the board and to the top of the case. H p57, X p10, K p5, L p5, C p85 (the chip alone, not the module), E p8 (RPW without vias
# under it, no value to the top). U3: B p2 gives 170 to the air and 130 to the case, nothing to the board. 45 is that of TI's TLV62568 in the same
# SOT23-5 (SLVSD89B, 44.5, with 191.6 to the air and 141.4 to the case; TLV62569, SLVSDG1C: 41.2, 188.2, 137.5). UD1 and TF1 have no source: LAND, their row is the lands.
LAND = .5
PACKAGE = {"U1": (15.4, 13.47), "U2": (6.82, 12.32), "U8": (23.4, 36.4), "U4": (39.5, 1.4), "UW1": (15.38, 7.16), "U6": (27.6, None),
           "U3": (45., 130.), "UD1": (LAND, 5.), "TF1": (LAND, None)}
FAN = 2.                                        # m/s, assumed: a small fan close to the board
PAD = 1.                                        # C/W between case and heatsink, assumed as in 5a
SINKS = 126., 24.                               # C/W, the two values README advises for 1.68 W

# Three sets of what is assumed: the coolest, the middle and the hottest. film: factor on the convection. spread: 0 least copper, 1 most
CORNERS = {
    "low": dict(film=1.2, emit=.95, spread=1., through=.30e-3, interface=thermal.INTERFACE, gap=3., outer=1.2),
    "middle": dict(film=1., emit=.9, spread=.5, through=.23e-3, interface=thermal.INTERFACE, gap=4., outer=1.),
    "high": dict(film=.8, emit=.8, spread=0., through=.23e-3, interface=thermal.INTERFACE_HIGH, gap=8., outer=.8),
}
CASE = 75., 36., 14.                            # mm, a closed plastic case without vents, assumed
HEAT_FR4, HEAT_COPPER, HEAT_CHIP = 1.9e-3, 3.45e-3, 1.9e-3   # J/(mm3 K)
CONNECTORS = 2.                                 # J/K of the connectors and other parts, spread over the board, assumed (0 to 4)
SLOW = 70.                                      # C, first trip of the device tree


U3_ETA = .85                                    # the least that BRINGUP 11.11 accepts; the typical curve has 94 to 96 % (B p5)
PLUG = 4.845                                    # V at TYPEC1, the lowest supported: the largest input current and so the most heat


def loads(cpu, sys_w=0., interface=thermal.INTERFACE):
    """W per part with everything of the 5.77 W of TABLES 1c in use: radio sending without a pause, SD card, USB 0.5 A, HDMI. The sum is what goes in
    at the plug less what leaves through TYPEC2 and HDMI. U2 and U3 together have the planned 80 %, so U2 gets the loss that U3 leaves."""
    rail = interface + .42                      # DRAM rail: the chip takes 0.31 A at 1.36 V (D p41)
    out, volt = cpu + sys_w + rail + .3, fv.BUCK_NOMINAL_V
    buck, usb = fv.BOARD_3V3_A * volt, fv.output()[1]
    board = (out + buck) / .8
    amps = fv.solve(PLUG, board=board)["input_A"]
    w = {"U1": cpu + sys_w + interface + .3, "UD1": .42, "U3": buck * (1 / U3_ETA - 1), "UW1": .32 * volt, "TF1": .2 * volt,
         "U8": (fv.USB_A + fv.HDMI_A) * usb * (1 / fv.PLANNING - 1), "U6": amps ** 2 * fv.EFUSE_OHM, "U4": fv.PORT_A ** 2 * fv.SWITCH_OHM}
    w["U2"] = board - out - buck - w["U3"]
    # the rest is spread over the board: contacts of the plug, copper of +5V, flash and small loads of +3V3, the reserve on +5V1
    w["copper"] = PLUG * amps - (fv.PORT_A + fv.HDMI_A) * usb + w["U4"] - sum(w.values())
    return w


# N1 with four busy cores, 1.68 W at 1008 MHz, and 2.21 W with radio or HDMI too (5a). How it divides is assumed: 80 % efficiency, DRAM chip 0.15 W
def like_n1(total):
    return {"U1": 1.19, "UD1": .15, "U2": .26, "U3": .08, "UW1": (total - 1.68) * .8, "U8": (total - 1.68) * .2}


def scenes(interface):
    full, slow = thermal.CPU["1008 MHz, speed grade 4"], thermal.CPU["480 MHz"]
    return {
        "Four busy cores, 1.68 W": like_n1(1.68),
        "The same with radio and HDMI, 2.21 W": like_n1(2.21),
        "Everything in use, 1008 MHz, SYS 0 W": loads(full, 0, interface),
        "Everything in use, 1008 MHz, SYS 1.5 W": loads(full, thermal.SYS_GUIDE, interface),
        "Everything in use, 480 MHz, SYS 0 W": loads(slow, 0, interface),
        "Everything in use, 480 MHz, SYS 1.5 W": loads(slow, thermal.SYS_GUIDE, interface),
    }


IDLE = {"U1": .55, "UD1": .1, "U2": .19, "U3": .05, "UW1": .08}   # 0.97 W of N1, division assumed


def slowed(total, speed):
    """like_n1 with the CPU at ``speed``: 1 at 1008 MHz. What U1 and U2 take above idle goes with clock x voltage squared, assumed."""
    watts = like_n1(total)
    return watts | {r: IDLE[r] + (watts[r] - IDLE[r]) * speed for r in ("U1", "U2")}


def settled(field, total, air):
    """(C at every node, speed) once the firmware has slowed the CPU down: U1 at SLOW, but the clock not below 480 MHz (assumed)."""
    low, high = thermal.CPU["480 MHz"] / thermal.CPU["1008 MHz, speed grade 4"], 1.
    for speed in (high, low):
        t = field.steady(slowed(total, speed), air)
        if (field.of(t, "U1") <= SLOW) == (speed == high):
            return t, speed
    for _ in range(7):
        speed = (low + high) / 2
        t = field.steady(slowed(total, speed), air)
        low, high = (speed, high) if field.of(t, "U1") < SLOW else (low, speed)
    return t, speed


def convection(rise, air, length, face):
    """W/(mm2 K). Horizontal plate, length = area / perimeter in mm. Up: 0.59 Ra^1/4 (Goldstein, Sparrow, Jones 1973, 200 < Ra < 1e4) and 0.54 above
    (McAdams); down: 0.27 Ra^1/4. A vertical board lies between the two faces."""
    rise = max(rise, .1)
    film = air + 273.15 + rise / 2
    k, nu = .0263 * (film / 300) ** .8, 15.9e-6 * (film / 300) ** 1.7       # W/(m K), m2/s
    ra = GRAVITY / film * rise * (length * 1e-3) ** 3 / nu ** 2 * .707
    c = .27 if face == "down" else .59 if ra < 1e4 else .54
    return c * ra ** .25 * k / (length * 1e-3) * 1e-6


def wind(speed, air, length):
    """W/(mm2 K) of air at ``speed`` m/s along a plate of ``length`` mm, laminar, mean: Nu = 0.664 Re^1/2 Pr^1/3 (textbook). A real fan is rougher and better."""
    film = (air + 273.15 + 30) / 300
    k, nu = .0263 * film ** .8, 15.9e-6 * film ** 1.7
    return .664 * (speed * length * 1e-3 / nu) ** .5 * .707 ** (1 / 3) * k / length * 1e-3


def radiation(t, air, emit):
    a, b = t + 273.15, air + 273.15
    return emit * SIGMA * (a * a + b * b) * (a + b)


class Board:
    """The copper of a board file on a grid. ``images`` [layer, y, x] is the share of copper in each pixel, 0 or 1."""

    def __init__(self, images, gaps, thick, inside, cell, barrels=(), origin=(0., 0.)):
        self.images, self.gaps, self.thick, self.cell, self.origin = images, gaps, thick, cell, origin
        self.n = n = round(cell / PIXEL)
        self.layers, self.ny, self.nx = len(images), images[0].shape[0] // n, images[0].shape[1] // n
        self.share = inside.reshape(self.ny, n, self.nx, n).mean((1, 3))
        self.inside, self.barrels = inside, barrels
        self.size = self.ny * self.nx
        self.area = float(self.share.sum()) * cell ** 2

    def at(self, x, y):
        i, j = int((y - self.origin[1]) / self.cell), int((x - self.origin[0]) / self.cell)
        return min(max(i, 0), self.ny - 1) * self.nx + min(max(j, 0), self.nx - 1)

    def links(self, spread, through):
        """(a, b, W/K) of the bare board."""
        n, cell, index, out = self.n, self.cell, np.arange(self.size).reshape(self.ny, self.nx), []
        for k, image in enumerate(self.images):
            half = sum(self.gaps[i] for i in (k - 1, k) if 0 <= i < len(self.gaps)) / 2
            sheet = np.where(self.inside, image * COPPER * self.thick[k] + half * through + 1e-12, 1e-12)       # W/K of a square pixel
            for turn in (False, True):
                s, at = (sheet.T, index.T) if turn else (sheet, index)
                part = s[:, n // 2:-(n - n // 2)]
                least = (1 / (1 / part).reshape(s.shape[0], -1, n).sum(2)).reshape(-1, n, at.shape[1] - 1).sum(1)
                most = 1 / (1 / part.reshape(-1, n, part.shape[1]).sum(1)).reshape(at.shape[0], -1, n).sum(2)
                g = least + spread * (most - least)
                out.append((k * self.size + at[:, :-1].ravel(), k * self.size + at[:, 1:].ravel(), g.ravel()))
        for k, gap in enumerate(self.gaps):
            out.append((k * self.size + index.ravel(), (k + 1) * self.size + index.ravel(), (self.share * cell ** 2 * through / gap).ravel()))
        for x, y, drill, first, last in self.barrels:
            if drill > cell:                    # the wall of a wide hole is beside the hole
                x += drill / 2 + PIXEL
            for k in range(first, last):
                height = self.gaps[k] + (self.thick[k] + self.thick[k + 1]) / 2
                out.append(([k * self.size + self.at(x, y)], [(k + 1) * self.size + self.at(x, y)], [COPPER * math.pi * (drill - WALL) * WALL / height]))
        return [np.concatenate([np.asarray(r[i]) for r in out]) for i in range(3)]


def drawn(board, root):
    """All copper of a board file: ({layer: [(net, shape)]}, [(x, y, drill, first layer, last layer)] of the plated barrels). Pads and their holes come from ``board``."""
    shapes, index, barrels = {layer: [] for layer in board.stack.copper}, {n: i for i, n in enumerate(board.stack.copper)}, []
    for zone in sx.children(root, "zone"):
        if sx.child(zone, "keepout") is not None:
            continue
        fills = list(sx.children(zone, "filled_polygon"))
        if not fills:
            raise ValueError(f"unfilled zone on {sx.zone_net(zone)}")
        for fill in fills:
            layer = sx.value(sx.child(fill, "layer"))
            shapes[layer].append((sx.zone_net(zone), filled_contour(fill, layer, sx.zone_net(zone))))
    for t in board.tracks:
        shapes[t.layer].append((t.net, sh.LineString([t.a, t.b]).buffer(t.w / 2, 4)))
    for v in board.vias:
        span = [index[n] for n in board.span(v)]
        barrels.append((v.x, v.y, v.drill, min(span), max(span)))
        for k in range(min(span), max(span) + 1):
            shapes[board.stack.copper[k]].append((v.net, sh.Point(v.x, v.y).buffer(v.size / 2, 4)))
    for p in board.pads:
        for layer in board.stack.copper:
            if p.on(layer):
                shapes[layer].append((p.net, p.geom()))
        if p.kind == "thru_hole":
            barrels.append((p.x, p.y, p.drill, 0, len(board.stack.copper) - 1))
    return shapes, barrels


def read(path, cell):
    """(Board, {ref: (face, [(cell of its lands, share)], (width, height), (x, y))}) of a board file with filled zones."""
    path = Path(path)
    board, root = routing.load(path, path.with_suffix(".kicad_pro")), sx.load(path)
    stack, holes = board.stack, []
    shapes, barrels = drawn(board, root)
    parts = {}
    for p in board.pads:
        land = p.geom()
        if p.drill:
            holes.append(sh.Point(p.x, p.y).buffer(p.drill / 2, 8))
        parts.setdefault(p.ref, []).append((land, p.on("B.Cu") and not p.on("F.Cu")))
    x0, y0, x1, y1 = board.outline.bounds
    nx, ny = (math.ceil((b - a) / cell - 1e-6) for a, b in ((x0, x1), (y0, y1)))
    n = round(cell / PIXEL)
    gx, gy = np.meshgrid(x0 + PIXEL * (np.arange(nx * n) + .5), y0 + PIXEL * (np.arange(ny * n) + .5))
    solid = sh.difference(board.outline, sh.union_all(holes))
    sh.prepare(solid)
    inside, images = sh.contains_xy(solid, gx, gy), []
    for layer in stack.copper:
        copper = sh.union_all([shape for _, shape in shapes[layer]])
        sh.prepare(copper)
        images.append((sh.contains_xy(copper, gx, gy) & inside).astype(float))
    grid = Board(images, [g[0] for g in stack.gaps], [stack.cu_t[n] for n in stack.copper], inside, cell, barrels, (x0, y0))
    bodies = {}
    for ref, lands in parts.items():
        whole, back = sh.union_all([a for a, _ in lands]), all(b for _, b in lands)
        ax, ay, bx, by = whole.bounds
        area = {}
        for land, _ in lands:
            u0, v0, u1, v1 = land.bounds        # each land on the cells it covers
            for x in np.arange(u0 + PIXEL / 2, u1, PIXEL * 2):
                for y in np.arange(v0 + PIXEL / 2, v1, PIXEL * 2):
                    if land.contains(sh.Point(x, y)):
                        area[grid.at(x, y)] = area.get(grid.at(x, y), 0) + 1
        total = sum(area.values()) or 1
        bodies[ref] = "B" if back else "F", [(c, a / total) for c, a in area.items()], (ax, ay, bx, by)
    return grid, bodies


class Field:
    """Steady and transient temperatures of a Board with its parts for one set of assumptions. ``sink``: C/W on top of U1. ``case``: closed case.
    ``fan``: m/s along the long side, on both faces."""

    def __init__(self, grid, bodies, corner, sink=None, case=False, package=PACKAGE, fan=0.):
        self.fan = fan
        self.grid, self.bodies, self.c, self.sink, self.case, self.package = grid, bodies, corner, sink, case, package
        a, b, g = grid.links(corner["spread"], corner["through"])
        self.cells = grid.layers * grid.size
        self.nodes, link = {}, [(a, b, g)]
        share = grid.share.ravel() * grid.cell ** 2
        self.open = {"F": share.copy(), "B": share.copy()}      # mm2 that lose heat
        self.top = {}                                           # {part: (mm2 of its top, face, C/W from the junction to it)}
        for ref, (jb, jc) in package.items():
            if ref not in bodies:
                continue
            face, lands, box = bodies[ref]
            x, y = (np.clip(np.minimum(at + grid.cell * np.arange(1, n + 1), high) - np.maximum(at + grid.cell * np.arange(n), low), 0, None) / grid.cell
                    for at, n, low, high in ((grid.origin[0], grid.nx, box[0], box[2]), (grid.origin[1], grid.ny, box[1], box[3])))
            under = np.outer(y, x).ravel()      # the part of each cell under the box of the lands: a small part may cover no centre of a cell
            if not (area := float(share @ under)) > 0:
                raise ValueError(f"{ref} does not lie on the board")
            if jc is not None:                  # without a value for the way to the top all heat goes into the board
                self.top[ref] = area, face, jc
                self.open[face] -= np.minimum(share * under, self.open[face])
            self.nodes[ref] = node = self.cells + len(self.nodes)
            at, part = np.array([c for c, _ in lands]) + (0 if face == "F" else (grid.layers - 1) * grid.size), np.array([s for _, s in lands])
            link.append((np.full(len(at), node), at, part / jb))
        self.shell = None
        if case:
            self.shell = self.cells + len(self.nodes)
        self.n = self.cells + len(self.nodes) + bool(case)
        self.live = np.ones(self.n, bool)
        self.live[:self.cells] = np.tile(share > .1 * grid.cell ** 2, grid.layers)         # slivers at holes and corners are left out
        a, b, g = (np.concatenate(x) for x in zip(*link))
        on = self.live[a] & self.live[b]
        a, b, g = a[on], b[on], g[on]
        k = coo_matrix((g, (a, b)), shape=(self.n, self.n)).tocsr()
        k = k + k.T
        self.k = (diags(np.asarray(k.sum(1)).ravel()) - k).tocsr()
        self.solver = None

    def source(self, watts):
        q, grid = np.zeros(self.n), self.grid
        for ref, w in watts.items():
            if not w:
                continue
            if ref == "copper":
                q[:self.cells] += w * np.tile(grid.share.ravel() / grid.share.sum(), grid.layers) / grid.layers
            elif ref in self.nodes:
                q[self.nodes[ref]] += w
            else:
                face, lands, _ = self.bodies[ref]
                for c, s in lands:
                    q[c + (0 if face == "F" else (grid.layers - 1) * grid.size)] += w * s
        return np.where(self.live, q, 0.)

    def film(self, t, air):
        """W/K of each node to the air, or to the case."""
        out, grid, c = np.zeros(self.n), self.grid, self.c
        warm, length = float(t[:self.cells][self.live[:self.cells]].mean()), grid.area / (2 * (grid.nx + grid.ny) * grid.cell)
        around = air if self.shell is None else t[self.shell]
        both = {}
        for face, start in (("F", 0), ("B", (grid.layers - 1) * grid.size)):
            local = np.where(self.live[start:start + grid.size], t[start:start + grid.size], air)
            h = c["film"] * convection(warm - air, air, length, "up" if face == "F" else "down") if self.shell is None else .028e-3 / c["gap"]
            if self.fan:
                h = max(h, wind(self.fan, air, grid.nx * grid.cell))
            both[face] = h + radiation(local, around, c["emit"])
            out[start:start + grid.size] = both[face] * self.open[face] * self.live[start:start + grid.size]
        for ref, (area, face, jc) in self.top.items():
            if ref == "U1" and self.sink is not None:
                out[self.nodes[ref]] = 1 / (jc + PAD + self.sink)
            else:
                out[self.nodes[ref]] = 1 / (jc + 1 / (area * float(both[face].mean())))
        return out

    def outside(self, t, air):
        """W/K from the case to the air: natural convection and radiation of its whole surface."""
        a, b, h = CASE
        area, rise = 2 * (a * b + h * (a + b)), float(t[self.shell]) - air
        up, down = (convection(rise, air, a * b / (2 * (a + b)), f) for f in ("up", "down"))
        return area * (self.c["outer"] * (up + down) / 2 + radiation(float(t[self.shell]), air, .9))

    def matrix(self, t, air):
        """(matrix, W/K of each node straight to the air)"""
        film = self.film(t, air)
        if self.shell is None:
            return self.k + diags(film), film
        s, row = self.shell, np.arange(self.n)
        to = coo_matrix((film, (row, np.full(self.n, s))), shape=(self.n, self.n)).tocsr()
        loss = np.zeros(self.n)
        loss[s] = self.outside(t, air)
        diagonal = film + loss
        diagonal[s] += film.sum()
        return (self.k + diags(diagonal) - to - to.T).tocsr(), loss

    def solve(self, m, q, start=None):
        live = self.live
        m, q = m.tocsr()[live][:, live].tocsc(), q[live]
        if self.solver is None:
            self.solver = splu(m, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0., options={"SymmetricMode": True})
        x, bad = cg(m, q, x0=None if start is None else start[live], rtol=1e-9, maxiter=200, M=LinearOperator(m.shape, self.solver.solve))
        if bad:
            raise ValueError("the temperature did not converge")
        out = np.zeros(self.n)
        out[live] = x
        return out

    def steady(self, watts, air):
        """C at every node."""
        q, t = self.source(watts), np.full(self.n, air + 40.)
        for _ in range(40):
            m, loss = self.matrix(t, air)
            new = air + self.solve(m, q, t - air)
            step, t = float(np.abs(new - t)[self.live].max()), new
            if step < .02:
                break
        else:
            raise ValueError("the temperature did not settle")
        away = float(loss @ (t - air))
        if abs(away / sum(watts.values()) - 1) > 2e-3:
            raise ValueError(f"heat balance failed: {away:.3f} of {sum(watts.values()):.3f} W")
        t[~self.live] = np.nan
        return t

    def mass(self, connectors=CONNECTORS):
        """J/K of each node."""
        grid, out = self.grid, np.zeros(self.n)
        n = grid.n
        for k, image in enumerate(grid.images):
            half = sum(grid.gaps[i] for i in (k - 1, k) if 0 <= i < len(grid.gaps)) / 2
            copper = image.reshape(grid.ny, n, grid.nx, n).mean((1, 3)).ravel()
            out[k * grid.size:][:grid.size] = grid.cell ** 2 * (grid.share.ravel() * half * HEAT_FR4 + copper * grid.thick[k] * HEAT_COPPER)
        out[:self.cells] += connectors * np.tile(grid.share.ravel() / grid.share.sum(), grid.layers) / grid.layers
        for ref, (area, *_) in self.top.items():
            out[self.nodes[ref]] = area * 1.2 * HEAT_CHIP
        if self.shell is not None:
            a, b, h = CASE
            out[self.shell] = 2 * (a * b + h * (a + b)) * 1.5 * 1.8e-3       # 1.5 mm of plastic, assumed
        return out

    def until(self, start, watts, air, limit=SLOW, ref="U1", connectors=CONNECTORS, most=7200.):
        """Seconds until the part reaches the limit from the map ``start``, or None. Implicit steps that grow; the film is that of the last step."""
        if self.of(self.steady(watts, air), ref) < limit:
            return None
        q, mass, t, now, dt, node = self.source(watts), self.mass(connectors), np.nan_to_num(start, nan=air), 0., .5, self.nodes[ref]
        if t[node] >= limit:
            return 0.
        while now < most:
            m, _ = self.matrix(t, air)
            keep, self.solver = self.solver, None
            m = m + diags(mass / dt)
            for _ in range(4):
                new = air + self.solve(m, q + mass / dt * (t - air), t - air)
                if new[node] >= limit:
                    self.solver = keep
                    return now + dt * (limit - t[node]) / (new[node] - t[node])
                t, now = new, now + dt
            self.solver, dt = keep, min(dt * 2, 60.)
        return None

    def of(self, t, ref):
        """C of a part: its junction where the data sheet gives the way there, else the hottest board under its lands."""
        if ref in self.nodes:
            return float(t[self.nodes[ref]])
        face, lands, _ = self.bodies[ref]
        return float(max(t[c + (0 if face == "F" else (self.grid.layers - 1) * self.grid.size)] for c, _ in lands))

    def board(self, t):
        """(mean, highest) C of the board."""
        cells = t[:self.cells]
        return float(np.nanmean(cells)), float(np.nanmax(cells))


def picture(path, field, t, title):
    import matplotlib
    matplotlib.use("Agg")
    from matplotlib import pyplot as plt
    from matplotlib.patches import Rectangle
    grid = field.grid
    x0, y0 = grid.origin
    box = (0, grid.nx * grid.cell, grid.ny * grid.cell, 0)
    fig, axes = plt.subplots(2, 1, figsize=(9, 9.6), layout="constrained")
    maps = [t[s:s + grid.size].reshape(grid.ny, grid.nx) for s in (0, (grid.layers - 1) * grid.size)]
    low, high = (f([f2(m) for m in maps]) for f, f2 in ((min, np.nanmin), (max, np.nanmax)))
    for ax, data, face, name in zip(axes, maps, "FB", ("Front, F.Cu", "Back, B.Cu, seen through the board from the front")):
        shown = ax.imshow(data, extent=box, cmap="magma", vmin=low, vmax=high, interpolation="nearest")
        lines = ax.contour(np.linspace(0, box[1], grid.nx), np.linspace(0, box[2], grid.ny), data, 6, colors="white", linewidths=.5)
        ax.clabel(lines, fmt="%.0f", fontsize=7)
        for ref in ("U1", "UD1", "U2", "U3", "U4", "U6", "U8", "UW1", "TF1"):
            if ref in field.bodies and field.bodies[ref][0] == face:
                a, b, c, d = field.bodies[ref][2]
                ax.add_patch(Rectangle((a - x0, b - y0), c - a, d - b, fill=False, ec="cyan", lw=1))
                ax.text((a + c) / 2 - x0, (b + d) / 2 - y0, ref, color="cyan", ha="center", va="center", fontsize=9)
        ax.set(title=name, xlabel="mm", ylabel="mm")
    fig.colorbar(shown, ax=axes, label="C, calculated, not measured", shrink=.7)
    fig.suptitle(title, fontsize=10)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def lands(fields, refs, limit=85):
    """Rows of the hottest cell under the lands of ``refs``: [(ref, {(condition, air): (middle, hot end)})], the highest excess over ``limit`` first."""
    slow = [n for n in scenes(0) if "480 MHz" in n]
    out = {r: {} for r in refs}
    for air in (25, 40):
        both = {c: fields[c] for c in ("middle", "high")}
        maps = {("slowed", total): {c: settled(f, total, air)[0] for c, f in both.items()} for total in (1.68, 2.21)}
        maps |= {("1008 MHz", total): {c: f.steady(like_n1(total), air) for c, f in both.items()} for total in (1.68, 2.21)}
        maps |= {(n, None): {c: f.steady(scenes(CORNERS[c]["interface"])[n], air) for c, f in both.items()} for n in slow}
        for key, t in maps.items():
            for r in refs:
                out[r][key, air] = tuple(f.of(t[c], r) for c, f in both.items())
    print(f"| Part | Busy cores, slowed | + radio and HDMI, slowed | Over {limit} C, 40 C air | Busy cores, held at 1008 MHz | + radio and HDMI, held at 1008 MHz | " + " | ".join(slow) + " |\n|" + "---|" * (6 + len(slow)))
    rows = sorted(out.items(), key=lambda row: -row[1][("slowed", 2.21), 40][0])
    for r, v in rows:
        cell = [" / ".join("{:.0f} ({:.0f})".format(*v[key, air]) for air in (25, 40)) for key in maps]
        cell.insert(2, "{:+.0f} ({:+.0f})".format(*(x - limit for x in v[("slowed", 2.21), 40])))
        print(f"| {r} | " + " | ".join(cell) + " |")
    print()
    for key in maps:
        for air in (25, 40):
            print(f"- {key[0]}{f', {key[1]} W' if key[1] else ''}, {air} C air: over {limit} C at the middle {sum(v[key, air][0] > limit for _, v in rows)}, at the hot end {sum(v[key, air][1] > limit for _, v in rows)} of {len(rows)}")
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("board", type=Path)
    cli.add_argument("--png", type=Path, help="map of the board, everything in use at 1008 MHz, SYS 0 W, 25 C air")
    cli.add_argument("--cell", type=float, default=.5, help="mm")
    cli.add_argument("--lands", metavar="REF,REF", help="only the board under the lands of these parts, middle (hot end), in 25 / 40 C air")
    args = cli.parse_args()
    grid, bodies = read(args.board, args.cell)
    if args.lands:
        refs = args.lands.split(",")
        if missing := [r for r in refs if r not in bodies]:
            raise SystemExit(f"FAIL no such part: {', '.join(missing)}")
        print(f"{args.board}, md5 {hashlib.md5(args.board.read_bytes()).hexdigest()[:8]}, cells of {args.cell} mm. **Calculated, not measured.**\n")
        lands({c: Field(grid, bodies, CORNERS[c]) for c in ("middle", "high")}, refs)
        return
    if missing := [r for r in loads(1.) if r not in bodies and r != "copper"]:
        raise SystemExit(f"FAIL no such part: {', '.join(missing)}")
    print(f"{args.board}, md5 {hashlib.md5(args.board.read_bytes()).hexdigest()[:8]}, cells of {args.cell} mm. **Calculated, not measured.**\n")
    print("Copper share: " + ", ".join(f"{100 * i.sum() / grid.inside.sum():.0f} %" for i in grid.images) + f". Board {grid.area:.0f} mm2, {len(grid.barrels)} barrels\n")
    fields = {name: Field(grid, bodies, c) for name, c in CORNERS.items()}
    middle = CORNERS["middle"]
    others = {f"sink {s:.0f} C/W": Field(grid, bodies, middle, sink=s) for s in SINKS} | {
        "closed case": Field(grid, bodies, middle, case=True), "fan": Field(grid, bodies, middle, sink=SINKS[1], fan=FAN)}
    parts = "U1", "UD1", "U2", "U3", "U8", "UW1"
    print("| Condition | Heat | Air | U1 junction | " + " | ".join(parts[1:]) + " | Board, mean / highest | U1, sink 126 / 24 C/W | Sink 24 C/W and fan 2 m/s, U1 / UD1 / U2 / U3 / UW1 / U8 | U1 / UD1, closed case | From idle to 70 C |\n|"
          + "---|" * (len(parts) + 8))
    over = []
    for air in (25, 40):
        idle = fields["middle"].steady(IDLE, air)
        for name in scenes(0):
            t = {c: f.steady(scenes(CORNERS[c]["interface"])[name], air) for c, f in fields.items()}
            watts = scenes(middle["interface"])[name]
            value = {r: [f.of(t[c], r) for c, f in fields.items()] for r in parts}
            sinks = [others[f"sink {s:.0f} C/W"] for s in SINKS]
            shut, blown = others["closed case"], others["fan"]
            windy = blown.steady(watts, air)
            inside = shut.steady(watts, air)
            wait = [fields["middle"].until(idle, watts, air, connectors=j) for j in (0., 2 * CONNECTORS)]
            print(f"| {name} | {sum(watts.values()):.2f} W | {air} C | **{value['U1'][1]:.0f}** ({value['U1'][0]:.0f} to {value['U1'][2]:.0f}) | "
                  + " | ".join(f"{value[r][1]:.0f} ({value[r][0]:.0f} to {value[r][2]:.0f})" for r in parts[1:])
                  + " | {:.0f} / {:.0f} C | ".format(*fields["middle"].board(t["middle"])) + " / ".join(f"{f.of(f.steady(watts, air), 'U1'):.0f}" for f in sinks)
                  + " C | " + " / ".join(f"{blown.of(windy, r):.0f}" for r in ("U1", "UD1", "U2", "U3", "UW1", "U8")) + f" C | {shut.of(inside, 'U1'):.0f} / {shut.of(inside, 'UD1'):.0f} C | "
                  + ("never" if None in wait else "at once" if not any(wait) else f"about {min(wait):.0f} s" if f"{min(wait):.0f}" == f"{math.ceil(max(wait)):.0f}" else f"{min(wait):.0f} to {math.ceil(max(wait)):.0f} s") + " |", flush=True)
            if high := [f"{r} {v[1]:.0f} ({v[0]:.0f} to {v[2]:.0f}), limit {LIMIT[r]}" for r, v in value.items() if v[2] > LIMIT[r]]:
                over.append(f"{name}, {air} C air, in C: " + "; ".join(high))
            if args.png and air == 25 and name.endswith("1008 MHz, SYS 0 W"):
                picture(args.png, fields["middle"], t["middle"], f"{args.board.stem}: {name}, {sum(watts.values()):.2f} W of heat, {air} C air")
    print("\nAbove a limit at the hot end of the range, for the list in README:\n" + "\n".join("- " + o for o in over or ["none"]))


if __name__ == "__main__":
    sys.exit(main())
