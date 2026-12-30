"""Where the test pads are: a table and a picture of each face, made from the board. The names TP1 to TP16 are not printed on it (checklist R5.06).

    PYTHONPATH=<rea-hardware>/src python tools/rescope/test_pads.py [BOARD] [--write DIR]

Without --write it compares docs/fab/test-pads.md, its two pictures and firmware/BRINGUP.md with the board, exit 1 when they differ.
Positions are from the corner beside TYPEC1 and J1: along the USB edge, then away from it. The same two numbers hold on both faces.
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path
from xml.sax.saxutils import escape

if __package__:
    import hard_constraints as hc
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import hard_constraints as hc
from rea_hardware import sexpr as sx

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / hc.PCB
PAGE = "test-pads.md"
FACES = {"B.Cu": ("back", "test-pads-back.svg"), "F.Cu": ("front", "test-pads-front.svg")}
START, START_GND, START_NET = "TP13", "TP10", "PWRON"       # the two pads that are touched when the board does not start
WANTED = [f"TP{n}" for n in range(1, 17)]
CALLED = {"TP1": "FEL", "TP14": "UART0 TX", "TP15": "UART0 RX"}     # nets whose name says little
SCALE = 16                                                  # picture units per mm


def edge(a, b):
    return a["shape"].distance(b["shape"])


def pads(pcb):
    """(seen, {TP: its pad}, every pad)"""
    seen = hc.Seen(pcb)
    every = [dict(ref=p.ref, pin=f"{p.ref}.{p.num}" if p.num else p.ref, net=p.net or "no net", x=p.x - seen.x0, y=p.y - seen.y0, kx=p.x, ky=p.y,
                  faces=[f for f in FACES if p.on(f)], shape=p.geom()) for p in seen.board.pads]
    test = {}
    for p in every:
        if re.fullmatch(r"TP\d+", p["ref"]):
            if p["ref"] in test or len(p["faces"]) != 1:
                raise ValueError(f"{p['ref']} has more than one pad, or is not on one face")
            test[p["ref"]] = p
    if sorted(test) != sorted(WANTED):
        raise ValueError(f"test pads on the board: {', '.join(sorted(test)) or 'none'}, wanted TP1 to TP16")
    if test[START]["net"] != START_NET or test[START_GND]["net"] != "GND" or test[START]["faces"] != test[START_GND]["faces"]:
        raise ValueError(f"{START} is not {START_NET}, or {START_GND} is not GND on the same face")
    return seen, test, every


def rows(test, every):
    """One dict per test pad, TP1 first."""
    for name in WANTED:
        p = test[name]
        grounds = sorted((((p["x"] - q["x"]) ** 2 + (p["y"] - q["y"]) ** 2) ** .5, n) for n, q in test.items()
                         if n != name and q["net"] == "GND" and q["faces"] == p["faces"])
        others = sorted((edge(p, q), q["pin"], q["net"]) for q in every if q["faces"] and p["faces"][0] in q["faces"] and q["net"] != p["net"])
        yield dict(name=name, net=p["net"], face=FACES[p["faces"][0]][0], x=p["x"], y=p["y"], kx=p["kx"], ky=p["ky"],
                   ground=grounds[0] if grounds else None, other=others[0] if others else None)


def touch(test):
    """The words for the step in BRINGUP.md: which two pads, and where."""
    a, b = test[START], test[START_GND]
    far = ((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2) ** .5
    return (f"**{START}** ({FACES[a['faces'][0]][0]}, KiCad {a['kx']:.2f}, {a['ky']:.2f}) to the GND pad **{START_GND}** "
            f"({FACES[b['faces'][0]][0]}, KiCad {b['kx']:.2f}, {b['ky']:.2f}, {far:.1f} mm away)")


def page(pcb, test, every):
    lines = ["# Test pads", "", "Written by `tools/rescope/test_pads.py --write docs/fab`, do not edit. Checklist item R5.06.", "",
             f"Board md5 `{hashlib.md5(Path(pcb).read_bytes()).hexdigest()[:8]}`.", "",
             "**The names TP1 to TP16 are not printed on the board.** Find a pad by the pictures and its position, and check it with a meter before you touch it with a wire.",
             "A wrong pad on GND can damage the board.", "",
             "Along and away are mm from the corner between TYPEC1 and J1: along the USB edge, then away from it. They hold for both faces. KiCad is the position in the board file.", "",
             f"**If the board does not start:** with a wire, touch {touch(test)} for about 1 s, then let go. Never for 6 s or more. They are red and black in the picture of the back.", "",
             "![Back of the board](test-pads-back.svg)", "", "![Front of the board](test-pads-front.svg)", "",
             "| Pad | Net | Face | Along | Away | KiCad x, y | Nearest GND test pad on that face | Nearest pad of another net, gap |", "|---|---|---|---|---|---|---|---|"]
    for r in rows(test, every):
        ground = f"{r['ground'][1]}, {r['ground'][0]:.1f} mm" if r["ground"] else "none"
        other = f"{r['other'][1]} ({r['other'][2]}), {r['other'][0]:.2f} mm" if r["other"] else "none"
        bold = "**" if r["name"] in (START, START_GND) else ""
        lines.append(f"| {bold}{r['name']}{bold} | {r['net']}{', ' + CALLED[r['name']] if r['name'] in CALLED else ''} | {r['face']} | {r['x']:.1f} | {r['y']:.1f} | {r['kx']:.2f}, {r['ky']:.2f} | {ground} | {other} |")
    return "\n".join(lines) + "\n"


def printed(seen, face):
    """(words, x, y) of the board's own texts on this face, to turn the picture by."""
    layer = face[0] + ".SilkS"
    for o in sx.children(seen.root, "gr_text"):
        if sx.value(sx.child(o, "layer")) == layer:
            at = sx.child(o, "at")
            yield str(sx.value(o, 1, "")), sx.num(at, 1) - seen.x0, sx.num(at, 2) - seen.y0


def picture(seen, test, every, face):
    """The face as one sees it, USB edge at the top: the back is mirrored from left to right."""
    wide, high = seen.x1 - seen.x0, seen.y1 - seen.y0
    back = face == "B.Cu"
    left, top = 5 * SCALE, 6 * SCALE

    def at(x, y):
        return left + (wide - x if back else x) * SCALE, top + y * SCALE

    def path(shape):
        parts = [shape] if shape.geom_type == "Polygon" else list(shape.geoms)
        out = []
        for part in parts:
            for ring in (part.exterior, *part.interiors):
                out.append("M" + "L".join("{:.1f},{:.1f}".format(*at(x - seen.x0, y - seen.y0)) for x, y in ring.coords) + "Z")
        return "".join(out)

    full = left * 2 + wide * SCALE, top * 2 + high * SCALE
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {full[0]:.0f} {full[1]:.0f}" font-family="sans-serif">',
           f'<rect width="{full[0]:.0f}" height="{full[1]:.0f}" fill="#fff"/>',
           f'<path d="{path(seen.board.outline)}" fill="#eef4ee" stroke="#333" stroke-width="2" fill-rule="evenodd"/>']
    lands = [p for p in every if face in p["faces"] and p["ref"] not in test]
    out.append(f'<path d="{"".join(path(p["shape"]) for p in lands)}" fill="#c9ccc4"/>')
    boxes = []

    def text(x, y, words, size, color="#333", anchor="middle", weight="normal", halo=False, turn=0):
        edge_ = ' stroke="#fff" stroke-width="5" paint-order="stroke"' if halo else ""
        spin = f' transform="rotate({turn} {x:.1f} {y:.1f})"' if turn else ""
        out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}"{edge_}{spin}>{escape(words)}</text>')

    mid = full[0] / 2
    text(mid, 26, f"{'BACK' if back else 'FRONT'}, seen from the {FACES[face][0]}", 24, weight="bold")
    text(mid, top - 12, "USB and HDMI edge", 18)
    text(mid, full[1] - 60, "edge with the 40-pin header", 18)
    sides = ("J1 (ribbon) side", "microSD side")
    text(left - 30, full[1] / 2, sides[1] if back else sides[0], 18, turn=-90)
    text(full[0] - left + 40, full[1] / 2, sides[0] if back else sides[1], 18, turn=-90)
    corner = at(0, 0)
    out.append(f'<circle cx="{corner[0]:.1f}" cy="{corner[1]:.1f}" r="7" fill="#0b57d0"/>')
    text(corner[0] + (-4 if back else 4), corner[1] - 14, "0, 0", 18, "#0b57d0", "end" if back else "start", "bold")
    for ref in ("TYPEC1", "TYPEC2", "HDMI1", "J1", "TF1"):
        mine = [p for p in every if p["ref"] == ref]
        if mine:
            x, y = at(sum(p["x"] for p in mine) / len(mine), sum(p["y"] for p in mine) / len(mine))
            if face in {f for p in mine for f in p["faces"]}:
                text(x, y, ref, 15, "#666")
    order = sorted((n for n, p in test.items() if face in p["faces"]), key=lambda n: (n != START, n != START_GND, n))
    dots = {n: at(test[n]["x"], test[n]["y"]) for n in order}
    for x, y in dots.values():
        boxes.append((x - 12, y - 12, x + 12, y + 12))
    for n in order:
        color = {START: "#c5221f", START_GND: "#000"}.get(n, "#0b57d0")
        x, y = dots[n]
        words = f"{n} {CALLED.get(n, test[n]['net'])}"
        long = len(words) * 11.5
        spots = [(x + dx + (0 if s > 0 else -long), y + dy) for d in (18, 34, 54, 78) for s in (1, -1) for dx, dy in
                 ((s * d, 6), (s * 14, -d), (s * 14, d + 14))]
        for bx, by in spots:
            box = (bx, by - 17, bx + long, by + 5)
            if box[0] > left + 4 and box[2] < full[0] - left - 4 and not any(box[0] < q[2] and q[0] < box[2] and box[1] < q[3] and q[1] < box[3] for q in boxes):
                break
        else:
            raise ValueError(f"no free place for the name of {n} in the picture")
        boxes.append(box)
        near = min(max(x, bx), bx + long), min(max(y, by - 15), by + 3)
        out.append(f'<path d="M{x:.1f},{y:.1f}L{near[0]:.1f},{near[1]:.1f}" stroke="{color}" stroke-width="2"/>')
        big = n in (START, START_GND)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{12 if big else 9}" fill="{color}" stroke="#fff" stroke-width="2"/>')
        text(bx, by, words, 18, color, "start", "bold", halo=True)
    for words, x, y in printed(seen, face):
        (x, y), half = at(x, y), len(words) * 4 + 30
        x = min(max(x, left + half + 4), full[0] - left - half - 4)
        box = (x - half, y - 10, x + half, y + 3)
        if not any(box[0] < q[2] and q[0] < box[2] and box[1] < q[3] and q[1] < box[3] for q in boxes):
            text(x, y, f'printed: "{words}"', 12, "#666")
    if face in test[START]["faces"]:
        text(mid, full[1] - 24, f"Board does not start: wire from {START} (red) to {START_GND} (black) for about 1 s, never 6 s or more", 20, "#c5221f", weight="bold")
    return "\n".join([*out, "</svg>"]) + "\n"


def files(pcb):
    seen, test, every = pads(pcb)
    return {PAGE: page(pcb, test, every), **{name: picture(seen, test, every, face) for face, (_, name) in FACES.items()}}


def differences(pcb, root=ROOT):
    """What docs and guide say otherwise than the board."""
    for name, text in files(pcb).items():
        path = root / "docs/fab" / name
        if not path.is_file():
            yield f"docs/fab/{name} is missing"
        elif path.read_text() != text:
            yield f"docs/fab/{name} is not that of this board"
    _, test, _ = pads(pcb)
    guide = (root / "firmware/BRINGUP.md").read_text()
    if guide.count(touch(test)) != 2:
        yield f"firmware/BRINGUP.md does not say in both places (section 1 and 11.18): {touch(test)}"
    said = {name: net for name, net in re.findall(r"\| (TP\d+)[^|]*\| ([^|]+) (?=\|)", guide.split("## 0.")[0])}
    for name in WANTED:
        if name in ("TP11", "TP12"):        # in one cell with TP10
            continue
        wants = {"TP1": "Net-(U1C-FEL)", "TP14": "DP40-Pin_8", "TP15": "DP40-Pin_10"}.get(name, said.get(name))
        if name not in said or wants not in (test[name]["net"], f"Net-({test[name]['net']})") and not test[name]["net"].endswith(f"{wants})"):
            yield f"firmware/BRINGUP.md: {name} is {said.get(name)}, on the board {test[name]['net']}"
    for name in ("TP11", "TP12"):
        if name not in guide.split("## 0.")[0] or test[name]["net"] != "GND":
            yield f"{name} is {test[name]['net']}, firmware/BRINGUP.md says GND"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("board", nargs="?", type=Path, default=BOARD)
    parser.add_argument("--write", type=Path, metavar="DIR")
    args = parser.parse_args()
    if args.write:
        for name, text in files(args.board).items():
            (args.write / name).write_text(text)
        print(f"BRINGUP.md: touch {touch(pads(args.board)[1])}")
        return 0
    said = list(differences(args.board))
    print("\n".join(said) or "PASS: 16 test pads, table, pictures and guide are those of this board")
    return bool(said)


if __name__ == "__main__":
    sys.exit(main())
