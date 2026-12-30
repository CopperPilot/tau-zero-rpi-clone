"""Write the impedance table that JLCPCB asks for inside the Gerber zip.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/impedance_table.py board.kicad_pcb out.txt [--zip gerbers.zip] [--draft]

Read from the board: layers, stack, track widths, spacing of the pairs, lengths and positions. Read from rea/spec.yaml: nets, type and target
of every group with an impedance, and the name of the stackup. The RF feed has no group there: its target, and the assumptions of our own
impedance figure, come from section line_sections of rea/critical.json. No width or spacing is typed in here.

A row needs at least one net with report_length_mm (rea/critical.json) in that geometry. Shorter sections are named below the table, not
dropped. A controlled net without tracks, or with any land that KiCad's connectivity does not reach, stops the tool. Other nets are not looked at,
so DRC still has to report no open connection before an order.

Two tracks of a pair count as coupled wherever they are within three widths (line_sections), parallel or not. Runs that are not parallel have no
one spacing for the table, so they are named below it. The impedance is judged step by step at the local spacing, and all pieces outside the
tolerance are added up per line, however short: report_length_mm of them stops the tool.

Where a pair is coupled over at least half of its length, its pieces that run alone are named below the table by layer, width and length. They have
the limits of ALONE. For USB and DDR they come from the interface and not from the order, HDMI keeps the +/-10 % of the table.
The calculated value is compared, without the tolerance of the factory.

A pair that is coupled over less than half of its length also gets rows for its two tracks alone, and is listed with its share. Two lines that
do not couple are two single lines of half the target. A row whose calculated impedance is outside the tolerance of line_sections stops the tool too. --draft writes the table anyway, marked as a draft, and never into a zip.
A draft with a row outside the tolerance still ends with an error.
Our calculated impedance goes to the terminal only, so that JLCPCB adjusts to the target and not to our estimate.
"""
import argparse
from collections import defaultdict
import json
from math import ceil
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import zipfile

import yaml

from rea_hardware import hispeed, quasitem, rail_islands, routing, sexpr
from rea_hardware.gates import line_sections as ls
from rea_hardware.gates.reference import filled_planes
from shapely import LineString, Point

if __package__:
    from . import kicad_time
else:
    import kicad_time

kicad_time.use()

ROOT = Path(__file__).resolve().parents[2]
NAME = "impedance-table.txt"
HALF = "single-ended, half of a pair"
STEP_MM = .05
# Differential impedance of a pair where its two tracks run alone: lowest, highest, source.
ALONE = {
    "USB": (70., 110., "USB 2.0 7.1.6.2 p144, through impedance of a high-speed port at a 400 ps edge"),
    # HDMI 1.3 has no limit for the lines of a source. The 85 to 115 ohm of its Table 4-20 are for a sink and are not used.
    "HDMI": (90., 110., "+/-10 % of the target, as in the table"),
}
# DDR3 states no range. Fastest differential edge of the DRAM (Samsung K4B4G1646E, Tables 19 and 23): 12 V/ns from -0.2 to +0.2 VDDQ at 1.35 V.
# No figure for the edges of the H616 is known.
DDR_EDGE_PS = .4 * 1.35 / 12 * 1000


def targets(spec, profile):
    """[(nets, target ohm)] for every net or pair with a target."""
    groups = [SimpleNamespace(**{"impedance_ohm": None, "diff_impedance_ohm": None, **g}) for g in spec["electrical"]["high_speed"]]
    named = [g.name for g in groups if g.impedance_ohm or g.diff_impedance_ohm]
    if lost := set(profile["groups"]) - set(named):
        raise ValueError(f"Groups without an impedance in the spec: {sorted(lost)}")
    cfg = ls.Profile.model_validate({**profile, "groups": named})
    return list(ls._nets(groups, cfg)), cfg


def longest(board, cfg, nets):
    """{(layer, width, gap): (length, centre)} of the longest single run of each geometry."""
    legs = [[t for t in board.tracks if t.net == n and t.length > 0] for n in nets]
    out = {}
    for t in legs[0]:
        runs = [(0., t.length, None)] if len(legs) == 1 else [(a, b, gap) for a, b, _, gap in ls._parallel(t, legs[1], cfg.parallel_widths)]
        for a, b, gap in runs:
            at = (a + b) / 2 / t.length
            spot = tuple(p + at * (q - p) for p, q in zip(t.a, t.b))
            out[t.layer, t.w, gap] = max(out.get((t.layer, t.w, gap), (0., None)), (b - a, spot))
    return out


def beside(board, cfg, nets):
    """[[(track, start, end, gap, width of the other track)]] for each net of a pair: its tracks in steps of STEP_MM. ``gap`` is the distance to
    the nearest track of the other net on the layer, edge to edge at the middle of the step, or None beyond parallel_widths. No angle is asked."""
    legs, out = [[t for t in board.tracks if t.net == n and t.length > 0] for n in nets], []
    for leg, mates in zip(legs, legs[::-1]):
        rows = []
        for t in leg:
            near = [(LineString([m.a, m.b]), m.w) for m in mates if m.layer == t.layer and m.length > 0]
            n = ceil(t.length / STEP_MM)
            for k in range(n):
                at = Point(*(p + (k + .5) / n * (q - p) for p, q in zip(t.a, t.b)))
                gap, w = min(((line.distance(at) - (t.w + w) / 2, w) for line, w in near), default=(None, None))
                far = gap is None or gap > cfg.parallel_widths * max(t.w, w) + 1e-7
                rows.append((t, k * t.length / n, (k + 1) * t.length / n, None if far else gap, None if far else w))
        out.append(rows)
    return out


def alone(nets, steps):
    """[(net, layer, width, length, (longest run, its centre))] of the parts of a pair that are not beside the other track."""
    out = []
    for net, rows in zip(nets, steps):
        mm, run, open_run = defaultdict(float), {}, None
        for t, a, b, gap, _ in rows:
            if gap is not None:
                open_run = None
                continue
            key = t.layer, t.w
            mm[key] += b - a
            open_run = (t, open_run[1]) if open_run and open_run[0] is t else (t, a)
            mid = (open_run[1] + b) / 2 / t.length
            run[key] = max(run.get(key, (0., None)), (b - open_run[1], tuple(p + mid * (q - p) for p, q in zip(t.a, t.b))), key=lambda r: r[0])
        out += [(net, *key, length, run[key]) for key, length in mm.items()]
    return out


def judge(board, cfg, ohm, steps, solve):
    """({(layer, width): [length, least gap, greatest gap]} of the steps beside the other net that no parallel section covers,
    [length outside the tolerance per net], {(layer, width, gap): ohm} of the worst of these).

    Each step counts as a section at its own gap. Where the widths differ, both are tried and the worse one counts. Copper that touches is outside."""
    rough, out, worst = {}, [], (0., None)
    for rows, mates in zip(steps, steps[::-1]):
        others, total, exact = {id(t): t for t, *_ in mates}.values(), 0., {}
        for t, a, b, gap, w in rows:
            if gap is None:
                continue
            values = [solve(t.layer, v, round(gap, 3), "odd") for v in {t.w, w}] if round(gap, 3) > 0 else [0.]
            z = max(values, key=lambda v: abs(v / ohm - 1))
            if abs(z / ohm - 1) > cfg.tolerance:
                total += b - a
                worst = max(worst, (abs(z / ohm - 1), (t.layer, t.w, round(gap, 3), z)), key=lambda r: r[0])
            if id(t) not in exact:
                exact[id(t)] = [(lo, hi) for lo, hi, *_ in ls._parallel(t, others, cfg.parallel_widths)]
            if not any(lo <= (a + b) / 2 <= hi for lo, hi in exact[id(t)]):
                row = rough.setdefault((t.layer, t.w), [0., gap, gap, defaultdict(float)])
                row[1:3] = min(row[1], gap), max(row[2], gap)
                row[3][t.net] += b - a
        out.append(total)
    return {k: [max(r[3].values()), r[1], r[2]] for k, r in rough.items()}, out, worst[1]


def interface(name):
    """Interface whose limits a group has, by the first part of its name in rea/spec.yaml."""
    return next((k for k in (*ALONE, "DDR") if name.split("_")[0] == k), None)


def judge_alone(kind, cfg, ohm, pieces):
    """What is wrong with the uncoupled ``pieces`` [(layer, width, mm, differential ohm, ps/mm)] of one net, or None.

    DDR: a piece whose way there and back is shorter than the edge reflects only that share of it. All pieces outside the tolerance together may
    reflect no more than a long line at the edge of the tolerance, which the table accepts."""
    low, high, _ = ALONE.get(kind, (ohm * (1 - cfg.tolerance), ohm * (1 + cfg.tolerance), ""))
    bad = [p for p in pieces if not low <= p[3] <= high]
    if not bad:
        return None
    layer, w, _, z, _ = max(bad, key=lambda p: abs(p[3] / ohm - 1))
    mm, worst = sum(p[2] for p in bad), f"worst {layer} {w:.4f}, {z:.1f} for {ohm:g} ohm"
    if kind == "DDR":
        back = sum(abs(z - ohm) / (z + ohm) * min(1, 2 * mm * ps / DDR_EDGE_PS) for _, _, mm, z, ps in bad)
        most = cfg.tolerance / (2 + cfg.tolerance)
        return f"{mm:.1f} mm alone reflect {100 * back:.1f} % of a {DDR_EDGE_PS:.0f} ps edge, at most {100 * most:.1f} %, {worst}" if back > most else None
    limit = f"{low:g} to {high:g} ohm" if kind else f"+/-{100 * cfg.tolerance:g} %"
    return f"{mm:.1f} mm alone outside {limit}, {worst}" if mm >= cfg.report_length_mm else None


def ground_gap(board, fills, nets, layer, width):
    """Smallest distance from a run of this width to a ground pour on its own layer."""
    pour = fills.get(layer)
    gaps = [LineString([t.a, t.b]).distance(pour) - width / 2 for t in board.tracks
            if pour is not None and t.net in nets and t.layer == layer and t.w == width and t.length > 0]
    return min(gaps, default=None)


def open_nets(board, nets):
    """["net: lands"] of every net whose lands are not all joined by copper, by KiCad's own connectivity."""
    lands = {n: sorted({f"{p.ref}.{p.num}" for p in board.pads if p.net == n and p.num}) for n in nets}
    out = [f"{n}: fewer than two lands on this net" for n, pins in lands.items() if len(pins) < 2]
    pairs = {(pins[0], pin): n for n, pins in lands.items() for pin in pins[1:]}
    if pairs:
        rows = rail_islands.check_refill(Path(board.path), required=list(pairs))["connections"]
        if {tuple(row["pads"]) for row in rows} != pairs.keys():
            raise ValueError("Connectivity is not known for every controlled net")
        lost = defaultdict(list)
        for row in rows:
            if not row["connected"]:
                lost[pairs[tuple(row["pads"])]].append(row["pads"])
        out += [f"{n}: {bad[0][0]} does not reach {', '.join(b for _, b in bad)}" for n, bad in lost.items()]
    return sorted(out)


def measure(pcb, spec, profile):
    board = routing.load(pcb)
    want = [float(v) for v in re.findall(r"(?:1080|3313|core) ([\d.]+)", spec["fab"]["stackup"])]
    if want != [h for h, _ in board.stack.gaps]:
        raise ValueError(f"Dielectric of the board {[h for h, _ in board.stack.gaps]} differs from rea/spec.yaml {want}")
    fills = filled_planes(sexpr.parse(Path(pcb).read_text()), "GND")
    lines, cfg = targets(spec, profile)
    rows, short, missing, cache = {}, defaultdict(float), [], {}
    rough, loose, far, apart, stray = {}, {}, {}, {}, []
    kinds = {n: interface(g["name"]) for g in spec["electrical"]["high_speed"] if g.get("diff_impedance_ohm") for n in g["nets"]}

    def solve(layer, w, gap, mode):
        s = ls.section(board.stack, layer, w, gap, cfg)
        if s not in cache:
            cache[s] = quasitem.solve(s, mode, resolution=cfg.resolution)
        return (1 if gap is None else 2) * cache[s]["modal_ohm"]

    def add(key, nets, mm, layer, reference, ohm, run):
        if mm < cfg.report_length_mm:
            short[key] += mm
            return
        row = rows.setdefault(key, dict(layer=layer, reference=reference, nets=[], mm=0., ohm=ohm, run=(0., None), ground=None))
        row["nets"] += nets
        row["mm"] += mm
        row["run"] = max(row["run"], run, key=lambda r: r[0])
        near = ground_gap(board, fills, nets, layer, key[3])
        if near is not None and near <= cfg.parallel_widths * key[3]:
            row["ground"] = min(near, row["ground"] or near)

    for nets, ohm in lines:
        try:
            path = ls._paths(board, cfg, nets, ohm, cache)
        except ValueError as exc:
            missing.append(f"{' / '.join(nets)}: {exc}")
            continue
        if not path["sections"]:
            missing.append(f"{' / '.join(nets)}: no parallel section")
            continue
        name, bad, worst = " / ".join(nets), [path["outside_mm"]], None
        if len(nets) == 2:
            steps = beside(board, cfg, nets)
            mixed, bad, worst = judge(board, cfg, ohm, steps, solve)
            for (layer, w), row in mixed.items():
                rough[board.copper.index(layer), ohm, w, name] = row
            single = alone(nets, steps)
            share = 1 - max(sum(r[3] for r in single if r[0] == net) / total for net, total in zip(nets, path["length_mm"]))
            if share < .5:
                loose[name] = share
                for net, layer, w, mm, run in single:
                    z = solve(layer, w, None, "single")
                    add((HALF, ohm / 2, board.copper.index(layer), w, None), [net], mm, layer, hispeed.reference_layers(board.stack, layer), z, run)
                    if abs(2 * z / ohm - 1) > cfg.tolerance:
                        bad[nets.index(net)] += mm
                        worst = worst or (layer, w, None, z)
            else:
                kind, pieces = kinds.get(nets[0]), {n: [] for n in nets}
                for net, layer, w, mm, _ in single:
                    z = 2 * solve(layer, w, None, "single")
                    pieces[net].append((layer, w, mm, z, cache[ls.section(board.stack, layer, w, None, cfg)]["delay_ps_mm"]))
                    apart.setdefault((board.copper.index(layer), ohm, w), dict(ohm=z, kind=kind, nets=[]))["nets"].append((net, mm))
                stray += [f"{name}: {n.rsplit('/', 1)[-1]} {said}" for n in nets if (said := judge_alone(kind, cfg, ohm, pieces[n]))]
        else:
            worst = max(((s["layer"], s["geometry"]["width"], None, s["ohm"]) for s in path["sections"]), key=lambda r: abs(r[3] / ohm - 1))
        if max(bad) >= cfg.report_length_mm:
            far[name] = (max(bad), ohm, worst)
        runs = longest(board, cfg, nets)
        for s in path["sections"]:
            g = s["geometry"]
            key = ("differential" if len(nets) == 2 else "single-ended", ohm, board.copper.index(s["layer"]), g["width"], g["pair_gap"])
            add(key, nets, s["length_mm"], s["layer"], s["reference"], s["ohm"], runs[s["layer"], g["width"], g["pair_gap"]])
    return SimpleNamespace(board=board, rows=dict(sorted(rows.items())), short=dict(sorted(short.items())), missing=missing, apart=dict(sorted(apart.items())), stray=stray, cfg=cfg,
                           rough=dict(sorted(rough.items())), loose=loose, far=far,
                           open=open_nets(board, sorted({n for nets, _ in lines for n in nets})))


def text(m, spec, draft):
    names, st = m.board.copper, m.board.stack
    say = lambda name: f"L{names.index(name) + 1} ({name})"  # noqa: E731
    out = ["IMPEDANCE CONTROL TABLE" + ("   *** DRAFT, BOARD NOT FINISHED, DO NOT USE FOR AN ORDER ***" if draft else ""),
           "Stackup: " + spec["fab"]["stackup"].split(",")[0] + f", {len(names)} layers. Tolerance +/-10 % (+/-5 ohm up to 50 ohm). All sizes in mm.",
           "Position: middle of the longest straight run, in the X/Y coordinates of the Gerber files.", ""]
    head = ("No", "Signal layer", "Reference layer", "Type", "Width", "Spacing", "GND gap", "Target", "Position X, Y", "Length")
    table = [head]
    for i, ((kind, ohm, _, w, gap), r) in enumerate(m.rows.items(), 1):
        x, y = r["run"][1]
        table.append((str(i), say(r["layer"]), " + ".join(map(say, r["reference"])), kind + (" coplanar" if r["ground"] is not None else ""), f"{w:.4f}",
                      "-" if gap is None else f"{gap:.3f}", "-" if r["ground"] is None else f"{r['ground']:.3f}", f"{ohm:g} ohm", f"{x:.3f}, {-y:.3f}", f"{r['mm']:.1f}"))
    wide = [max(map(len, col)) for col in zip(*table)]
    out += ["  ".join(c.ljust(n) for c, n in zip(row, wide)).rstrip() for row in table]
    out += ["", "Width: one track. Spacing: edge to edge inside the pair. GND gap: to ground copper on the same layer, where it is near enough to count."]
    if any(key[0] == HALF for key in m.rows):
        out.append("Half of a pair: the two tracks of a differential pair where they run apart. Each is a single line of half the pair's target.")
    out += ["", "Nets"]
    out += [f"{i:>3}  {', '.join(n.rsplit('/', 1)[-1] for n in dict.fromkeys(r['nets']))}" for i, r in enumerate(m.rows.values(), 1)]
    if m.short:
        out += ["", f"Not controlled, keep as drawn: sections under {m.cfg.report_length_mm:g} mm per net, at the lands of the chips and connectors."]
        byline = defaultdict(list)
        for (kind, ohm, c, w, _), mm in m.short.items():
            byline[c, kind, ohm].append((w, mm))
        for (c, kind, ohm), parts in sorted(byline.items()):
            widths = sorted({w for w, _ in parts})
            out.append(f"  {say(names[c])}, {kind} {ohm:g} ohm nets, width {' / '.join(f'{w:.4f}' for w in widths)}: {sum(mm for _, mm in parts):.1f} mm in total")
    if m.rough:
        out += ["", "Pairs whose tracks run beside each other but not parallel. The spacing changes along the run. Keep as drawn."]
        merged = {}
        for (c, ohm, w, name), (mm, low, high) in m.rough.items():
            row = merged.setdefault((c, ohm, w), [0., low, high, []])
            row[:3] = row[0] + mm, min(row[1], low), max(row[2], high)
            row[3] += [n.rsplit("/", 1)[-1] for n in name.split(" / ")]
        for (c, ohm, w), (mm, low, high, nets) in merged.items():
            out.append(f"  {say(names[c])}, {ohm:g} ohm, width {w:.4f}, spacing {low:.3f} to {high:.3f}, {mm:.1f} mm: {', '.join(nets)}")
    if m.loose:
        out += ["", "Pairs coupled over less than half of their length, in the table as two single lines as well:"]
        out += [f"  {' / '.join(n.rsplit('/', 1)[-1] for n in name.split(' / '))}: {100 * share:.0f} % of its length" for name, share in m.loose.items()]
    if m.apart:
        total = sum(mm for r in m.apart.values() for _, mm in r["nets"])
        out += ["", f"Pair tracks that do not run side by side (escapes, length tuning): {total:.1f} mm over both tracks. Keep as drawn."]
        for (c, ohm, w), r in m.apart.items():
            out.append(f"  {say(names[c])}, {ohm:g} ohm, width {w:.4f}: " + ", ".join(f"{n.rsplit('/', 1)[-1]} {mm:.1f} mm" for n, mm in r["nets"]))
    out += ["", "Stack in the board file, top to bottom (copper / dielectric thickness, Dk):"]
    for i, name in enumerate(names):
        out.append(f"  {say(name)} {st.cu_t[name]:g}" + (f" / {st.gaps[i][0]:g}, {st.gaps[i][1]:g}" if i < len(st.gaps) else ""))
    if m.open:
        out += ["", "OPEN connections on controlled nets:"] + [f"  {row}" for row in m.open]
    if m.missing:
        out += ["", "MISSING, not routed yet:"] + [f"  {row}" for row in m.missing]
    return "\n".join(out) + "\n"


def outside(m):
    """Rows whose calculated impedance misses the target by more than the tolerance of line_sections."""
    return {key: r for key, r in m.rows.items() if abs(r["ohm"] / key[1] - 1) > m.cfg.tolerance}


def summary(m):
    far = outside(m)
    return [f"{i:>3} {r['layer']:7} {key[0]} {key[3]:.4f} / {key[4] or '-'}: about {r['ohm']:.1f} ohm calculated, target {key[1]:g}"
            + (", OUTSIDE the tolerance" if key in far else "") for i, (key, r) in enumerate(m.rows.items(), 1)] + [
        f"    {m.board.copper[c]:7} pair alone {w:.4f}: about {r['ohm']:.1f} ohm calculated, target {ohm:g}, "
        + (f"allowed {ALONE[r['kind']][0]:g} to {ALONE[r['kind']][1]:g}" if r["kind"] in ALONE else "by electrical length" if r["kind"] else
           f"+/-{100 * m.cfg.tolerance:g} %") + ": " + ", ".join(f"{n.rsplit('/', 1)[-1]} {mm:.1f} mm" for n, mm in r["nets"])
        for (c, ohm, w), r in m.apart.items()]


def refusal(m):
    far = outside(m)
    lines = [f"{name}: {mm:.1f} mm in all outside +/-{100 * m.cfg.tolerance:g} %, worst {w[0]} {w[1]:.4f} / {'-' if w[2] is None else w[2]}, "
             f"{w[3]:.1f} for {ohm / (2 if w[2] is None and ' / ' in name else 1):g} ohm" for name, (mm, ohm, w) in m.far.items()]
    return "; ".join(([rows] if far and (rows := row_refusal(m, far)) else []) + lines + m.stray)


def row_refusal(m, far):
    return (f"{len(far)} row{'s' * (len(far) > 1)} outside +/-{100 * m.cfg.tolerance:g} %: "
                    + "; ".join(f"{r['layer']} {key[0]} {key[3]:.4f} / {key[4] or '-'}, {r['ohm']:.1f} for {key[1]:g} ohm" for key, r in far.items()))


def write(pcb, out, spec, profile, archive=None, draft=False):
    m = measure(pcb, spec, profile)
    if m.missing and not draft:
        raise ValueError(f"{len(m.missing)} nets have no measured section, first: {m.missing[0]}")
    if m.open and not draft:
        raise ValueError(f"{len(m.open)} controlled nets with an open connection: {'; '.join(m.open)}")
    if refusal(m) and not draft:
        raise ValueError("\n".join([refusal(m), *summary(m)]))
    if archive and draft:
        raise ValueError("A draft does not go into a Gerber zip")
    body = text(m, spec, draft)
    if not body.isascii():
        raise ValueError("Table is not plain ASCII")
    if archive:
        with zipfile.ZipFile(archive, "a", zipfile.ZIP_DEFLATED) as z:
            if NAME in z.namelist():
                raise ValueError(f"{NAME} is already in {archive}. Export the Gerbers again")
            z.writestr(NAME, body)
    Path(out).write_text(body)
    return m


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--zip", type=Path, help="existing Gerber zip that gets the table")
    cli.add_argument("--draft", action="store_true", help="write the table of an unfinished board")
    args = cli.parse_args()
    try:
        found = write(args.pcb, args.out, yaml.safe_load((ROOT / "rea/spec.yaml").read_text()),
                      json.loads((ROOT / "rea/critical.json").read_text())["line_sections"], args.zip, args.draft)
    except ValueError as exc:
        sys.exit(f"No table: {exc}")
    print(*summary(found), sep="\n")
    print(f"{args.out}: {len(found.rows)} rows, {len(found.missing)} nets missing, {len(found.open)} with an open connection")
    if bad := refusal(found):
        sys.exit(f"The draft does not pass: {bad}")


if __name__ == "__main__":
    main()
