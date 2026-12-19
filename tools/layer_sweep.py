"""Reassign complete interior artworks on the published half-ounce HDI profile.

Keep F/B, laser receiver, opposite ground, every trace and every via fixed.
The two remaining planes move together with their zones and reliefs. A signal
must retain an unobstructed path to its checked GND artwork for its old return
evidence to be reusable. Even then the new separation and transitions matter.
No artwork is written by this sensitivity study.
"""

import argparse
import hashlib
import itertools
import json
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

from channel_sections import STACKS, alternate
from rea_hardware import hispeed
from rea_hardware import quasitem as qs
from rea_hardware import routing as rt
from rea_hardware.gates import GateResult, critical, line_sections
from shapely import LineString, STRtree, union_all

INTERIOR = tuple(f"In{i}.Cu" for i in range(2, 8))


def measured_z(section, n, cache):
    if (section, n) not in cache:
        odd = section.pair_gap is not None
        cache[section, n] = qs.solve(section, "odd" if odd else "single", resolution=n)[
            "modal_ohm"
        ] * (2 if odd else 1)
    return cache[section, n]


def calculator(st, cfg, cache):
    # JLCPCB web calculator, 19 Dec 2026. Non-coplanar. L3 is KiCad In2.
    # Values as displayed, including rounding of differential gaps.
    data = [
        ("F.Cu", None, 50, 0.1115, None),
        ("In2.Cu", "L5", 50, 0.2489, None),
        ("In2.Cu", "L5", 100, 0.1029, 0.1049),
        ("In2.Cu", "L5", 100, 0.1313, 0.1351),
        ("In2.Cu", "L5", 90, 0.1349, 0.0950),
        ("In2.Cu", "L5", 90, 0.2062, 0.1699),
        ("In2.Cu", "L4", 50, 0.0848, None),
        ("In2.Cu", "L4", 100, 0.0671, 0.1351),
        ("In2.Cu", "L4", 90, 0.0742, 0.0950),
        ("In2.Cu", "L4", 90, 0.0922, 0.1699),
    ]
    out = []
    for layer, ref, target, w, gap in data:
        alt = (
            replace(st, power_layers=(st.power_layers - {"In4.Cu"}) | {"In3.Cu"})
            if ref == "L4"
            else st
        )
        s = line_sections.section(alt, layer, w, gap, cfg)
        ohm = measured_z(s, 64, cache)
        out.append(
            {
                "signal": layer,
                "reference": hispeed.reference_layers(alt, layer),
                "target_ohm": target,
                "calc_width_mm": w,
                "calc_gap_mm": gap,
                "model_ohm": round(ohm, 5),
                "difference_percent": round(100 * (ohm / target - 1), 4),
            }
        )
    return out


def overlaps(board, selected, signals):
    """Per pair of layers, critical centerline length projected on foreign trace copper.

    Count each selected trace in both layers. Count overlapped parts of one
    trace once. Crossings, parallel runs and mates are included. A measure
    of exposure, not a crosstalk amplitude or a length of coupled pairs.
    """
    copper = defaultdict(list)
    for t in board.tracks:
        if t.layer in signals and t.length:
            line = LineString((t.a, t.b))
            copper[t.layer].append((t.net, line, line.buffer(t.w / 2)))
    result = {}
    for x, y in itertools.combinations(sorted(signals), 2):
        length = 0.0
        for a, b in [(x, y), (y, x)]:
            tree = STRtree([p for _, _, p in copper[b]])
            for net, line, _ in copper[a]:
                if net not in selected:
                    continue
                shapes = [
                    copper[b][j][2]
                    for j in tree.query(line, predicate="intersects")
                    if copper[b][j][0] != net
                ]
                if shapes:
                    length += line.intersection(union_all(shapes)).length
        result[frozenset((x, y))] = length
    return result


def evaluate(st, artworks, profile, refs, paths, weights, overlap, cache):
    dst = dict(zip(artworks, INTERIOR, strict=True))
    remap = lambda k: dst.get(k, k)
    stack = replace(st, power_layers={remap(k) for k in st.power_layers})
    screened = 0.0
    worst = 0.0
    near = 0.0
    for old, ref in refs.items():
        new = remap(old)
        ground = remap(ref)
        if ground not in hispeed.reference_layers(stack, new):
            screened += weights[old]
        worst = max(worst, line_sections._span(stack, new, ground)[0])
        if (
            min(
                line_sections._span(stack, new, plane)[0]
                for plane in hispeed.reference_layers(stack, new)
            )
            < 0.10
        ):
            near += weights[old]
    cross = 0.0
    for idx, (x, y) in enumerate(itertools.pairwise(artworks), start=2):
        if stack.gaps[idx][0] < 0.10:
            cross += overlap.get(frozenset((x, y)), 0.0)
    errors = 0
    outside = 0.0
    singles = 0.0
    squares = 0.0
    for name, row in paths.items():
        off = 0.0
        for a in row["sections"]:
            geo = a["geometry"]
            s = line_sections.section(
                stack, remap(a["layer"]), geo["width"], geo["pair_gap"], profile
            )
            z = measured_z(s, profile.resolution, cache)
            err = z / row["target_ohm"] - 1
            squares += a["length_mm"] * err**2
            if abs(err) > profile.tolerance:
                off += a["length_mm"]
        errors += int(not row["sections"] or off >= profile.report_length_mm)
        outside += off
        if name.startswith("DDR_") and "/" not in name:
            singles += off
    return {
        "old_In_at_new_In2_to_In7": [int(k[2]) for k in artworks],
        "errors": errors,
        "outside_mm": round(outside, 5),
        "DDR_singles_outside_mm": round(singles, 5),
        "weighted_squared_fraction_mm": round(squares, 4),
        "screened_old_GND_mm": round(screened, 5),
        "worst_old_GND_distance_mm": round(worst, 6),
        "near_plane_mm": round(near, 5),
        "close_broadside_mm": round(cross, 5),
    }


def study(pcb, cfg):
    b = rt.load(pcb)
    if set(b.power_layers) != {"In1.Cu", "In4.Cu", "In5.Cu", "In8.Cu"} or any(
        set(b.span(v)) & set(INTERIOR) and not set(INTERIOR) <= set(b.span(v))
        for v in b.vias
    ):
        raise ValueError(
            "Interior reordering requires this plane layout and all interior vias to span the region"
        )
    st = alternate(b.stack, STACKS[0])
    cache = {}
    p = cfg.line_sections
    r = GateResult("lines", "electrical", "Geometry")
    line_sections.check(b, cfg.groups, p, r)
    if any(f.where == "cross section" for f in r.findings):
        raise ValueError(r.findings)
    paths = r.metrics["line_sections"]["paths"]
    selected = {n for k in paths for n in k.split("/")}
    signals = set(INTERIOR) - set(st.power_layers)
    overlap = overlaps(b, selected, signals)
    weights = defaultdict(float)
    for t in b.tracks:
        if t.net in selected:
            weights[t.layer] += t.length
    results = [
        evaluate(
            st, arts, p, cfg.filled_reference.layers, paths, weights, overlap, cache
        )
        for arts in itertools.permutations(INTERIOR)
    ]
    old = results[0]
    clear = [a for a in results if a["screened_old_GND_mm"] == 0]
    guard = [
        a
        for a in clear
        if a["worst_old_GND_distance_mm"] <= old["worst_old_GND_distance_mm"]
        and a["close_broadside_mm"] <= old["close_broadside_mm"]
    ]

    def rank(a):
        return (
            a["errors"],
            a["outside_mm"],
            a["weighted_squared_fraction_mm"],
            a["close_broadside_mm"],
            a["worst_old_GND_distance_mm"],
        )

    return {
        "board_sha256": hashlib.sha256(pcb.read_bytes()).hexdigest(),
        "name": STACKS[0],
        "calculator": calculator(st, p, cache),
        "critical_mm": dict(sorted(weights.items())),
        "overlaps_mm": {",".join(sorted(k)): round(v, 5) for k, v in overlap.items()},
        "total": len(results),
        "old_ground_unscreened": len(clear),
        "no_worse_distance_and_overlap": len(guard),
        "old": old,
        "best": min(results, key=rank),
        "best_unscreened": min(clear, key=rank),
        "best_guarded": min(guard, key=rank),
        "least_DDR_singles_outside": min(
            results, key=lambda a: a["DDR_singles_outside_mm"]
        ),
        "least_outside": min(results, key=lambda a: a["outside_mm"]),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    root = p.parse_args().root
    (pcb,) = (root / "hardware").glob("*.kicad_pcb")
    config = critical.Design.model_validate_json(
        (root / "rea/critical.json").read_bytes()
    )
    print(json.dumps(study(pcb, config), indent=2))
