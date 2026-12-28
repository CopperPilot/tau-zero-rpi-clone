"""The same board turned over, for the tests: every check must see the same faults whichever face the SoC is on.

Turned about a line x = const, like the board in the hand: F and B change places, In1 with In4, In2 with In3, and x runs the other way. The
stackup is symmetric and stays. This is a copy to test the checks with, never a layout.
"""
import json
import re

from rea_hardware import sexpr as sx

INNER = {"In1.Cu": "In4.Cu", "In2.Cu": "In3.Cu", "In3.Cu": "In2.Cu", "In4.Cu": "In1.Cu"}
POINTS = {"at", "start", "end", "mid", "center", "xy", "offset"}


def other(name):
    """The layer on the other side of the middle of the board."""
    return INNER.get(name) or {"F.": "B.", "B.": "F."}.get(name[:2], name[:2]) + name[2:]


def number(value):
    return sx.Sym(f"{value + 0:.6f}".rstrip("0").rstrip("."))


def turn(node, axis, local=False, part=False):
    """One item in place. local: coordinates of a footprint, where y changes its sign and the footprint turns by 180 degrees less."""
    head = sx.head(node)
    if head == "model":
        return
    if head in ("layer", "layers"):
        node[1:] = [other(v) if isinstance(v, str) else v for v in node[1:]]
    elif head in POINTS and len(node) > 2 and not isinstance(node[1], list):
        if local:
            node[2] = number(-float(node[2]))
        else:
            node[1] = number(axis - float(node[1]))
        if head == "at" and (local or part or len(node) > 3):  # KiCad leaves an angle of 0 out
            node[3:] = [number((180 - float(node[3] if len(node) > 3 else 0)) % 360)]
    for item in node[1:]:
        if isinstance(item, list):
            # A footprint's own place and its zones are in board coordinates
            here = head == "footprint" and sx.head(item) == "at"
            turn(item, axis, (local or head == "footprint" and not here) and sx.head(item) != "zone", here)


def text(node):
    if isinstance(node, list):
        return "(" + " ".join(map(text, node)) + ")"
    return node if isinstance(node, sx.Sym) else json.dumps(node, ensure_ascii=False)


def write(pcb, out):
    """Write PCB turned over to OUT, with its design rules. Zones keep their fills."""
    root = sx.load(pcb)
    edge = [float(p[1]) for item in root[1:] if isinstance(item, list) and sx.value(sx.child(item, "layer")) == "Edge.Cuts"
            for p in item[1:] if sx.head(p) in ("start", "end")]
    axis = min(edge) + max(edge)
    kinds = {row[1]: row[2] for row in sx.child(root, "layers")[1:]}
    for row in sx.child(root, "layers")[1:]:
        if row[1] in INNER:
            row[2] = kinds[INNER[row[1]]]
    for item in root[1:]:
        if sx.head(item) not in ("layers", "setup", "general", "paper", "title_block"):
            turn(item, axis)
        if sx.head(item) == "via":  # KiCad names the front end first
            sx.child(item, "layers")[1:] = sx.child(item, "layers")[:0:-1]
    out.write_text(text(root) + "\n")
    for suffix in (".kicad_pro", ".kicad_dru"):
        rules = pcb.with_suffix(suffix)
        if rules.exists():
            out.with_suffix(suffix).write_text(re.sub(r'"((?:[FB]|In[1-4])\.\w+)"', lambda m: f'"{other(m[1])}"', rules.read_text())
                                               if suffix == ".kicad_dru" else rules.read_text())
    return out


def spec(text):
    """rea/spec.yaml for the turned board: the planes that hold the DDR reference change places."""
    head, rest = text.split("  ddr_fill:\n    planes:\n", 1)
    rows, n = re.subn(r"(?m)^      (In[1-4]\.Cu):", lambda m: f"      {INNER[m[1]]}:", rest.split("    max_gap_mm", 1)[0])
    if n != 3:
        raise ValueError(f"{n} DDR planes in the spec, wanted 3")
    return head + "  ddr_fill:\n    planes:\n" + rows + "    max_gap_mm" + rest.split("    max_gap_mm", 1)[1]
