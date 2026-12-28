"""Space between the DDR command lines and their neighbours: 2 track widths, the screen that the pipeline makes for the data lines.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/command_space.py [board.kicad_pcb]

Allwinner H616 Hardware Design Guide V1.0, section 2.4, page 16 of the PDF (printed 15): "单端线控制阻抗 50ohm，间距 2W。W 为线宽", single-ended lines
50 ohm, spacing 2W, W is the trace width. It means every single-ended line of the DRAM. board.critical knows LPDDR4 names (DDR_CA0, DDR_CS0), so
it leaves out our DDR_A0 to A15, BA0 to BA2, RAS_N, CAS_N, WE_N, CS_N, CKE and ODT. This tool takes every DDR_ line that the pipeline leaves out,
except DDR_VREF (4W, vref_space.py) and DDR_ZQ (a resistor at the DRAM, no signal line). DDR_RST_N and the data lines are with the pipeline.

The rule is the pipeline's own function: tracks on the same layer, edge to edge, in widths of the line itself, GND exempt.
A line is answered by an accepted row h616.single_gap_widths in docs/WAIVERS.md, as in answers.py, but not beside DDR_VREF.
"""
import argparse
from collections import defaultdict
import math
from pathlib import Path

from shapely import LineString, STRtree, unary_union

from rea_hardware import hispeed, routing
from rea_hardware.gates import critical

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
SINGLE = "DDR_CA0"          # a name for which the pipeline has the rule of a single line
NOT_LINES = {"DDR_VREF", "DDR_ZQ"}


def command(net):
    name = hispeed.bare(net or "")
    return name.startswith("DDR_") and name not in NOT_LINES and not critical.h616_track_gap(name, "", 1.)


def required(net, other, width):
    """Edge gap that the guide asks between a track of net and one of another net. 0 when it asks nothing."""
    name, near = hispeed.bare(net or ""), hispeed.bare(other or "")
    return 0. if name == near else critical.h616_track_gap(SINGLE if command(name) else name, near, width)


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
    rows = flagged(board)
    if not rows:
        return rows, ["no DDR command line has a track on this board, nothing to measure"]
    answers, bad = Answers(ROOT, waived=waived), []
    answers.board = board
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
