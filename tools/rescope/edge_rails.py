"""Parts near the board edge: 0.5 mm to a routed edge, and the parts that miss JLCPCB's 2.5 mm.

    PYTHONPATH=<rea-hardware>/src:tools python tools/rescope/edge_rails.py [board.kicad_pcb] [--write]

1. OUR RULE: body and land 0.5 mm from the edge, while the order asks for routed edges, no V-cut and free tabs. JLCPCB, read on 30 Dec 2026,
   https://jlcpcb.com/blog/pcb-panelization: "Maintain minimum clearances of 1.0mm from V-scores and 0.5mm from tab routes", and for
   "all components and copper". Without the order text the pipeline's 1.0 mm stands. ANT1 has no exception. The connectors that stand over the edge do.
2. OPEN: JLCPCB's assembly terms, Notes on DFM no. 3, "The distance between the body of the components and the edge of the board must be equal or
   greater than 2.5mm." https://jlcpcb.com/help/article/terms-and-conditions-of-jlcpcb-assembly-service
   They name no exception. Rails probably answer it ("Edge rails are added to increase the distance between components and the board edge",
   https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order), but that is an inference: JLCPCB has not confirmed it.
   So this stays an error on purpose: accepted by the owner, not proven (1 Jan, point D, Q7), and only if JLCPCB confirms it in writing before the order (R9.01). Point 1 says nothing about it.
3. Tabs, advice and no term of the order: "maintain a 1.5mm keep-out distance between the tab edge and the nearest component or solder pad", https://jlcpcb.com/blog/pcb-mouse-bites

--write puts the parts under 2.5 mm and the places for tabs into docs/fab/edge-rails.md.
"""
import argparse
import hashlib
import json
from pathlib import Path
from typing import NamedTuple

from shapely import LineString, box, unary_union
from shapely.affinity import rotate, translate

from rea_hardware import kicad, routing
import mechanical_check

if __package__:
    from . import assembly
else:
    import assembly

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
PAGE = ROOT / "docs/fab/edge-rails.md"
TERMS, OWN, TAB_CLEAR = 2.5, .5, 1.5
TAB = 3.                    # mm, the narrower of the two tabs in the article on mouse bites
EPS = 1e-6
REMARK = ("Route all four board edges", "no V-cut", "slot rails", "Use mouse-bite tabs away from connectors and antenna")
README = ("Confirm Production file: Yes", "a V-cut line on any of the four edges", "a tab at the antenna", "docs/fab/edge-rails.md")
OVERHANG = {ref: "stands over the edge by design" for ref in ("TYPEC1", "TYPEC2", "HDMI1", "J1")}
OVERHANG["TF1"] = "the card goes in over the edge"


class Part(NamedTuple):
    ref: str
    side: str
    body: object
    land: object


def ordered(readme, remark=mechanical_check.ORDER_REMARK):
    """True while the texts of the order ask for everything that this check rests on."""
    return all(words in remark for words in REMARK) and remark in readme and all(words in readme for words in README)


def to_edge(shape, outline):
    """mm to the edge, negative by how far it stands over it."""
    if outline.covers(shape):
        return shape.distance(outline.boundary)
    (a, b, c, d), (x0, y0, x1, y1) = shape.bounds, outline.bounds
    return -max(x0 - a, y0 - b, c - x1, d - y1)


def nearest(shape, outline):
    (a, b, c, d), (x0, y0, x1, y1) = shape.bounds, outline.bounds
    return min(dict(left=a - x0, top=b - y0, right=x1 - c, bottom=y1 - d).items(), key=lambda i: i[1])[0]


def near(outline, parts):
    """The parts that miss JLCPCB's 2.5 mm."""
    return sorted((p for p in parts if to_edge(p.body, outline) < TERMS - EPS), key=lambda p: (p.side, nearest(p.body, outline), to_edge(p.body, outline)))


def problems(outline, parts, readme, remark=mechanical_check.ORDER_REMARK):
    bad = [] if ordered(readme, remark) else ["The order text no longer asks for routed edges, no V-cut, slots in the rails and free tabs: 0.5 mm to the edge does not hold"]
    for p in parts:
        for what, shape in (("body", p.body), ("land", p.land)):
            if p.ref not in OVERHANG and (mm := to_edge(shape, outline)) < OWN - EPS:
                bad.append(f"{p.ref}: {what} {mm:.3f} mm from the board edge, {OWN:g} wanted at a routed edge")
    if refs := [p.ref for p in near(outline, parts)]:
        bad.append(f"OPEN, {TERMS} mm, JLCPCB's assembly terms, Notes on DFM no. 3: not met by {len(refs)} parts ({', '.join(refs)}). "
                   "Rails probably answer it; JLCPCB has not confirmed it in writing, which the owner asks for before the order (1 Jan, point D, R9.01)")
    return bad


def antenna_area(x, y, rot):
    """The clear area of ANT1, which stands at (x, y), from rea/antenna-6l.json."""
    window = json.loads((ROOT / "rea/antenna-6l.json").read_text())["window_mm"]
    return translate(rotate(box(*window), -rot, origin=(0, 0)), x, y)


def unknown(without):
    return [f"{ref} has no body on record: the places for tabs beside it are not known" for ref in without if ref in OVERHANG or ref in ("ANT1", "DP40")]


def tabs(outline, parts, antenna=None, step=.1):
    """{edge: [(from, to)]} in mm from the top left corner, where a tab of 3 mm lies on a straight piece of the edge and keeps 1.5 mm to every body
    and land and to the clear area of the antenna."""
    x0, y0, x1, y1 = outline.bounds
    copper = unary_union([g for p in parts for g in (p.body, p.land)] + [antenna] * bool(antenna))
    straight = outline.boundary.buffer(1e-3)
    edges = dict(top=(x1 - x0, lambda a, b: ((x0 + a, y0), (x0 + b, y0))), bottom=(x1 - x0, lambda a, b: ((x0 + a, y1), (x0 + b, y1))),
                 left=(y1 - y0, lambda a, b: ((x0, y0 + a), (x0, y0 + b))), right=(y1 - y0, lambda a, b: ((x1, y0 + a), (x1, y0 + b))))
    found = {}
    for name, (length, line) in edges.items():
        runs = []
        for i in range(round((length - TAB) / step) + 1):
            a = i * step
            if not straight.covers(LineString(line(a, a + TAB))) or not copper.is_empty and LineString(line(a, a + TAB)).distance(copper) < TAB_CLEAR:
                continue
            if runs and a - runs[-1][1] < 1.5 * step:
                runs[-1][1] = a
            else:
                runs.append([a, a])
        found[name] = [(round(a, 1), round(b + TAB, 1)) for a, b in runs]
    return found


def parts(pcb):
    """(outline, every fitted part with the largest body that is on record, fitted parts without a body, clear area of the antenna). Without a body the land stands for it."""
    board, profile = routing.load(pcb), json.loads((ROOT / "rea/critical.json").read_text())["bodies"]
    extra, code, lands, found, without, antenna = assembly.bodies(), assembly.codes(pcb), {}, [], [], None
    for p in board.pads:
        lands.setdefault(p.ref, []).append(p.geom())
    for f in kicad.load_board(pcb).footprints:
        if not code.get(f.ref) or f.ref not in lands:
            continue
        if f.ref == "ANT1":
            antenna = antenna_area(f.x, f.y, f.rot)
        land, row = unary_union(lands[f.ref]), extra.get(code[f.ref], {})
        if "body_mm" in row:
            x0, y0, x1, y1 = row["body_mm"]
            body = box(x0, y0, x1, y1) if f.side == "top" else box(x0, -y1, x1, -y0)      # KiCad mirrors a footprint on the back in y
        elif f.ref in profile:
            w, h = profile[f.ref].get("max_size_mm") or profile[f.ref]["size_mm"]
            body = box(-w / 2, -h / 2, w / 2, h / 2)
        else:
            without.append(f.ref)
            found.append(Part(f.ref, f.side, land, land))
            continue
        found.append(Part(f.ref, f.side, translate(rotate(body, -f.rot, origin=(0, 0)), f.x, f.y), land))
    return board.outline, found, without, antenna


def page(outline, found, without, md5, antenna=None):
    rows = near(outline, found)
    lines = ["# Board edge and tabs", "", f"Written by `tools/rescope/edge_rails.py --write`, do not edit. Board md5 {md5}.", "",
             f"**Open: {TERMS} mm, JLCPCB's assembly terms, Notes on DFM no. 3: not met by {len(rows)} parts. Rails probably answer it; JLCPCB has not confirmed it in writing, which the owner asks for before the order (1 Jan, point D, R9.01).** "
             "Its words and addresses are in the head of the script.", "",
             "## Places for the tabs", "",
             "**For whoever checks the production file.** JLCPCB chooses where the tabs go. A tab of 3 mm in these places keeps 1.5 mm to every body and land, as its article on mouse bites advises, and to the clear area of the antenna, which is our choice. "
             "In mm, seen from the front with the USB and HDMI edge at the top: along the top and the bottom from the left corner, along the sides from the top corner. "
             "The rounded corners are left out. **The 1.5 mm are advice, no term of the order, and with so few places JLCPCB may not manage it. A tab elsewhere is a point to ask about. "
             "Refuse it only at the antenna, at a connector or on a part or land (README, order list).**", "", "| Edge | Free from - to |", "|---|---|"]
    lines += [f"| {name} | {', '.join(f'{a:g} - {b:g}' for a, b in runs) or 'none'} |" for name, runs in tabs(outline, found, antenna).items()]
    lines += [f"\n**Do not use this table yet: {line}.**" for line in unknown(without)]
    lines += ["", f"## Parts with the body nearer than {TERMS} mm to the edge: {len(rows)}", "",
              f"Body at the maker's largest size where it is on record. Minus: it stands over the edge. Our own rule at a routed edge is {OWN} mm for body and land.", "",
              "| Part | Side | Edge | Body to edge, mm | Land to edge, mm | |", "|---|---|---|---|---|---|"]
    for p in rows:
        body, land = to_edge(p.body, outline), to_edge(p.land, outline)
        why = [OVERHANG[p.ref]] if p.ref in OVERHANG else [f"**under our {OWN} mm**"] if min(body, land) < OWN - EPS else []
        why += ["no body on record, its lands count"] if p.ref in without else []
        lines.append(f"| {p.ref} | {'front' if p.side == 'top' else 'back'} | {nearest(p.body, outline)} | {body:.2f} | {land:.2f} | {'; '.join(why)} |")
    return "\n".join(lines) + "\n"


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    outline, found, without, antenna = parts(args.pcb)
    bad = problems(outline, found, (ROOT / "README.md").read_text()) + unknown(without)
    text = page(outline, found, without, hashlib.md5(args.pcb.read_bytes()).hexdigest(), antenna)
    if args.write:
        PAGE.write_text(text)
    elif not PAGE.is_file() or PAGE.read_text() != text:
        bad.append(f"{PAGE.relative_to(ROOT)} is not that of this board: run with --write")
    print(f"{len(found)} parts, body under 2.5 mm from the edge: {len(near(outline, found))}")
    for line in bad:
        print("ERROR", line)
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
