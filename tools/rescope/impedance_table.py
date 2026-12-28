"""Write the impedance table that JLCPCB asks for inside the Gerber zip.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/impedance_table.py board.kicad_pcb out.txt [--zip gerbers.zip] [--draft]

Read from the board: layers, stack, track widths, spacing of the pairs, lengths and positions. Read from rea/spec.yaml: nets, type and target
of every group with an impedance, and the name of the stackup. The RF feed has no group there: its target, and the assumptions of our own
impedance figure, come from section line_sections of rea/critical.json. No width or spacing is typed in here.

A row needs at least one net with report_length_mm (rea/critical.json) in that geometry. Shorter sections are named below the table, not
dropped. A controlled net without tracks, or with any land that KiCad's connectivity does not reach, stops the tool. Other nets are not looked at,
so DRC still has to report no open connection before an order.

A pair that runs apart for more than half of its length also gets rows for its two tracks alone. Two lines that do not couple are two single
lines of half the target. A row whose calculated impedance is outside the tolerance of line_sections stops the tool too. --draft writes the table anyway, marked as a draft, and never into a zip.
A draft with a row outside the tolerance still ends with an error.
Our calculated impedance goes to the terminal only, so that JLCPCB adjusts to the target and not to our estimate.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import zipfile

import yaml

from rea_hardware import hispeed, quasitem, rail_islands, routing, sexpr
from rea_hardware.gates import line_sections as ls
from rea_hardware.gates.reference import filled_planes
from shapely import LineString

ROOT = Path(__file__).resolve().parents[2]
NAME = "impedance-table.txt"
HALF = "single-ended, half of a pair"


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


def alone(board, cfg, nets, sections):
    """[(net, layer, width, length, (longest run, its centre))] of the parts of a pair that do not run beside the other track."""
    legs, out = [[t for t in board.tracks if t.net == n and t.length > 0] for n in nets], []
    for net, leg, mates in zip(nets, legs, legs[::-1]):
        mm, run = defaultdict(float), {}
        for t in leg:
            key = t.layer, t.w
            mm[key] += t.length
            at = 0.
            for a, b in [(a, b) for a, b, *_ in ls._parallel(t, mates, cfg.parallel_widths)] + [(t.length, t.length)]:
                mid = (at + a) / 2 / t.length
                run[key] = max(run.get(key, (0., None)), (a - at, tuple(p + mid * (q - p) for p, q in zip(t.a, t.b))), key=lambda r: r[0])
                at = b
        for s in sections:
            mm[s["layer"], s["geometry"]["width"]] -= s["length_mm"]
        out += [(net, *key, left, run[key]) for key, left in mm.items() if left > 1e-6]
    return out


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
    rows, short, missing, apart, cache = {}, defaultdict(float), [], 0., {}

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
        halves = alone(board, cfg, nets, path["sections"]) if len(nets) == 2 and max(path["unmodeled_mm"]) > path["modeled_mm"] else []
        apart += 0. if halves else sum(path["unmodeled_mm"])
        for net, layer, w, mm, run in halves:
            s = ls.section(board.stack, layer, w, None, cfg)
            if s not in cache:
                cache[s] = quasitem.solve(s, "single", resolution=cfg.resolution)
            add((HALF, ohm / 2, board.copper.index(layer), w, None), [net], mm, layer, hispeed.reference_layers(board.stack, layer),
                cache[s]["modal_ohm"], run)
        runs = longest(board, cfg, nets)
        for s in path["sections"]:
            g = s["geometry"]
            key = ("differential" if len(nets) == 2 else "single-ended", ohm, board.copper.index(s["layer"]), g["width"], g["pair_gap"])
            add(key, nets, s["length_mm"], s["layer"], s["reference"], s["ohm"], runs[s["layer"], g["width"], g["pair_gap"]])
    return SimpleNamespace(board=board, rows=dict(sorted(rows.items())), short=dict(sorted(short.items())), missing=missing, apart=apart, cfg=cfg,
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
    if m.apart:
        out += ["", f"Pair tracks that do not run side by side (escapes, length tuning): {m.apart:.1f} mm over both tracks. Keep as drawn."]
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
            + (", OUTSIDE the tolerance" if key in far else "") for i, (key, r) in enumerate(m.rows.items(), 1)]


def refusal(m):
    far = outside(m)
    return far and (f"{len(far)} row{'s' * (len(far) > 1)} outside +/-{100 * m.cfg.tolerance:g} %: "
                    + "; ".join(f"{r['layer']} {key[0]} {key[3]:.4f} / {key[4] or '-'}, {r['ohm']:.1f} for {key[1]:g} ohm" for key, r in far.items()))


def write(pcb, out, spec, profile, archive=None, draft=False):
    m = measure(pcb, spec, profile)
    if m.missing and not draft:
        raise ValueError(f"{len(m.missing)} nets have no measured section, first: {m.missing[0]}")
    if m.open and not draft:
        raise ValueError(f"{len(m.open)} controlled nets with an open connection: {'; '.join(m.open)}")
    if outside(m) and not draft:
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
