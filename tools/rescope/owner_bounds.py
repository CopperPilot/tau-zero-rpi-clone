"""Is the board worse than the figures that the owner accepted on 1 Jan 2027? docs/BRIEF.md, "Owner decisions, 1 Jan", A and B: questions 2, 4 and 5, and point F.

    PYTHONPATH=<rea-hardware>/src python3 tools/rescope/owner_bounds.py BOARD.kicad_pcb DDR_DIR SERIAL_DIR

"The final board may not be worse." The bounds are the figures of docs/fab/OWNER-LETTER-3.md, compared at the rounding of the letter. They are no limits of the
design and turn no check green: the gates and sd_plane.py stay red. This check is red by itself when one figure is worse, missing or of another board. A worse figure
is a question to the owner, never a new bound here. The figures in the two texts for JLCPCB (question 7) are compared too: another figure has to be told to him.
Point F is a condition before the order, not a figure of the letter: USB0 and USB1 as pair_link.py calculates them on this board, here in this run.
DDR_DIR is the directory of ddr_gate.sh, SERIAL_DIR that of serial_timing/run.sh, both of this board.
"""
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from shapely import box
from shapely.affinity import rotate, translate

from rea_hardware import kicad, routing, sexpr

if __package__:
    from . import channel, ddr_margins, edge_rails, lands, pair_link, sd_plane
else:
    import channel
    import ddr_margins
    import edge_rails
    import lands
    import pair_link
    import sd_plane

SOC_PF = 10.                                              # point F: assumed in the SoC. 0.5 pF at an open contact and three pulse shapes are in pair_link.py
FAR = .635                                                 # mm from a memory via to a GND via: our limit
# {figure: (question, bound, decimals in the letter, +1: more is worse, -1: less is worse)}
BOUNDS = {
    "signal vias of the memory without a GND via within 0.635 mm": ("Q2", 50, 0, 1),
    "farthest of them, mm": ("Q2", 2.27, 2, 1),
    "time left, write, ps": ("Q2", 133, 0, -1),
    "time left, read, ps": ("Q2", 92, 0, -1),
    "time left, commands, ps": ("Q2", 603, 0, -1),
    **{f"{line}, {what}": ("Q4", most, n, 1) for line, total in (("SD D0", 4.94), ("SD D1", 5.17)) for what, most, n in (
        ("slots apart from its own vias", 10, 0), ("longest gap, mm", .43, 2), ("all gaps, mm", total, 2), ("slots without GND on the other layer, mm", 0, 2))},
    "SD card, set-up, ns": ("Q4", 6.25, 2, -1),
    "SDIO D2, longest gap, mm": ("Q5", 1.87, 2, 1),
    "SDIO D2, all gaps, mm": ("Q5", 6.37, 2, 1),
    "radio, set-up, ns": ("Q5", 6., 2, -1),          # the letter gives no figure, it says "inside the limit": CYW43438 p82
    "radio, peak at 35 ohm, V": ("Q5", .30, 2, 1),
    "radio, peak at 25 ohm, V": ("Q5", .61, 2, 1),
    # BRIEF.md: "at most 800 ps", "signal margin positive". The margin is that of the sending eye over template 1, the worst of all driver cases
    **{f"{port}, {what}": ("F", bound, n, sign) for port in ("USB0", "USB1") for what, bound, n, sign in (
        ("longest time outside 70 to 110 ohm, ps", 800, 1, 1), ("sending eye over template 1, mV", .1, 1, -1))},
}
# The figures in the two texts that go to JLCPCB (question 7). Another figure on the final board, better or worse, has to be told to the owner before the texts stand
TEXTS = {"board, long side, mm": ("text A", 65, 0), "board, short side, mm": ("text A", 30, 0), "parts under 2.5 mm from the edge": ("text A", 26, 0),
         "chip antenna ANT1, body to edge, mm": ("text A", .30, 2), "0201 inductor CW29, body to edge, mm": ("text A", .73, 2), "header DP40 to module UW1, drawn bodies, mm": ("text B", .14, 2)}
WORST = re.compile(r"^WORST .*?: set-up (-?[\d.]+) .*far end 35 ohm \S+ .*? / (-?[\d.]+) .*?, 25 ohm \S+ .*? / (-?[\d.]+) ", re.M)


def vias(board):
    ground = [(v.x, v.y) for v in board.vias if v.net == "GND"]
    far = [min((math.dist((v.x, v.y), g) for g in ground), default=math.inf) for v in board.vias if v.net.split("/")[-1].startswith("DDR_") and "VREF" not in v.net]
    first, second = list(BOUNDS)[:2]
    return {first: sum(mm > FAR + 1e-6 for mm in far), second: max(far)} if far else {}


def texts(pcb):
    outline, found, *_ = edge_rails.parts(pcb)
    x0, y0, x1, y1 = outline.bounds
    edge = {p.ref: edge_rails.to_edge(p.body, outline) for p in found}
    size = {ref: b["size_mm"] for ref, b in json.loads((edge_rails.ROOT / "rea/critical.json").read_text())["bodies"].items() if ref in ("DP40", "UW1")}
    drawn = [translate(rotate(box(-size[f.ref][0] / 2, -size[f.ref][1] / 2, size[f.ref][0] / 2, size[f.ref][1] / 2), -f.rot, origin=(0, 0)), f.x, f.y)
             for f in kicad.load_board(pcb).footprints if f.ref in size]
    values = (max(x1 - x0, y1 - y0), min(x1 - x0, y1 - y0), len(edge_rails.near(outline, found)), edge.get("ANT1"), edge.get("CW29"), drawn[0].distance(drawn[1]) if len(drawn) == 2 else None)
    return dict(zip(TEXTS, values))


def changed(found):
    """[(figure, text, measured or None, figure in the text, decimals, differs)]"""
    return [(name, text, found.get(name), said, digits, found.get(name) is None or abs(round(found[name], digits) - said) > 10. ** -(digits + 3)) for name, (text, said, digits) in TEXTS.items()]


def planes(found):
    """found: what sd_plane.measure() gives"""
    out = {}
    for line in ("SD D0", "SD D1", "SDIO D2"):
        total, gaps = found.get(line, (0, []))
        if not total:
            continue
        out |= {f"{line}, longest gap, mm": max((g.mm for g in gaps), default=0.), f"{line}, all gaps, mm": sum(g.mm for g in gaps)}
        if line != "SDIO D2":
            slots = [g for g in gaps if not g.own_via and g.mm > sd_plane.READ]
            out |= {f"{line}, slots apart from its own vias": len(slots), f"{line}, slots without GND on the other layer, mm": sum(g.both for g in slots)}
    return out


def memory(folder, md5):
    """Least time left of write, read and commands, both bounds of the return current. Nothing if a case is missing or the files are of another board."""
    mark = folder / "board.md5"
    if not mark.is_file() or mark.read_text().strip() != md5:
        return {}
    least = {}
    for ret in ddr_margins.RETURNS:
        for group, kind in ddr_margins.WANTED:
            name, ours, need = ddr_margins.JUDGED[kind]
            try:
                cases = [r for r in json.loads((folder / f"ddr-{ret}-{name}.json").read_text()) if (r["group"], r["kind"]) == (group, kind) and ours(r["c"])]
            except (OSError, ValueError):
                cases = []
            whole = not need - {ddr_margins.corner(r) for r in cases} and all(n in r["rows"] for r in cases for n in ddr_margins.NETS[group, kind])
            ps = ddr_margins.worst(cases)[0] if whole else None
            least.setdefault(kind, []).append(-math.inf if ps is None else ps)
    return {f"time left, {name}, ps": min(least[kind]) for name, kind in (("write", "write"), ("read", "read"), ("commands", "command")) if math.isfinite(min(least[kind]))}


def serial(folder, md5):
    """The WORST lines of SD.txt and WL.txt, resistors at 1 and 3 %, crosstalk included"""
    out = {}
    for port, name in (("SD", "SD card"), ("WL", "radio")):
        try:
            text = (folder / f"{port}.txt").read_text()
        except OSError:
            continue
        rows = [tuple(map(float, m.groups())) for m in WORST.finditer(text)]
        if md5 not in text.partition("\n")[0] or len(rows) != 2:
            continue
        out[f"{name}, set-up, ns"] = min(r[0] for r in rows)
        if port == "WL":
            out |= {"radio, peak at 35 ohm, V": max(r[1] for r in rows), "radio, peak at 25 ohm, V": max(r[2] for r in rows)}
    return out


def sockets(rows):
    """Point F from the rows of pair_link.usb(): the worse side of the plug, the worst pulse shape. Nothing for a port with a side or a case missing."""
    out = {}
    for port in ("USB0", "USB1"):
        sides = [rows.get(f"{port} {side}") for side in pair_link.USB_PORTS[port][2]]
        if all(r and r["send"] and r["tdr"].get(SOC_PF) for r in sides):
            out |= {f"{port}, longest time outside 70 to 110 ohm, ps": max(max(r["tdr"][SOC_PF]["by_shape"].values()) for r in sides),
                    f"{port}, sending eye over template 1, mV": min(v[0] for r in sides for v in r["send"].values())}
    return out


def usb(board, pcb):
    root, nets, fields = sexpr.load(pcb), {n for n in board.nets() if n.startswith("USB")}, channel.Fields(board.stack)
    fields.returns, fields.openings = channel.Returns(board, root, nets, False), lands.openings(board, root, nets)
    return sockets(pair_link.usb(board, fields))


def judge(found):
    """[(figure, question, measured or None, bound, decimals, worse)]"""
    out = []
    for name, (question, bound, digits, sign) in BOUNDS.items():
        value = found.get(name)
        bad = value is None or not math.isfinite(value) or sign * (round(value, digits) - bound) > 10. ** -(digits + 3)
        out.append((name, question, value, bound, digits, bad))
    return out


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    pcb, ddr, lines = map(Path, sys.argv[1:])
    md5 = hashlib.md5(pcb.read_bytes()).hexdigest()
    board = routing.load(pcb, pcb.with_suffix(".kicad_pro"))
    rows = judge(vias(board) | planes(sd_plane.measure(board, routing.filled_zones(pcb))) | memory(ddr, md5) | serial(lines, md5) | usb(board, pcb))
    for name, question, value, bound, digits, bad in rows:
        print(f"{'WORSE' if bad else 'ok':6}{question} {name}: {'no figure of this board' if value is None else f'{value:.{digits}f}'}, accepted {bound:.{digits}f}")
    worse = [r[0] for r in rows if r[-1]]
    for name, text, value, said, digits, bad in changed(texts(pcb)):
        print(f"{'OTHER' if bad else 'ok':6}{text} {name}: {'not found' if value is None else f'{value:.{digits}f}'}, in the text {said:.{digits}f}")
        worse += [f"tell the owner, {text}: {name}"] if bad else []
    print("Accepted by the owner, not proven. No figure here is a pass of the point itself.")
    print(f"OWNER BOUNDS {'FAIL: ' + '; '.join(worse) if worse else 'kept'}, board md5 {md5}")
    return bool(worse)


if __name__ == "__main__":
    sys.exit(main())
