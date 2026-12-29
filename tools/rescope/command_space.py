"""Space between the DDR command lines and their neighbours: 2 track widths, the screen that the pipeline makes for the data lines.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/command_space.py [board.kicad_pcb]

Allwinner H616 Hardware Design Guide V1.0, section 2.4, page 16 of the PDF (printed 15): "单端线控制阻抗 50ohm，间距 2W。W 为线宽", single-ended lines
50 ohm, spacing 2W, W is the trace width. It means every single-ended line of the DRAM.
COMMANDS names our command lines. Each DDR_ net must be one of them, a data line, a clock or strobe pair, reset, or in NOT_LINES: DDR_VREF (4W,
vref_space.py) and DDR_ZQ (a resistor at the DRAM, no signal line). A DDR_ name that nobody listed is an error, and so is one that the pipeline does
not screen.

board.critical makes this screen itself, since rea-hardware v412 for the names of DDR3 too, so an older pipeline is an error here. It looks at tracks on
the same layer, edge to edge, in widths of the line itself, GND exempt. flagged() adds what it does not say: the gap, the place and the length. Both
must name the same neighbours.
A line is answered by an accepted row h616.command_gap_widths in docs/WAIVERS.md, read in answers.py, but not beside DDR_VREF. The row of the data
lines and reset, h616.single_gap_widths, does not count here. Like the gate, this looks at tracks only, not at vias, pads or pours.
"""
import argparse
from collections import defaultdict
import math
from pathlib import Path
import re

from shapely import LineString, STRtree, unary_union

from rea_hardware import hispeed, routing
from rea_hardware.gates import GateResult, critical

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
COMMANDS = {*(f"DDR_A{i}" for i in range(16)), "DDR_BA0", "DDR_BA1", "DDR_BA2", "DDR_RAS_N", "DDR_CAS_N", "DDR_WE_N", "DDR_CS_N", "DDR_CKE", "DDR_ODT"}
NOT_LINES = {"DDR_VREF", "DDR_ZQ"}


def kind(net):
    """"command", "single" (a data line or reset), "pair" (clock and strobes), or None: no line of the DRAM, or a name that nobody listed."""
    name = hispeed.bare(net or "")
    if name in COMMANDS:
        return "command"
    if re.fullmatch(r"DDR_(DQ\d+|DM\d+|RST_N)", name):
        return "single"
    return "pair" if re.fullmatch(r"DDR_(CK|DQS\d+)_[PN]", name) else None


def command(net):
    return kind(net) == "command"


def required(net, other, width):
    """Edge gap that the guide asks between a track of net and one of another net, from the pipeline. 0 when it asks nothing."""
    name, near = hispeed.bare(net or ""), hispeed.bare(other or "")
    return 0. if name == near else critical.h616_track_gap(name, near, width)


def unknown(board):
    """Problems with the names: DDR_ nets that nobody listed, and lines that the pipeline does not screen."""
    names = {hispeed.bare(x.net or "") for some in (board.tracks, board.vias, board.pads) for x in some}
    names = sorted(n for n in names if n.startswith("DDR_") and n not in NOT_LINES)
    return [f"{n}: no known kind of DDR line, list it in tools/rescope/command_space.py" for n in names if not kind(n)] + [
        f"{n}: the pipeline does not screen it, rea-hardware v412 or newer is needed" for n in names if kind(n) and not required(n, "", 1.)]


def gate(board):
    """{command line: neighbours}, as board.critical finds them."""
    res = GateResult("board.critical", "electrical", "H616 screen of the command lines")
    critical._h616(res, board, {})
    return {hispeed.bare(n): sorted(hispeed.bare(q or "no net") for q in near) for n, near in res.metrics["h616"]["track_neighbors"].items() if command(n)}


def flagged(board, wanted=command, skip=()):
    """{line: its tracks below the limit}: smallest gap, neighbours, and mm of track that is too near. Nets in skip are not there."""
    tracks = [t for t in board.tracks if hispeed.bare(t.net or "") not in skip]
    lines, rows = [LineString((t.a, t.b)) for t in tracks], {}
    tree, half = STRtree(lines), max((t.w for t in tracks), default=0) / 2
    low, whole = defaultdict(list), defaultdict(list)
    for i, t in enumerate(tracks):
        if not wanted(t.net):
            continue
        name, limit = hispeed.bare(t.net), required(t.net, "", t.w)
        row = rows.setdefault(name, dict(widths=None, gap_mm=None, at=None, layer=None, neighbours=set(), mm=0., length=0.))
        whole[name, t.layer].append(lines[i])
        beside = []
        for j in tree.query(lines[i], predicate="dwithin", distance=limit + t.w / 2 + half):
            q = tracks[j]
            if q.layer == t.layer and required(t.net, q.net, t.w):
                gap = lines[i].distance(lines[j]) - (q.w + t.w) / 2
                if gap < limit - 1e-5:              # the pipeline's comparison
                    row["neighbours"].add(hispeed.bare(q.net or "no net"))
                    beside.append(lines[j].buffer(limit + (q.w + t.w) / 2, quad_segs=32))
                    if gap / t.w < (math.inf if row["widths"] is None else row["widths"]):
                        at = lines[i].interpolate(lines[i].project(lines[j].interpolate(.5, normalized=True)))
                        row.update(widths=gap / t.w, gap_mm=gap, at=(round(at.x, 2), round(at.y, 2)), layer=t.layer, nearest=hispeed.bare(q.net or "no net"))
        low[name, t.layer].append(lines[i].intersection(unary_union(beside)))
    for out, parts in (("length", whole), ("mm", low)):
        for (name, _), some in parts.items():       # tracks that lie on each other count once
            rows[name][out] += unary_union(some).length
    for row in rows.values():
        row["neighbours"] = sorted(row["neighbours"])
    return rows


def check(board, waived=None):
    """(rows of flagged(), problems)."""
    if __package__:
        from .answers import Answers
    else:
        from answers import Answers
    rows, names = flagged(board), unknown(board)
    if not rows:
        return rows, [*names, "no DDR command line has a track on this board, nothing to measure"]
    answers, found = Answers(ROOT, waived=waived), gate(board)
    answers.board = board
    bad = names + [f"the gate and the measurement disagree on the neighbours of {n}: {found.get(n)} and {r['neighbours']}"
                   for n, r in rows.items() if found.get(n, []) != r["neighbours"]]
    for net, r in sorted(rows.items(), key=lambda x: x[1]["widths"] or math.inf):
        if r["neighbours"]:
            said = answers.waiver("vendor", net, f"H616 DDR 2W single / 4W pair edge spacing screen flags {len(r['neighbours'])} neighbors")
            if not (said and said[0]):
                bad.append(f"{net}: {r['gap_mm']:.3f} mm = {r['widths']:.3f} widths to {r['nearest']} on {r['layer']} near {r['at']}, the H616 guide asks 2. "
                           f"{r['mm']:.1f} of {r['length']:.1f} mm below that, beside {', '.join(r['neighbours'])}")
    return rows, bad


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    rows, bad = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")))
    print(f"{sum(bool(r['neighbours']) for r in rows.values())} of {len(rows)} command lines under 2 widths, on {sum(r['mm'] for r in rows.values()):.1f} of {sum(r['length'] for r in rows.values()):.1f} mm")
    for text in bad:
        print("ERROR", text)
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
