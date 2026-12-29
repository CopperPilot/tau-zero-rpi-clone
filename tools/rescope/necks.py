"""Heating of the narrowest copper on each supply net that carries over 1 A: python tools/rescope/necks.py BOARD [NET ...]

Prints the table of TABLES.md 5e. Exit 1 when a neck warms by more than thermal.NECK_RISE, or a net cannot be calculated.
Copper at 85 C, currents from dc_drop in rea/critical.json. Zones must be filled. Ground is left out: it is planes.
Neck: the stretch around the highest mean current density where that density is at least half of it. The density is taken on 99 lines of
equal voltage; current that crosses such a line in a via is not in the copper and is not counted."""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

import thermal
from rea_hardware import routing
from rea_hardware.gates import dc_drop

ROOT = Path(__file__).resolve().parents[2]
RHO = 1.7241e-5 * (1 + .00393 * 65)     # ohm mm at 85 C


def thick(layer):
    return .035 if layer in ("F.Cu", "B.Cu") else .0152


def cut(mesh, level):
    """Copper on the line of one voltage: (width per layer in mm, middle points per layer, current in the copper in A)."""
    width, points, current = {}, {}, 0.
    for layer, corners, index in mesh.elements:
        volts = mesh.solution[index]
        hit = (volts.min(1) < level) & (volts.max(1) >= level)
        for t, v in zip(corners[hit], volts[hit]):
            ends = [t[a] + (t[b] - t[a]) * (level - v[a]) / (v[b] - v[a]) for a, b in ((0, 1), (1, 2), (2, 0)) if (v[a] < level) != (v[b] < level)]
            if len(ends) != 2:
                continue
            w = float(np.hypot(*(ends[0] - ends[1])))
            width[layer] = width.get(layer, 0) + w
            points.setdefault(layer, []).append((ends[0] + ends[1]) / 2)
            sides = np.array([t[1] - t[0], t[2] - t[0]])
            if abs(np.linalg.det(sides)) > 1e-12:
                current += w * thick(layer) * float(np.hypot(*np.linalg.solve(sides, [v[1] - v[0], v[2] - v[0]]))) / RHO
    return width, points, current


def neck(mesh, drops, loads):
    """The narrowest stretch of a solved net. drops in mV, loads {pad: A}, both without the source."""
    end = max(drops[p] for p in loads)
    lines = [cut(mesh, f * end / 1000) for f in np.linspace(.01, .99, 99)]
    area = [sum(w * thick(k) for k, w in line[0].items()) for line in lines]
    density = [line[2] / a if a > 5e-4 else 0 for line, a in zip(lines, area)]
    top = first = last = int(np.argmax(density))
    while first > 0 and density[first - 1] >= density[top] / 2:
        first -= 1
    while last < 98 and density[last + 1] >= density[top] / 2:
        last += 1
    width, points, current = lines[top]
    widest = max(width, key=width.get)
    volt = (last - first + 1) * .01 * end / 1000
    return dict(whole=end, neck=volt * 1e3, rise=thermal.neck_rise(volt), current=current, at=np.mean(points[widest], 0).round(1).tolist(),
                copper=" + ".join(f"{k.removesuffix('.Cu')} {w:.2f}" for k, w in width.items()), loss=sum(i * drops[p] for p, i in loads.items()))


def main(path, only):
    cases = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"][0]["currents_A"]
    board = routing.load(Path(path), Path(path).with_suffix(".kicad_pro"))
    print(f"{path}, md5 {hashlib.md5(Path(path).read_bytes()).hexdigest()[:8]}\n")
    print("| Rail | Current at the neck | Drop, whole rail | Drop, neck | Copper at the neck | Rise at the neck | Loss, whole rail |\n|---|---|---|---|---|---|---|")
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
        except Exception as e:      # a net that cannot be calculated must fail, not vanish
            bad.append(f"{name}: {str(e)[:120]}")
            continue
        r = neck(mesh, drops, loads)
        if not r["rise"] <= thermal.NECK_RISE:
            bad.append(f"{name}: {r['rise']:.1f} K")
        print(f"| {name} | {r['current']:.2f} A | {r['whole']:.1f} mV | {r['neck']:.1f} mV | {r['copper']} mm at ({r['at'][0]}, {r['at'][1]}) | {r['rise']:.2f} K | {r['loss']:.0f} mW |")
    bad += [f"{n}: no such net in rea/critical.json" for n in set(only) - seen]
    if not seen:
        bad.append("no net calculated")
    print("\n" + ("FAIL " + "; ".join(bad) if bad else f"PASS every neck at most {thermal.NECK_RISE:g} K"))
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
