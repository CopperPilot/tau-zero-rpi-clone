"""The bulk capacitance of VDD_CPU, VDD_SYS and VCC-DRAM stands at the SoC, not at the PMIC, whatever the parts are called.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/bulk_place.py [board.kicad_pcb]

Allwinner's guide (p9) wants this capacitance "close to the pins" and gives no distance. MAX_BALL_MM and MAX_VIA_MM are our own choice.
Counted is every capacitor of the rail that passes check(): near a ball, nearer to it than to the inductor, with a GND via of its own. Together they
must reach the nominal value that the guide draws at the SoC. The sum alone lets one large part stand for all, so the small ones that the guide draws
"close to SOC" are counted as well: NEAR. Their distance is not the guide's figure but that of
the farthest 2.2 uF part of the reference board on the same rail, measured with this script. It has 7 of them on VDD_SYS and 4 on VDD_CPU. The capacitors at the inductor belong to the converter: converter_caps.py.
Distances run from land centre to land centre through the copper of the net (lands, tracks, refilled pours), from layer to layer only at
vias, whose height is not counted. They are measured on a grid and may read up to 3 % long.
"""
import argparse
import heapq
import math
from pathlib import Path

import numpy as np
from shapely import LineString, Point, contains_xy, unary_union

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
# rail: (land of its inductor, nominal uF at the SoC, H616 guide V1.0 p9 as in docs/fab/electrical/TABLES.md 2b)
RAILS = {"+0V9_VDD_CPU": ("LP2.2", 22 + 3 * 2.2), "+0V9_VDD_SYS": ("LP1.2", 2 * 22 + 2 * 2.2), "+1V35_VCC_DRAM": ("LP3.2", 10)}
# rail: (number of small capacitors, nominal uF of each, most mm to a ball). Number and value from the same drawing: C6, C8, C10 and C14, C16. Its places marked NC are not counted.
NEAR = {"+0V9_VDD_CPU": (3, 2.2, 2.15), "+0V9_VDD_SYS": (2, 2.2, 2.55)}
MAX_BALL_MM, MAX_VIA_MM = 5.0, 1.0
SOC, GRID, REACH = "U1", .05, 25.
STEPS = [(i, j, math.hypot(i, j) * GRID) for i in range(-2, 3) for j in range(-2, 3) if math.gcd(i, j) == 1]


def copper(board, fills, net):
    """{layer: polygon} of one net."""
    parts = {layer: [g for on, n, g, _ in fills if (on, n) == (layer, net)] for layer in board.copper}
    for layer in parts:
        parts[layer] += [p.geom() for p in board.pads if p.net == net and p.on(layer)]
        parts[layer] += [LineString((t.a, t.b)).buffer(t.w / 2) for t in board.tracks if (t.net, t.layer) == (net, layer)]
    for v in board.vias:
        if v.net == net:
            for layer in board.span(v):
                parts[layer].append(Point(v.x, v.y).buffer(v.size / 2))
    return {layer: unary_union(p) for layer, p in parts.items() if p}


def distances(board, shapes, net, start, targets):
    """Shortest way in mm from the land start to each land of targets. A land that cannot be reached is left out."""
    side = int(2 * REACH / GRID) + 1
    x0, y0 = start.x - REACH, start.y - REACH
    xs, ys = np.meshgrid(x0 + np.arange(side) * GRID, y0 + np.arange(side) * GRID, indexing="ij")
    free = {layer: contains_xy(shape, xs, ys) for layer, shape in shapes.items()}

    def cell(x, y):
        return round((x - x0) / GRID), round((y - y0) / GRID)

    jumps = {}
    for v in list(board.vias) + [p for p in board.pads if p.drill]:
        if v.net == net:
            layers = [n for n in (board.span(v) if hasattr(v, "size") else board.copper) if n in free]
            for layer in layers:
                jumps[layer, *cell(v.x, v.y)] = layers
    goal = {(layer, *cell(p.x, p.y)): f"{p.ref}.{p.num}" for p in targets for layer in free if p.on(layer)}
    best = {(layer, *cell(start.x, start.y)): 0. for layer in free if start.on(layer)}
    queue, found = [(d, k) for k, d in best.items()], {}
    while queue and len(found) < len(set(goal.values())):
        d, key = heapq.heappop(queue)
        if d > best[key]:
            continue
        if key in goal:
            found.setdefault(goal[key], d)
        layer, i, j = key
        ways = [((layer, i + a, j + b), step) for a, b, step in STEPS] + [((other, i, j), 0.) for other in jumps.get(key, ())]
        for (on, a, b), step in ways:
            if 0 <= a < side and 0 <= b < side and free[on][a, b] and d + step < best.get((on, a, b), math.inf):
                # a step of two cells must not jump over a gap
                if on == layer and abs(a - i) + abs(b - j) == 3 and not (free[on][(a + i) // 2, (b + j) // 2] and free[on][-((-a - i) // 2), -((-b - j) // 2)]):
                    continue
                best[on, a, b] = d + step
                heapq.heappush(queue, (d + step, (on, a, b)))
    return found


def ground_via(board, shapes, land):
    """Distance in mm from the land centre to the nearest GND via that is joined to it on its own face and to no nearer land of another part."""
    out = []
    for layer in ("F.Cu", "B.Cu"):
        if not land.on(layer):
            continue
        own = [g for g in getattr(shapes[layer], "geoms", [shapes[layer]]) if g.intersects(land.geom())]
        others = [p for p in board.pads if p.net == "GND" and p.ref != land.ref and p.on(layer)]
        for v in board.vias:
            at = Point(v.x, v.y)
            gap = math.dist((v.x, v.y), (land.x, land.y))
            if v.net == "GND" and any(g.covers(at) for g in own) and all(p.geom().distance(at) > land.geom().distance(at) for p in others):
                out.append(gap)
    return min(out, default=None)


def check(board, fills, parts):
    """(measured rows, problems)."""
    pads, rows, bad = {f"{p.ref}.{p.num}": p for p in board.pads}, {}, []
    for ref, (net, inductor) in parts.items():
        wanted = {f"{ref}.1": net, f"{ref}.2": "GND", inductor: net}
        if wrong := [f"{pin} on {net}" for pin, net in wanted.items() if pin not in pads or pads[pin].net != net]:
            bad.append(f"{ref}: not on the board: {', '.join(wrong)}")
            continue
        balls = [p for p in board.pads if p.ref == SOC and p.net == net]
        way = distances(board, copper(board, fills, net), net, pads[f"{ref}.1"], balls + [pads[inductor]])
        near = min((d, pin) for pin, d in way.items() if pin != inductor) if way.keys() - {inductor} else (None, None)
        row = rows[ref] = dict(ball=near[1], ball_mm=near[0], inductor_mm=way.get(inductor), via_mm=ground_via(board, copper(board, fills, "GND"), pads[f"{ref}.2"]))
        if row["ball_mm"] is None:
            bad.append(f"{ref}: no copper of {net} joins it to a ball of {SOC} within {REACH:.0f} mm")
        else:
            if row["ball_mm"] > MAX_BALL_MM:
                bad.append(f"{ref}: {row['ball_mm']:.2f} mm to the nearest ball {near[1]}, over {MAX_BALL_MM} mm (our choice)")
            if row["inductor_mm"] is not None and row["ball_mm"] >= row["inductor_mm"]:
                bad.append(f"{ref}: not nearer to the SoC ({row['ball_mm']:.2f} mm) than to {inductor} ({row['inductor_mm']:.2f} mm)")
        if row["via_mm"] is None or row["via_mm"] > MAX_VIA_MM + 1e-6:
            bad.append(f"{ref}: no GND via of its own within {MAX_VIA_MM} mm of pad 2 (our choice)")
    return rows, bad


def at_soc(board, fills, uF):
    """({rail: (uF counted, uF asked)}, rows of check(), {capacitor: why it does not count}, problems). uF: {capacitor: nominal value}."""
    sums, rows, out, bad = {}, {}, {}, []
    for net, (inductor, asked) in RAILS.items():
        grounded = {p.ref for p in board.pads if p.net == "GND"}
        parts = {p.ref: (net, inductor) for p in board.pads if p.net == net and p.ref in grounded and uF.get(p.ref)}
        measured, wrong = check(board, fills, parts)
        rows |= measured
        why = {ref: "; ".join(w.partition(": ")[2] for w in wrong if w.startswith(f"{ref}:")) for ref in parts}
        out |= {ref: text for ref, text in why.items() if text}
        have = sum(uF[ref] for ref in parts if not why[ref])
        sums[net] = have, asked
        if have < asked - 1e-9:
            bad.append(f"{net}: {have:.4g} uF at {SOC}, at least {asked:.4g} asked (H616 guide p9). Not counted: "
                       + (", ".join(f"{ref} {uF[ref]:g} uF ({out[ref]})" for ref in parts if why[ref]) or "none"))
        count, small, most = NEAR.get(net, (0, 0, 0))
        close = [ref for ref in parts if not why[ref] and measured[ref]["ball_mm"] <= most]
        good = [ref for ref in close if uF[ref] >= small - 1e-9]
        if len(good) < count:
            bad.append(f"{net}: {len(good)} of {count} capacitors of {small:g} uF or more within {most} mm of a ball (number and value: H616 guide p9; "
                       f"distance: the reference board). There: {', '.join(f'{ref} {uF[ref]:g} uF' for ref in close) or 'none'}")
    return sums, rows, out, bad


def main():
    from rea_hardware import decap, routing
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    values = {ref: decap.microfarads(text) for ref, text in decap.values(pcb).items()}
    sums, rows, out, bad = at_soc(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb), values)
    for net, (have, asked) in sums.items():
        print(f"{net}: {have:.4g} uF at {SOC}, {asked:.4g} asked")
    for ref, row in rows.items():
        print(ref, ", ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in row.items()) + (f". Not counted: {out[ref]}" if ref in out else ""))
    for line in bad:
        print("ERROR", line)
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
