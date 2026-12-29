"""Heating of the narrow copper on each supply net that carries over 1 A: python tools/rescope/necks.py BOARD [NET ...]

Prints the table of TABLES.md 5e. Exit 1 when it cannot show that every stretch stays within thermal.NECK_RISE, or a net cannot be calculated.
Copper at 85 C, currents from dc_drop in rea/critical.json. Zones must be filled. Ground is left out: it is planes.

Stretch: copper of a net that hangs together, through vias too, and carries more than WIDE at each point. Each one is judged by the voltage
between its two farthest points, as if its ends were at 85 C and nothing else cooled it. So a denser spot, a via less or a second branch can only
make a stretch longer, never hide it. The vias are counted as dense, whatever they carry.
WIDE is the density at which even a bar of the board's length plus its width stays within the limit.
What this leaves out: thinner copper between two stretches is taken as cool. The strict bound is the drop of the whole rail, printed beside it."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import thermal
from rea_hardware import routing
from rea_hardware.gates import dc_drop

ROOT = Path(__file__).resolve().parents[2]
RHO = 1.7241e-5 * (1 + .00393 * 65)     # ohm mm at 85 C
BOARD = 65 + 30                         # mm
WIDE = thermal.neck_volt() / (RHO * BOARD)  # A/mm2, 12.9: 0.20 A per mm of width on an inner layer, 0.45 A on an outer one


def density(corners, volts):
    """A/mm2 in each triangle."""
    ab, ac = corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0]
    u, v = volts[:, 1] - volts[:, 0], volts[:, 2] - volts[:, 0]
    return np.hypot(u * ac[:, 1] - v * ab[:, 1], v * ab[:, 0] - u * ac[:, 0]) / np.abs(ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]) / RHO


def worst(mesh, whole):
    """The stretch with the highest rise on a solved net, and its hottest place: where the voltage is half way. whole: drop of the rail in mV."""
    volts, n = mesh.solution, mesh.size
    dense = []
    for layer, corners, index in mesh.elements:
        j = density(corners, volts[index])
        dense += [(layer, corners[j > WIDE].mean(1), index[j > WIDE], j[j > WIDE])]
    via = np.array([(a, b) for a, b, _, _ in mesh.barrels], int).reshape(-1, 2)
    via = via[np.isfinite(volts[via]).all(1)]
    links = np.concatenate([np.concatenate([i[:, :2], i[:, 1:]]) for _, _, i, _ in dense] + [via, np.array(mesh.ties, int).reshape(-1, 2)])
    _, part = connected_components(coo_matrix((np.ones(len(links)), links.T), shape=(n, n)), directed=False)
    nodes = np.unique(np.concatenate([i.ravel() for _, _, i, _ in dense] + [via.ravel()]))
    if not len(nodes):
        return dict(drop=0., rise=0., layer="-", at=(0., 0.), density=0.)
    low, high = np.full(n, np.inf), np.full(n, -np.inf)
    np.minimum.at(low, part[nodes], volts[nodes])
    np.maximum.at(high, part[nodes], volts[nodes])
    k = int(np.argmax(high - low))
    middle, found = (high[k] + low[k]) / 2, None
    for layer, centre, index, j in dense:
        mine = part[index[:, 0]] == k
        if mine.any():
            off = np.abs(volts[index[mine]].mean(1) - middle)
            i = int(np.argmin(off))
            if found is None or off[i] < found[0]:
                found = off[i], layer, centre[mine][i].round(1).tolist(), float(j[mine][i])
    drop = float(high[k] - low[k])
    if not drop * 1e3 <= whole * 1.001 + 1e-6:      # idle copper cannot be over the farthest load
        raise ValueError(f"stretch of {drop * 1e3:.1f} mV on a rail of {whole:.1f} mV")
    _, layer, at, j = found or (0, "via", (0., 0.), 0.)
    return dict(drop=drop * 1e3, rise=thermal.neck_rise(drop), layer=layer, at=at, density=j)


def main(path, only):
    cases = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"][0]["currents_A"]
    board = routing.load(Path(path), Path(path).with_suffix(".kicad_pro"))
    print(f"{path}, md5 {hashlib.md5(Path(path).read_bytes()).hexdigest()[:8]}\n")
    print("| Rail | Current | Drop, whole rail | Rise at most, whole rail | Drop, worst stretch | Rise at most, that stretch | Its hottest place | Loss, whole rail |\n|---|---|---|---|---|---|---|---|")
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
            r = worst(mesh, whole)
        except Exception as e:      # a net that cannot be calculated must fail, not vanish
            bad.append(f"{name}: {str(e)[:120]}")
            continue
        if not r["rise"] <= thermal.NECK_RISE:
            bad.append(f"{name}: up to {r['rise']:.1f} K cannot be ruled out")
        print(f"| {name} | {-currents[source]:.2f} A | {whole:.1f} mV | {thermal.neck_rise(whole / 1e3):.1f} K | {r['drop']:.1f} mV | {r['rise']:.1f} K | "
              f"{r['layer'].removesuffix('.Cu')} at ({r['at'][0]}, {r['at'][1]}), {r['density']:.0f} A/mm2 | {sum(i * drops[p] for p, i in loads.items()):.0f} mW |")
    bad += [f"{n}: no such net in rea/critical.json" for n in set(only) - seen]
    if not seen:
        bad.append("no net calculated")
    print("\n" + ("FAIL " + "; ".join(bad) if bad else f"PASS every stretch at most {thermal.NECK_RISE:g} K"))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
