"""Temperature of the supply copper, for each net that carries over 1 A: python tools/rescope/necks.py BOARD [NET ...]

Prints the table of TABLES.md 5e. Exit 1 when the copper of a net gets more than thermal.NECK_RISE hotter than the board around it, or a net
cannot be calculated. Zones must be filled. Ground is left out: it is planes. Currents from dc_drop in rea/critical.json, copper at 85 C.

Calculated on the mesh of the voltage: each triangle makes the heat of its current, copper and via barrels conduct it, and it leaves through the
laminate into the ground copper on the next layer above and below, where such copper lies opposite. Nothing else takes heat away: not the parts, not the
air, not the laminate sideways or without ground opposite, not other nets, not copper two layers away.
The ground copper is taken at the temperature of the board around it (5d). What that leaves out: ground right under a hot rail is a little warmer than
the board. The resistivity is that of 85 C throughout."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import spsolve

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


def heat(mesh, sinks=None, held=(), copper=COPPER, wall=WALL):
    """Rise of each node of a solved mesh in K over the ground copper.
    sinks {layer: [(W/(mm2 K), copper that takes the heat)]}; held: contacts kept at the temperature of the ground copper."""
    volts, n = mesh.solution, mesh.size
    link, source, loss = [], np.zeros(n), np.zeros(n)
    for (a, b, g, _), (layer, corners, index) in zip(mesh.edges, mesh.elements, strict=True):
        link.append((a, b, g * copper))
        flow = g / RHO * (volts[a] - volts[b]) ** 2 / 2     # half of the heat of an edge to each end
        np.add.at(source, a, flow)
        np.add.at(source, b, flow)
        ab, ac = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
        area, centre = np.abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) / 2, sh.points(corners.mean(1))
        for rate, shape in (sinks or {}).get(layer, ()):
            sh.prepare(shape)
            share = np.where(sh.contains(shape, centre), rate * area / 3, 0)
            for k in range(3):
                np.add.at(loss, index[:, k], share)
    if mesh.barrels:
        a, b = np.array([p[:2] for p in mesh.barrels]).T
        g = np.array([p[2] for p in mesh.barrels]) * wall
        link.append((a, b, g * copper))
        flow = g / RHO * (volts[a] - volts[b]) ** 2 / 2
        np.add.at(source, a, flow)
        np.add.at(source, b, flow)
    group = np.arange(n)
    if mesh.ties:       # overlapping contacts are one piece of copper
        i, j = np.array(mesh.ties).T
        _, group = connected_components(coo_matrix((np.ones(len(i)), (i, j)), shape=(n, n)), directed=False)
    m = int(group.max()) + 1
    a, b, g = (np.concatenate(x) for x in zip(*link))
    k = coo_matrix((g, (group[a], group[b])), shape=(m, m)).tocsr()
    k = k + k.T
    k.setdiag(0)
    k.eliminate_zeros()
    q, out = np.bincount(group, np.nan_to_num(source), m), np.bincount(group, loss, m)
    still = np.zeros(m, bool)
    still[[group[mesh.ports[p]] for p in held]] = True
    _, island = connected_components(k, directed=False)
    live = np.isin(island, island[q > 0])
    cooled = np.isin(island, island[still | (out > 0)])
    if (live & ~cooled).any():
        raise ValueError("heated copper without any way out for the heat")
    free = live & ~still
    matrix = (diags(np.asarray(k.sum(1)).ravel() + out) - k).tocsr()
    rise = np.zeros(m)
    rise[free] = spsolve(matrix[free][:, free], q[free])
    if held == () and abs(float(out @ rise) / float(q.sum()) - 1) > 1e-6:
        raise ValueError("heat balance failed")
    return rise[group]


def ground(board, root=None):
    """Ground copper next to each layer, and what one mm2 of laminate passes to it in W/K."""
    fills, stack = filled_planes(sx.load(board.path) if root is None else root, "GND"), board.stack.copper
    gaps = [board.stack.gaps[i][0] for i in range(len(stack) - 1)]
    sinks = {}
    for i, layer in enumerate(stack):
        sinks[layer] = [(FR4 / gaps[min(i, j)], fills[stack[j]]) for j in (i - 1, i + 1) if 0 <= j < len(stack) and stack[j] in fills]
    return sinks


def hottest(mesh, rise):
    """(K, layer, place) of the hottest copper."""
    top = None
    for layer, corners, index in mesh.elements:
        i = np.unravel_index(int(np.argmax(rise[index])), index.shape)
        if top is None or rise[index[i]] > top[0]:
            top = float(rise[index[i]]), layer, corners[i].round(1).tolist()
    return top


def main(path, only):
    cases = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"][0]["currents_A"]
    board = routing.load(Path(path), Path(path).with_suffix(".kicad_pro"))
    print(f"{path}, md5 {hashlib.md5(Path(path).read_bytes()).hexdigest()[:8]}\n")
    print("| Rail | Current | Drop, whole rail | Rise if only the ends cooled it | Highest rise, calculated | Where | Heat in the rail |\n|---|---|---|---|---|---|---|")
    sinks = ground(board)
    bad, seen = [], set()
    for net, currents in cases.items():
        name, source = net.split("/")[-1], min(currents, key=currents.get)
        if name == "GND" or only and name not in only or not only and -currents[source] <= 1:
            continue
        seen.add(name)
        loads = {p: i for p, i in currents.items() if i > 0}
        try:
            mesh = dc_drop.extract(board, net, .1)
            drops = {p: v for p, v in mesh.solve(currents, source, 85., 20., diagnose_island=True)["drop_mV"].items() if v == v}
            if missing := loads.keys() - drops.keys():
                raise ValueError(f"not joined: {', '.join(sorted(missing))}")
            whole = max(drops[p] for p in loads)
            rise = heat(mesh, sinks)
            top, layer, at = hottest(mesh, rise)
        except Exception as e:      # a net that cannot be calculated must fail, not vanish
            bad.append(f"{name}: {str(e)[:120]}")
            continue
        if not top <= thermal.NECK_RISE:
            bad.append(f"{name}: {top:.1f} K at {layer} ({at[0]}, {at[1]})")
        print(f"| {name} | {-currents[source]:.2f} A | {whole:.1f} mV | {thermal.neck_rise(whole / 1e3):.1f} K | {top:.2f} K | "
              f"{layer.removesuffix('.Cu')} at ({at[0]}, {at[1]}) | {sum(i * drops[p] for p, i in loads.items()):.0f} mW |")
    bad += [f"{n}: no such net in rea/critical.json" for n in set(only) - seen]
    if not seen:
        bad.append("no net calculated")
    print("\n" + ("FAIL " + "; ".join(bad) if bad else f"PASS all copper at most {thermal.NECK_RISE:g} K"))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
