"""Temperature of the supply copper, each supply net and switch node at its worst load case: python tools/rescope/necks.py BOARD [NET ...]

Prints the table of TABLES.md 5e. Exit 1 when copper gets more than thermal.NECK_RISE hotter than the mean of the board, or a net cannot be
calculated. Zones must be filled. Copper at 85 C.

Two steps. First, on the mesh of the voltage, too high wherever tracks are narrow: each triangle makes the heat of its current, copper and via barrels conduct it, and it leaves straight through
the laminate into the first ground copper above and below it. Nothing else takes heat from a rail: not the parts, not the air, not the laminate
sideways, not other nets.
The ground is a mesh too, all its copper and vias, with the heat of its own return current and that of every rail at once. It passes the heat to the
air by the highest resistance of 5b, spread over its area. Its mean is the temperature of the board (5d).
The current between a converter and its input capacitors, or U8 and its output ones, is added on +5V and +5V1, but not on the way back in the ground.
The heat of the parts is not in it: it belongs to the temperature of the board. The resistivity is that of 85 C throughout.
Second, the same heat in the whole board as a block (block.py), where the laminate carries it in all directions and the copper of every net takes part.
This judges, for every net in every load case. The mesh only says where the block needs fine cells: at each place over LOOK in any case, and at the hottest.
The mesh is no upper bound: where heated copper of two nets lies above each other, it reads low. Nor is its worst case that of the block.
NET limits what is judged. The heat of all nets is always in the ground."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.ndimage import distance_transform_edt
from scipy.sparse import block_diag, coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

import field
import thermal
from block import Block
from rea_hardware import routing
from rea_hardware import sexpr as sx
from rea_hardware.gates import dc_drop
from rea_hardware.gates.reference import filled_planes

ROOT = Path(__file__).resolve().parents[2]
RHO = 1.7241e-5 * (1 + .00393 * 65)     # ohm mm at 85 C
LORENZ_COPPER = 2.23e-8                 # V2/K2, copper itself, lower than the theory: TABLES.md 5e
COPPER = LORENZ_COPPER * thermal.NECK_END / RHO     # W/(mm K), 0.37
FR4 = .23e-3                            # W/(mm K) through the laminate. TI SNVA419C, PDF p4; TI SNVA183B p8 has 0.3
WALL = 20.                              # um of copper in a via, as in dc_drop
PITCH, GROUND_PITCH = .1, .25           # mm, mesh of a rail and of the ground
LOOK = 8.                               # K on the mesh from which a place gets fine cells in the block
CELL, NEAR, FAR = .05, 1.5, .15         # mm, cells of the block: CELL up to NEAR from each place that is looked at, FAR elsewhere
PINS_3V3_A = .17                        # README: the 3.3 V pins of J1 and the header together
CONTACT_A = .4                          # one contact of J1
WL_BUCK_A = .37                         # highest load of the buck inside the radio, C p9

# A, load of each PMIC rail for the heat, with its source: the same as in the voltage drops of rea/critical.json
LOADS = {
    "+0V9_VDD_CPU": (1.65, "planning load. TABLES.md 1a: 1.8 A at 1.5 GHz (G p9), 1.2 A at our cap"),
    "+0V9_VDD_SYS": (1.5, "limit of DCDC1 (X p10). TABLES.md 1a: no source gives the load without the GPU"),
    "+1V35_VCC_DRAM": (1.0, "TABLES.md 1a (G p9)"),
    "+3V3_VCC_IO": (.2, "TABLES.md 1a (G p9)"),
    "+1V8": (.1, "TABLES.md 1a (G p9), AVCC included, though that comes from U10"),
}
# Mean input current of U2 that these loads take at 5 V: 80 % efficiency, as in make_critical.py. The LDOs pass theirs on
INPUTS = {"U2.17": 1.65 * .9 / 5 / .8, "U2.2": 1.0 * 1.36 / 5 / .8, "U2.20": 1.5 * .9 / 5 / .8 + .2 + .1}


# Pins that take or give their current in pulses: (net, land of the coil at the switch node, share of the time, capacitors that carry the rest).
# The share is that at 4.64 V on +5V, the lowest under load, where the pulses of a buck are largest. The outputs are 1.02, 0.95, 1.36, 3.40 and 5.1 V
PMIC_CAPS = ("CP1.1", "CP6.1", "CP9.1")
PULSES = {"U2.17": ("+5V", "LP2.1", 1.02 / 4.64, PMIC_CAPS), "U2.20": ("+5V", "LP1.1", .95 / 4.64, PMIC_CAPS), "U2.2": ("+5V", "LP3.1", 1.36 / 4.64, PMIC_CAPS),
          "U3.4": ("+5V", "L2.1", 3.401 / 4.64, ("C40.1", "C44.1")), "U8.6": ("+5V1", "U8.7", 4.4 / 5.1, ("C46.1", "C47.1", "C49.1"))}


def facing(mesh, sinks):
    """[(layer of the ground, centres, W/K of a third of each triangle, its corners)] for the triangles that have ground copper opposite."""
    out = []
    for layer, corners, index in mesh.elements:
        for rate, shape, *below in sinks.get(layer, ()):
            sh.prepare(shape)
            centre = corners.mean(1)
            on = sh.contains(shape, sh.points(centre))
            out.append((below[0] if below else None, centre[on], rate * area(corners)[on] / 3, index[on]))
    return out


class Copper:
    """The heat model of one solved mesh. sinks {layer: [(W/(mm2 K), copper that takes the heat[, its layer])]};
    held: contacts kept at the temperature of the ground copper."""

    def __init__(self, mesh, sinks=None, held=(), copper=COPPER, wall=WALL):
        self.mesh, n, loss, link, self.sinks = mesh, mesh.size, np.zeros(mesh.size), [], []
        self.pulsed, self.extra = 0., []        # W at each node besides that of the last solution, and the voltages that make it
        for (a, b, g, _), (layer, corners, index) in zip(mesh.edges, mesh.elements, strict=True):
            link.append((a, b, g, g * copper))
        for row in facing(mesh, sinks or {}):
            for k in range(3):
                np.add.at(loss, row[3][:, k], row[2])
            self.sinks.append(row)
        if mesh.barrels:
            a, b = np.array([p[:2] for p in mesh.barrels]).T
            g = np.array([p[2] for p in mesh.barrels]) * wall
            link.append((a, b, g, g * copper))
        self.a, self.b, self.g, k = (np.concatenate(x) for x in zip(*link))
        self.group = np.arange(n)
        if mesh.ties:       # overlapping contacts are one piece of copper
            i, j = np.array(mesh.ties).T
            _, self.group = connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n)), directed=False)
        self.m = m = int(self.group.max()) + 1
        self.k = k = coo_matrix((k, (self.group[self.a], self.group[self.b])), shape=(m, m)).tocsr()
        k = k + k.T
        k.setdiag(0)
        k.eliminate_zeros()
        self.loss = np.bincount(self.group, loss, m)
        still = np.zeros(m, bool)
        still[[self.group[mesh.ports[p]] for p in held]] = True
        self.held = bool(held)
        _, self.island = connected_components(k, directed=False)
        self.cooled = np.isin(self.island, self.island[still | (self.loss > 0)])
        self.free = self.cooled & ~still
        self.k = (diags(np.asarray(k.sum(1)).ravel()) - k).tocsr()

    def heat(self):
        """W made at each node by the current of the last solution, and by the pulses."""
        volts = np.nan_to_num(self.mesh.solution)
        flow = self.g / RHO * (volts[self.a] - volts[self.b]) ** 2 / 2     # half of the heat of an edge to each end
        return np.bincount(self.group, np.bincount(self.a, flow, self.mesh.size) + np.bincount(self.b, flow, self.mesh.size), self.m) + self.pulsed

    def pulse(self, rows):
        """Adds the heat of the current between a converter pin and its capacitors, {pin: (A effective, capacitors)}. The capacitors are one contact, as
        they are for a fast current, and it divides among them by the resistance of the copper. The converters do not run in step, so their heat adds."""
        self.pulsed, self.extra, mesh = 0., [], self.mesh
        steady, ties, heat = mesh.solution, list(mesh.ties), 0.
        for pin, (amps, caps) in rows.items():
            mesh.ties = ties + [(mesh.ports[caps[0]], mesh.ports[c]) for c in caps[1:]]
            mesh.solve({caps[0]: -amps, pin: amps}, caps[0], 85., WALL, diagnose_island=True)
            heat = heat + self.heat()
            self.extra.append(mesh.solution)
        mesh.solution, mesh.ties, self.pulsed = steady, ties, heat

    @property
    def solutions(self):
        return [self.mesh.solution, *self.extra]

    def check(self, source):
        if (np.abs(source[~self.cooled]) > 1e-15).any():
            raise ValueError("heated copper without any way out for the heat")

    def rise(self):
        """K of each node over the ground copper, all of that at one temperature."""
        source, free = self.heat(), self.free
        self.check(source)
        rise = np.zeros(self.m)
        rise[free] = splu((self.k + diags(self.loss)).tocsr()[free][:, free].tocsc()).solve(source[free])
        if not self.held and abs(float(self.loss @ rise) / float(source.sum()) - 1) > 1e-6:
            raise ValueError("heat balance failed")
        return rise[self.group]


def area(corners):
    ab, ac = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    return np.abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) / 2


def heat(mesh, sinks=None, held=(), copper=COPPER, wall=WALL):
    """Rise of each node of a solved mesh in K over the ground copper, all of it at one temperature."""
    return Copper(mesh, sinks, held, copper, wall).rise()


class Ground(Copper):
    """The ground copper. Its largest connected piece takes the heat of the rails and passes it to the air, evenly per area and K."""

    def __init__(self, mesh, to_air=thermal.BOARD_TO_AIR["high"]):
        super().__init__(mesh)
        size = np.zeros(self.m)
        for _, corners, index in mesh.elements:
            for k in range(3):
                size += np.bincount(self.group[index[:, k]], area(corners) / 3, self.m)
        self.main = self.island == np.argmax(np.bincount(self.island, size))
        self.cooled, self.size = self.main, np.where(self.main, size, 0) / size[self.main].sum()
        self.loss = self.size / to_air
        self.near = {}
        for layer, corners, index in mesh.elements:
            on = self.main[self.group[index[:, 0]]]
            if on.any():
                self.near[layer] = cKDTree(corners[on].mean(1)), index[on]

    def sinks_of(self, fills):
        """The parts of the fills that belong to the largest piece."""
        out = {}
        for layer, fill in fills.items():
            if layer in self.near:
                parts, places = sh.get_parts(fill), sh.points(self.near[layer][0].data)
                if (hit := np.unique(sh.STRtree(places).query(parts, predicate="contains")[0])).size:
                    out[layer] = sh.union_all(parts[hit])
        return out


    def across(self, sinks, stack):
        """Lets the ground layers pass heat to each other through the laminate, each pair counted once."""
        down = {a: [row for row in rows if stack.index(row[2]) > stack.index(a)] for a, rows in sinks.items()}
        self.sinks = []
        for layer, places, share, index in facing(self.mesh, down):
            on = self.main[self.group[index]].all(1)
            self.sinks.append((layer, places[on], share[on], index[on]))


class Together:
    """The ground and all rails in one system, so that a rail warms the ground and through it every other rail."""

    def __init__(self, ground, rails):
        self.ground, self.rails, self.start, n, link = ground, rails, {}, ground.m, []
        for name, rail in {None: ground, **rails}.items():
            self.start[name] = 0 if name is None else n
            n += 0 if name is None else rail.m
            for layer, places, share, index in rail.sinks:
                tree, below = ground.near[layer]
                below = ground.group[below[tree.query(places)[1]]] if len(places) else np.zeros((0, 3), int)
                link += [(self.start[name] + rail.group[index[:, i]], below[:, j], share / 3) for i in range(3) for j in range(3)]
        a, b, g = (np.concatenate(x) for x in zip(*link)) if link else (np.zeros(0, int), np.zeros(0, int), np.zeros(0))
        across = coo_matrix((g, (a, b)), shape=(n, n)).tocsr()
        across = across + across.T
        out = np.concatenate([ground.loss, np.zeros(n - ground.m)])
        k = (block_diag([ground.k, *(r.k for r in rails.values())]) + diags(np.asarray(across.sum(1)).ravel() + out) - across).tocsr()
        self.free = np.concatenate([ground.main, *(r.cooled for r in rails.values())])
        self.solver = splu(k[self.free][:, self.free].tocsc(), permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=0., options={"SymmetricMode": True})
        self.k, self.n = k, n

    def rise(self, names):
        """(ground, {name: rail}), K of each node over the mean of the ground, with the heat of the last solution of the ground and of these rails."""
        source = np.zeros(self.n)
        for name, part in {None: self.ground, **{n: self.rails[n] for n in names}}.items():
            watts = part.heat()
            if name is None:
                watts = np.where(part.main, watts, 0)
            else:
                part.check(watts)
            source[self.start[name]:][:part.m] = watts
        rise = np.zeros(self.n)
        rise[self.free] = self.solver.solve(source[self.free])
        if np.abs(self.k @ rise - source).max() > 1e-6 * np.abs(source).sum():
            raise ValueError("heat balance failed")
        rise[self.free] -= rise[:self.ground.m] @ self.ground.size
        return rise[:self.ground.m][self.ground.group], {n: rise[self.start[n]:][:self.rails[n].m][self.rails[n].group] for n in names}

    def under(self, base, name, at):
        """K of the ground next to a place of a rail."""
        best = min(((np.hypot(*(places - at).T).min(), layer, places) for layer, places, *_ in self.rails[name].sinks if len(places)), key=lambda x: x[0])
        tree, index = self.ground.near[best[1]]
        return float(base[index[tree.query(at)[1]]].mean())


def ground(board, root=None, fills=None):
    """{layer: [(W/K that one mm2 of laminate passes, ground copper, its layer)]}: the first ground above and the first below each spot."""
    fills, stack = filled_planes(sx.load(board.path) if root is None else root, "GND") if fills is None else fills, board.stack.copper
    gaps, sinks = [board.stack.gaps[i][0] for i in range(len(stack) - 1)], {}
    for i, layer in enumerate(stack):
        sinks[layer] = []
        for way in (range(i - 1, -1, -1), range(i + 1, len(stack))):
            thick, seen = 0., None
            for j in way:
                thick += gaps[min(j, j + 1 if j < i else j - 1)]
                if stack[j] not in fills:
                    continue
                new = fills[stack[j]] if seen is None else sh.difference(fills[stack[j]], seen)
                seen = fills[stack[j]] if seen is None else sh.union(seen, fills[stack[j]])
                if not new.is_empty:
                    sinks[layer].append((FR4 / thick, new, stack[j]))
    return sinks


def hottest(mesh, rise):
    """(K, layer, place) of the hottest copper."""
    top = None
    for layer, corners, index in mesh.elements:
        i = np.unravel_index(int(np.argmax(rise[index])), index.shape)
        if top is None or rise[index[i]] > top[0]:
            top = float(rise[index[i]]), layer, corners[i].round(1).tolist()
    return top


def edges(low, high, places, cell=CELL):
    """Edges of the cells along one side of the board."""
    marks = sorted({low, high, *(min(max(p + d, low), high) for p in places for d in (-NEAR, NEAR))})
    out = [low]
    for a, b in zip(marks, marks[1:]):
        n = int(np.ceil((b - a) / (cell if any(abs((a + b) / 2 - p) < NEAR for p in places) else FAR) - 1e-6))
        out += list(a + (b - a) * np.arange(1, n + 1) / n)
    return np.array(out)


class Whole:
    """The whole board as a block, finest around the places."""

    def __init__(self, board, root, places, cell=CELL, laminate=FR4):
        shapes, barrels = field.drawn(board, root)
        self.order, stack = board.stack.copper, board.stack
        x0, y0, x1, y1 = board.outline.bounds
        self.xs, self.ys = edges(x0, x1, [p[0] for p in places], cell), edges(y0, y1, [p[1] for p in places], cell)
        self.x, self.y = (self.xs[1:] + self.xs[:-1]) / 2, (self.ys[1:] + self.ys[:-1]) / 2
        self.shapes, inside = shapes, self.cells([board.outline])
        inside &= ~self.cells([sh.Point(p.x, p.y).buffer(p.drill / 2, 8) for p in board.pads if p.drill and p.kind != "thru_hole"])
        self.copper = [self.cells([s for _, s in shapes[n]]) & inside for n in self.order]
        links, self.hole = [], {}
        for x, y, drill, first, last in barrels:        # the cells of the hole are copper on every layer it passes
            rows, cols = (slice(*np.searchsorted(m, (c - drill / 2 - FAR, c + drill / 2 + FAR))) for m, c in ((self.y, y), (self.x, x)))
            far = np.hypot(self.y[rows, None] - y, self.x[None, cols] - x)
            i, j = np.nonzero(far <= max(drill / 2, far.min()))
            i, j = i + rows.start, j + cols.start
            self.hole[f"{x:g},{y:g}"] = i, j
            inside[i, j] = True
            for k in range(first, last + 1):
                self.copper[k][i, j] = True
                if k < last:
                    height = stack.gaps[k][0] + (stack.cu_t[self.order[k]] + stack.cu_t[self.order[k + 1]]) / 2
                    links.append((k, i, j, COPPER * np.pi * drill * WALL * 1e-3 / height))
        self.pins = {f"{p.ref}.{p.num}": f"{p.x:g},{p.y:g}" for p in board.pads}
        air = 1 / thermal.BOARD_TO_AIR["high"] / 2 / float((inside * np.outer(np.diff(self.ys), np.diff(self.xs))).sum())
        self.block = Block(self.xs, self.ys, self.copper, [stack.cu_t[n] for n in self.order], [g[0] for g in stack.gaps], air, inside, links, COPPER, laminate)
        self.masks, self.near, self.known = {}, {}, {}
        self.ground = self.of("GND")

    def cells(self, shapes):
        """The cells whose centre lies in one of the shapes."""
        out = np.zeros((len(self.y), len(self.x)), bool)
        for shape in shapes:
            x0, y0, x1, y1 = shape.bounds
            rows, cols = slice(*np.searchsorted(self.y, (y0, y1))), slice(*np.searchsorted(self.x, (x0, x1)))
            sh.prepare(shape)
            out[rows, cols] |= sh.contains_xy(shape, *np.meshgrid(self.x[cols], self.y[rows]))
        return out

    def of(self, net):
        if net not in self.masks:
            self.masks[net] = [self.cells([s for n, s in self.shapes[layer] if n == net]) & mask for layer, mask in zip(self.order, self.copper, strict=True)]
        return self.masks[net]

    def heat(self, mesh, solutions, scale=6):
        """[(copper layer, cells, W)] of the voltages of a mesh: its steady current and its pulses. Each triangle is spread over scale^2 points."""
        found = [np.zeros(self.copper[0].size) for _ in self.order]
        for solution in solutions:
            volts = np.nan_to_num(solution)
            for (a, b, g, layer), (_, corners, _) in zip(mesh.edges, mesh.elements, strict=True):
                k = self.order.index(layer)
                watts = (g / RHO * (volts[a] - volts[b]) ** 2).reshape(-1, 3).sum(1) / scale ** 2
                for u, v in [((i + d) / scale, (j + d) / scale) for d, n in ((1 / 3, scale), (2 / 3, scale - 1)) for i in range(n) for j in range(n - i)]:
                    x, y = (corners[:, 0] * (1 - u - v) + corners[:, 1] * u + corners[:, 2] * v).T
                    found[k] += np.bincount((np.searchsorted(self.ys, y) - 1) * len(self.x) + np.searchsorted(self.xs, x) - 1, watts, len(found[k]))
            for a, b, g, label in mesh.barrels:
                name, layers = label.rsplit(" ", 1)
                i, j = self.hole[name.removeprefix("via ") if name.startswith("via ") else self.pins[name]]
                for layer in layers.split("/"):
                    found[self.order.index(layer)][i * len(self.x) + j] += g * WALL / RHO * (volts[a] - volts[b]) ** 2 / 2 / len(i)
        out = []
        for k, watts in enumerate(found):
            at = np.flatnonzero(watts)
            if not len(at):
                continue
            if k not in self.near:      # heat at an edge between two centres goes to the next cell of copper
                self.near[k] = np.ravel_multi_index(distance_transform_edt(~self.copper[k], return_distances=False, return_indices=True), self.copper[k].shape).ravel()
            out.append((k, self.near[k][at], watts[at]))
        return out

    def rise(self, states):
        """K of each cell of each copper layer over the mean of the ground copper. states: {(net, case of the net): (mesh, solutions)}."""
        watts, area = np.zeros((len(self.order), self.copper[0].size)), self.block.area
        for key, state in states.items():
            if key not in self.known:
                self.known[key] = self.heat(*state)
            for k, at, w in self.known[key]:
                np.add.at(watts[k], at, w)
        over = self.block.rise([w.reshape(area.shape) for w in watts])
        mean = sum((t[m] * area[m]).sum() for t, m in zip(over, self.ground)) / sum(area[m].sum() for m in self.ground)
        return [t - mean for t in over]

    def hottest(self, rise, net):
        """(K, layer, place, K of the nearest ground copper) of the hottest cell of a net."""
        k, at = max(((float(t[m].max()), k) for k, (t, m) in enumerate(zip(rise, self.of(net))) if m.any()))
        i, j = np.argwhere(self.of(net)[at] & (rise[at] == k))[0]
        x, y, best = self.x[j], self.y[i], []
        for t, m in zip(rise, self.ground):
            if m.any():
                far = np.where(m, np.hypot(self.y[:, None] - y, self.x[None] - x), np.inf)
                best.append((float(far.min()), float(t.flat[far.argmin()])))
        return k, self.order[at], [round(float(x), 1), round(float(y), 1)], min(best)[1]


def rms(amps, volts, supply, henry, hertz):
    """Current of the coil of a buck converter: its load and the triangle on it."""
    return (amps ** 2 + (volts * (1 - volts / supply) / (henry * hertz)) ** 2 / 12) ** .5


def switch_nodes(net, rails):
    """{net: currents} between each converter and its coil, from the load of its rail. Coils 30 % under their value, L3 at the 0.37 uH of TI."""
    import five_volt
    load = {rail: -min(rails[rail].values()) for rail in ("+0V9_VDD_SYS", "+0V9_VDD_CPU", "+1V35_VCC_DRAM", "+3V3", "+5V1")}
    peak = five_volt.u8_stress(load["+5V1"], 4.4)[1]      # the peak of L3 taken as if it flowed all the time
    rows = [("U2.18", "LP1.1", rms(load["+0V9_VDD_SYS"], .95, 5.5, .7e-6, 3e6)), ("U2.19", "LP2.1", rms(load["+0V9_VDD_CPU"], 1.02, 5.5, .7e-6, 3e6)),
            ("U2.3", "LP3.1", rms(load["+1V35_VCC_DRAM"], 1.36, 5.5, .7e-6, 3e6)), ("U3.3", "L2.1", rms(load["+3V3"], 3.3, 5.5, 1.05e-6, 1e6)),
            ("L3.1", "U8.9", peak), ("L3.2", "U8.7", peak), ("UW1.21", "LW1.1", WL_BUCK_A), ("LW1.2", "UW1.23", WL_BUCK_A)]
    if wrong := [a for a, b, _ in rows if net.get(a) is None or net.get(a) != net.get(b)]:
        raise ValueError(f"no coil at {', '.join(wrong)}")
    return {net[a]: {a: -i, b: i} for a, b, i in rows}


def raised(rows, planned):
    """The case with the input currents of U2 that LOADS takes, and with what follows from that at the plug and in the ground.
    planned: the input currents at 5 V in rea/critical.json. A case with less than 5 V has more, by the same factor here."""
    if low := [n for n, (amps, _) in LOADS.items() if -min(rows[n].values()) < amps - 1e-9]:
        raise ValueError(f"rea/critical.json has less than LOADS on {', '.join(low)}")
    rows = {net: dict(i) for net, i in rows.items()}
    vbus, = (net for net in rows if net.endswith("TYPEC1_VBUS"))
    five, ground = rows["+5V"], rows["GND"]
    for pin, need in INPUTS.items():
        more = five[pin] * max(0., need / planned[pin] - 1)
        five[pin] += more
        five["U6.6"] -= more
        rows[vbus]["U6.5"] += more
        rows[vbus]["TYPEC1.A4B9"] -= more
        ground["TYPEC1.A1B12"] += more
        ground["U2.21"] -= more
    return rows


def pulses(rows, net):
    """{pin: (A effective, capacitors)} on this net: coil current times the root of d (1 - d), the part of a pulse that is not its mean."""
    coil = {pin: abs(a) for currents in rows.values() for pin, a in currents.items()}
    return {pin: (coil[at] * (d * (1 - d)) ** .5, caps) for pin, (on, at, d, caps) in PULSES.items() if on == net}


def cases():
    """{case: {net: currents}}: all loads with J1 and the header empty, and every full load of J1, the header and TYPEC2 that README allows."""
    import five_volt
    import j1_case
    import make_critical
    import rail_case
    design = make_critical.Design(ROOT / f"hardware/{make_critical.STEM}.kicad_sch")
    guard, critical = (json.loads((ROOT / f"rea/{n}.json").read_text()) for n in ("protection-6l", "critical"))
    base, feedback = critical["dc_drop"]["cases"][0]["currents_A"], critical["feedback"]
    out = {"all loads": base}
    for case in j1_case.profile(design, guard, feedback).cases:
        out[case.name] = base | case.currents_A
    for case in rail_case.current_profile().cases:
        plug, five = float(case.name.split()[0]), "on 5 V" in case.name
        acc = five_volt.acc_5V_A(plug) if five else 0.
        usb = max(0., five_volt.budget_W(plug) / five_volt.accessory_W(1.) - acc) if five else 0.
        ports, = make_critical.dc_drop(design, j1_case.loads(guard, usb, acc, 0.), feedback, case_name=case.name, reserve_V=0.)["cases"]
        rows = base | {n: i for n, i in ports["currents_A"].items() if any(i.values())} | case.currents_A
        if five:
            out[case.name] = rows
            continue
        # rail_case.py puts the whole budget on the 3.3 V pins. README allows PINS_3V3_A there, so U3 takes that and U8 the rest of the same current
        feed = dict(rows["+5V"])
        own = base["+5V"]["U3.4"] * (1 - PINS_3V3_A / base["+3V3"]["L2.2"]) * plug / (plug - .3)
        feed["U8.10"] += feed["U3.4"] - own
        feed["U3.4"] = own
        rows["+5V"] = feed
        for pin in ("J1.9", "DP40.1", "DP40.17"):       # all of it at one pin
            row = dict(rows["+3V3"])
            row["L2.2"] -= PINS_3V3_A
            row[pin] = row.get(pin, 0.) + PINS_3V3_A
            out[f"{plug} V, {PINS_3V3_A} A at {pin}"] = rows | {"+3V3": row}
    split = out[j1_case.HEADER]
    for pin, amps in (("DP40.2", five_volt.ACC_A), ("DP40.4", five_volt.ACC_A), ("J1.1", CONTACT_A), ("J1.12", CONTACT_A), ("J1.23", CONTACT_A)):
        out[f"{amps} A at {pin}"] = split | {"ACC_5V": {"U9.B2": -amps, pin: amps}}
    for name, rows in out.items():
        rows = raised(rows, base["+5V"])
        out[name] = {n: {p: a for p, a in i.items() if a} for n, i in (rows | switch_nodes(design.net, rows)).items()}
        if bad := [n for n, i in out[name].items() if abs(sum(i.values())) > 1e-9 or any(design.net.get(p) != n for p in i)]:
            raise ValueError(f"{name}: unbalanced or miswired: {', '.join(bad)}")
    return out


def main(path, only, loads=None):
    loads = loads or cases()
    board, root = routing.load(Path(path), Path(path).with_suffix(".kicad_pro")), sx.load(Path(path))
    print(f"{path}, md5 {hashlib.md5(Path(path).read_bytes()).hexdigest()[:8]}, {len(loads)} load cases\n")
    short, bad, top, meshes, states, places = (lambda net: net.split("/")[-1]), {}, {}, {}, {}, []
    known = lambda rows, net: (net, repr(sorted(rows[net].items())), repr(pulses(rows, net)))      # noqa: E731  the same currents, the same heat
    nets = list(dict.fromkeys(n for rows in loads.values() for n in rows))
    earth = Ground(dc_drop.extract(board, "GND", GROUND_PITCH, root=root))
    sinks = ground(board, root, earth.sinks_of(filled_planes(root, "GND")))
    earth.across(sinks, board.stack.copper)

    def solve(model, currents, rows):
        """Largest drop and heat of the net. Leaves the solution in the mesh."""
        source = min(currents, key=currents.get)
        drops = model.mesh.solve(currents, source, 85., 20., diagnose_island=True)["drop_mV"]
        if missing := [p for p in currents if not drops.get(p, np.nan) == drops.get(p, np.nan)]:
            raise ValueError(f"not joined: {', '.join(sorted(missing))}")
        model.pulse(rows)
        return max(drops[p] for p in currents) - min(drops[p] for p in currents), float(model.heat().sum()) * 1e3

    for net in nets:
        try:
            meshes[net] = earth if net == "GND" else Copper(dc_drop.extract(board, net, PITCH, root=root), sinks)
        except Exception as e:      # a net that cannot be calculated must fail, not vanish
            bad[net] = str(e)[:120]
    if "GND" not in bad:
        board_heat = Together(earth, {n: m for n, m in meshes.items() if n != "GND"})
        for name, rows in loads.items():
            drop = {}
            for net, currents in rows.items():
                if net in meshes:
                    try:
                        drop[net] = solve(meshes[net], currents, pulses(rows, net))
                        meshes[net].check(meshes[net].heat())
                        states[known(rows, net)] = (meshes[net].mesh, meshes[net].solutions), drop[net]
                    except Exception as e:
                        bad[net] = str(e)[:120]
            if "GND" not in drop:
                break
            base, rise = board_heat.rise([n for n in drop if n != "GND" and n not in bad])
            for net, hot in {"GND": base, **rise}.items():
                k, layer, at = hottest(meshes[net].mesh, hot)
                if k > LOOK and at not in places:
                    places.append(at)
                if net not in top or not k <= top[net][0]:
                    under = k if net == "GND" else board_heat.under(base, net, at)
                    top[net] = k, layer, at, under, name, max(map(abs, rows[net].values())), *drop[net]
    shown = [n for n in nets if not only or short(n) in only]
    quick = {n: top[n][0] for n in shown if n in top}
    if top:
        whole, top = Whole(board, root, places or [max(top.values(), key=lambda t: t[0])[2]]), {}
        for name, rows in loads.items():
            these = {net: known(rows, net) for net in rows if net not in bad}
            rise = whole.rise({key: states[key][0] for key in these.values()})
            for net, key in these.items():
                k, layer, at, under = whole.hottest(rise, net)
                if net not in top or not k <= top[net][0]:
                    top[net] = k, layer, at, under, name, max(map(abs, rows[net].values())), *states[key][1]
    print("| Net | Worst case | Current | Drop, whole net | Highest rise, calculated | Of it the ground | Where | Heat in the net |\n|---|---|---|---|---|---|---|---|")
    for net in sorted((n for n in shown if n in top), key=lambda n: -top[n][0]):
        k, layer, at, under, name, amps, whole, watts = top[net]
        if not k <= thermal.NECK_RISE:
            bad.setdefault(net, f"{k:.1f} K at {layer} ({at[0]}, {at[1]})")
        print(f"| {short(net)} | {name} | {amps:.2f} A | {whole:.1f} mV | {k:.2f} K | {under:.1f} K | "
              f"{layer.removesuffix('.Cu')} at ({at[0]}, {at[1]}) | {watts:.0f} mW |")
    if high := [f"{short(n)} {k:.2f} K" for n, k in quick.items() if k > LOOK]:
        print(f"\nOn the mesh, which does not judge, over {LOOK:g} K: " + ", ".join(high))
    # A net without a result fails also when it was not asked for: its heat is missing in the ground
    said = [f"{short(n)}: {why}" for n, why in bad.items() if n in shown or n not in top] + [f"{n}: no such net" for n in set(only) - {short(n) for n in nets}]
    if not top:
        said.append("no net calculated")
    print("\n" + ("FAIL " + "; ".join(said) if said else f"PASS all copper at most {thermal.NECK_RISE:g} K"))
    return bool(said)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
