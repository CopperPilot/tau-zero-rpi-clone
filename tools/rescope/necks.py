"""Temperature of the supply copper, each supply net and switch node at its worst load case: python tools/rescope/necks.py BOARD [NET ...]

Prints the table of TABLES.md 5e. Exit 1 when copper gets more than thermal.NECK_RISE hotter than the mean of the board, or a net cannot be
calculated. Zones must be filled. Copper at 85 C.

Calculated on the mesh of the voltage: each triangle makes the heat of its current, copper and via barrels conduct it, and it leaves through the
laminate into the ground copper on the next layer above and below, where such copper lies opposite. Nothing else takes heat from a rail: not the parts,
not the air, not the laminate sideways or without ground opposite, not other nets, not copper two layers away.
The ground is a mesh too, all its copper and vias, with the heat of its own return current and that of every rail at once. It gives the heat off evenly
over its area, and its mean is the temperature of the board (5d). An air film would take more where it is hotter, so this is the high side.
The heat of the parts is not in it: it belongs to the temperature of the board. The resistivity is that of 85 C throughout.
NET limits what is judged. The heat of all nets is always in the ground."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree

import thermal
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
PINS_3V3_A = .17                        # README: the 3.3 V pins of J1 and the header together
CONTACT_A = .4                          # one contact of J1
WL_BUCK_A = .37                         # highest load of the buck inside the radio, C p9


class Copper:
    """The heat model of one solved mesh. sinks {layer: [(W/(mm2 K), copper that takes the heat[, its layer])]};
    held: contacts kept at the temperature of the ground copper."""

    def __init__(self, mesh, sinks=None, held=(), copper=COPPER, wall=WALL):
        self.mesh, n, loss, link, self.sinks = mesh, mesh.size, np.zeros(mesh.size), [], []
        for (a, b, g, _), (layer, corners, index) in zip(mesh.edges, mesh.elements, strict=True):
            link.append((a, b, g, g * copper))
            for rate, shape, *below in (sinks or {}).get(layer, ()):
                sh.prepare(shape)
                centre = corners.mean(1)
                on = sh.contains(shape, sh.points(centre))
                share = rate * area(corners)[on] / 3
                for k in range(3):
                    np.add.at(loss, index[on, k], share)
                self.sinks.append((below[0] if below else None, centre[on], share, index[on]))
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
        self.solver = splu((self.k + diags(self.loss)).tocsr()[self.free][:, self.free].tocsc()) if self.free.any() else None

    def heat(self):
        """W made at each node by the current of the last solution."""
        volts = np.nan_to_num(self.mesh.solution)
        flow = self.g / RHO * (volts[self.a] - volts[self.b]) ** 2 / 2     # half of the heat of an edge to each end
        return np.bincount(self.group, np.bincount(self.a, flow, self.mesh.size) + np.bincount(self.b, flow, self.mesh.size), self.m)

    def rise(self, ground=None):
        """K of each node over the ground copper, or over the board when ground has the temperature under each sink."""
        source = self.heat()
        if (np.abs(source[~self.cooled]) > 1e-15).any():
            raise ValueError("heated copper without any way out for the heat")
        for (_, _, share, index), warm in zip(self.sinks, ground or ()):
            for k in range(3):
                source += np.bincount(self.group[index[:, k]], share * warm, self.m)
        rise = np.zeros(self.m)
        rise[self.free] = self.solver.solve(source[self.free])
        if not self.held and abs(float(self.loss @ rise) - float(source.sum())) > 1e-6 * float(np.abs(source).sum()):
            raise ValueError("heat balance failed")
        return rise[self.group]

    def given(self, rise, ground):
        """[(layer, places, W)] passed to the ground copper."""
        return [(layer, centre, share * (rise[index].sum(1) - 3 * warm)) for (layer, centre, share, index), warm in zip(self.sinks, ground, strict=True)]


def area(corners):
    ab, ac = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    return np.abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) / 2


def heat(mesh, sinks=None, held=(), copper=COPPER, wall=WALL):
    """Rise of each node of a solved mesh in K over the ground copper, all of it at one temperature."""
    return Copper(mesh, sinks, held, copper, wall).rise()


class Ground(Copper):
    """The ground copper: the largest connected piece. It loses its heat evenly over its area. Temperatures are over its mean."""

    def __init__(self, mesh):
        super().__init__(mesh)
        size = np.zeros(self.m)
        for _, corners, index in mesh.elements:
            for k in range(3):
                size += np.bincount(self.group[index[:, k]], area(corners) / 3, self.m)
        main = self.island == np.argmax(np.bincount(self.island, size))
        self.size, self.free = np.where(main, size, 0) / size[main].sum(), main.copy()
        self.free[np.argmax(main)] = False      # one node as reference, the mean is taken off afterwards
        self.solver = splu(self.k[self.free][:, self.free].tocsc())
        self.near = {}
        for layer, corners, index in mesh.elements:
            on = main[self.group[index[:, 0]]]
            if on.any():
                self.near[layer] = cKDTree(corners[on].mean(1)), index[on]

    def sinks_of(self, fills):
        """The parts of the fills that belong to this piece. A loose patch of ground takes no heat."""
        out = {}
        for layer, fill in fills.items():
            if layer in self.near:
                parts, places = sh.get_parts(fill), sh.points(self.near[layer][0].data)
                if (hit := np.unique(sh.STRtree(places).query(parts, predicate="contains")[0])).size:
                    out[layer] = sh.union_all(parts[hit])
        return out

    def rise(self, given=()):
        """K of each node over the mean, with the heat [(layer, places, W)] of the rails and the ground's own."""
        source = np.where(self.size > 0, self.heat(), 0)
        for layer, places, watts in given:
            tree, index = self.near[layer]
            index = index[tree.query(places)[1]]
            for k in range(3):
                source += np.bincount(self.group[index[:, k]], watts / 3, self.m)
        self.total = float(source.sum())
        source -= self.total * self.size
        rise = np.zeros(self.m)
        rise[self.free] = self.solver.solve(source[self.free])
        rise -= rise @ self.size
        return np.where(self.size > 0, rise, 0)[self.group]

    def under(self, rise, rail):
        """Temperature of the ground at each sink of a rail."""
        out = []
        for layer, places, _, _ in rail.sinks:
            tree, index = self.near[layer]
            out.append(rise[index[tree.query(places)[1]]].mean(1))
        return out


def together(ground, rails, tolerance=.01, most=60):
    """(rise of the ground, {name: rise of each rail}, {name: ground under each sink}) with the heat passed back and forth until nothing moves."""
    warm, last = {n: [np.zeros(len(s[1])) for s in r.sinks] for n, r in rails.items()}, None
    for _ in range(most):
        rise = {n: r.rise(warm[n]) for n, r in rails.items()}
        base = ground.rise([row for n, r in rails.items() for row in r.given(rise[n], warm[n])])
        warm = {n: ground.under(base, r) for n, r in rails.items()}
        if last is not None and np.abs(base - last).max() < tolerance:
            return base, {n: r.rise(warm[n]) for n, r in rails.items()}, warm
        last = base
    raise ValueError("temperature of the ground does not settle")


def ground(board, root=None, fills=None):
    """Ground copper next to each layer, and what one mm2 of laminate passes to it in W/K."""
    fills, stack = filled_planes(sx.load(board.path) if root is None else root, "GND") if fills is None else fills, board.stack.copper
    gaps = [board.stack.gaps[i][0] for i in range(len(stack) - 1)]
    sinks = {}
    for i, layer in enumerate(stack):
        sinks[layer] = [(FR4 / gaps[min(i, j)], fills[stack[j]], stack[j]) for j in (i - 1, i + 1) if 0 <= j < len(stack) and stack[j] in fills]
    return sinks


def hottest(mesh, rise):
    """(K, layer, place) of the hottest copper."""
    top = None
    for layer, corners, index in mesh.elements:
        i = np.unravel_index(int(np.argmax(rise[index])), index.shape)
        if top is None or rise[index[i]] > top[0]:
            top = float(rise[index[i]]), layer, corners[i].round(1).tolist()
    return top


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
        for pin in ("J1.9", "DP40.1", "DP40.17"):       # all of it at one pin
            row = dict(rows["+3V3"])
            row["L2.2"] -= PINS_3V3_A
            row[pin] = row.get(pin, 0.) + PINS_3V3_A
            out[f"{plug} V, {PINS_3V3_A} A at {pin}"] = rows | {"+3V3": row}
    split = out[j1_case.HEADER]
    for pin, amps in (("DP40.2", five_volt.ACC_A), ("DP40.4", five_volt.ACC_A), ("J1.1", CONTACT_A), ("J1.12", CONTACT_A), ("J1.23", CONTACT_A)):
        out[f"{amps} A at {pin}"] = split | {"ACC_5V": {"U9.B2": -amps, pin: amps}}
    for name, rows in out.items():
        out[name] = {n: {p: a for p, a in i.items() if a} for n, i in (rows | switch_nodes(design.net, rows)).items()}
        if bad := [n for n, i in out[name].items() if abs(sum(i.values())) > 1e-9 or any(design.net.get(p) != n for p in i)]:
            raise ValueError(f"{name}: unbalanced or miswired: {', '.join(bad)}")
    return out


def main(path, only, loads=None):
    loads = loads or cases()
    board, root = routing.load(Path(path), Path(path).with_suffix(".kicad_pro")), sx.load(Path(path))
    print(f"{path}, md5 {hashlib.md5(Path(path).read_bytes()).hexdigest()[:8]}, {len(loads)} load cases\n")
    short, bad, top, meshes = (lambda net: net.split("/")[-1]), {}, {}, {}
    nets = list(dict.fromkeys(n for rows in loads.values() for n in rows))
    earth = Ground(dc_drop.extract(board, "GND", GROUND_PITCH, root=root))
    sinks = ground(board, root, earth.sinks_of(filled_planes(root, "GND")))

    def solve(model, currents):
        """Largest drop and heat of the net. Leaves the solution in the mesh."""
        source = min(currents, key=currents.get)
        drops = model.mesh.solve(currents, source, 85., 20., diagnose_island=True)["drop_mV"]
        if missing := [p for p in currents if not drops.get(p, np.nan) == drops.get(p, np.nan)]:
            raise ValueError(f"not joined: {', '.join(sorted(missing))}")
        return max(drops[p] for p in currents) - min(drops[p] for p in currents), sum(i * drops[p] for p, i in currents.items())

    for net in nets:
        try:
            meshes[net] = earth if net == "GND" else Copper(dc_drop.extract(board, net, PITCH, root=root), sinks)
        except Exception as e:      # a net that cannot be calculated must fail, not vanish
            bad[net] = str(e)[:120]
    for name, rows in loads.items():
        drop, live = {}, {}
        for net, currents in rows.items():
            if net in bad:
                continue
            try:
                drop[net] = solve(meshes[net], currents)
                if net != "GND":
                    meshes[net].rise()
                live[net] = meshes[net]
            except Exception as e:
                bad[net] = str(e)[:120]
        if "GND" in bad:
            break
        base, rise, warm = together(earth, {n: m for n, m in live.items() if n != "GND"})
        for net in live:
            k, layer, at = hottest(meshes[net].mesh, base if net == "GND" else rise[net])
            if net not in top or not k <= top[net][0]:
                under = 0.
                if net != "GND":        # the ground next to the hottest copper
                    under = max((float(w[np.argmin(((s[1] - at) ** 2).sum(1))]) for s, w in zip(meshes[net].sinks, warm[net]) if len(w)), default=0.)
                top[net] = k, layer, at, under, name, -min(rows[net].values()), *drop[net]
    print("| Net | Worst case | Current | Drop, whole net | Highest rise, calculated | Of it the ground | Where | Heat in the net |\n|---|---|---|---|---|---|---|---|")
    shown = [n for n in nets if not only or short(n) in only]
    for net in sorted((n for n in shown if n in top), key=lambda n: -top[n][0]):
        k, layer, at, under, name, amps, whole, watts = top[net]
        if not k <= thermal.NECK_RISE:
            bad.setdefault(net, f"{k:.1f} K at {layer} ({at[0]}, {at[1]})")
        print(f"| {short(net)} | {name} | {amps:.2f} A | {whole:.1f} mV | {k:.2f} K | {'all' if net == 'GND' else f'{under:.1f} K'} | "
              f"{layer.removesuffix('.Cu')} at ({at[0]}, {at[1]}) | {watts:.0f} mW |")
    # A net without a result fails also when it was not asked for: its heat is missing in the ground
    said = [f"{short(n)}: {why}" for n, why in bad.items() if n in shown or n not in top] + [f"{n}: no such net" for n in set(only) - {short(n) for n in nets}]
    if not top:
        said.append("no net calculated")
    print("\n" + ("FAIL " + "; ".join(said) if said else f"PASS all copper at most {thermal.NECK_RISE:g} K"))
    return bool(said)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
