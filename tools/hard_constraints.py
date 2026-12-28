"""Hold a board to the hard constraints of docs/BRIEF.md, and list its connectors against a Raspberry Pi Zero.

    PYTHONPATH=<rea-hardware>/src python tools/hard_constraints.py [NAME=]BOARD.kicad_pcb ... [--write TABLE.md]

Pass or fail: outline, copper layers, through vias only and JLCPCB's smallest sizes, header and mounting holes where the Pi Zero has them,
and each other connector at most 3 mm along its edge from where the board of tag fallback-84fc3205 has it. The distance of a connector from
its Pi Zero position is listed for information, the limit does not apply to it. A Pi Zero case need not fit (owner decision of 28 Dec).

Pi Zero numbers: Raspberry Pi's mechanical drawings, SOURCES. Our board has the connector edge at the top and the header at the bottom, so
the drawing is turned by 180 degrees: x = 65 - x of the drawing, y = distance from the connector edge. All coordinates are mm from our top left corner.
"""
import argparse
from dataclasses import dataclass
from hashlib import md5
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from rea_hardware import routing
from rea_hardware import sexpr as sx

ROOT = Path(__file__).resolve().parents[1]
PCB = "hardware/tau-zero-rpi-clone.kicad_pcb"
TAG, TAG_MD5 = "fallback-84fc3205", "84fc3205"
SOURCES = {
    "Z": "Raspberry Pi Zero, drawing RPI-ZERO-V1_2, 23/09/2015, https://datasheets.raspberrypi.com/rpizero/raspberry-pi-zero-mechanical-drawing.pdf",
    "W": "Raspberry Pi Zero W, https://datasheets.raspberrypi.com/rpizero/raspberry-pi-zero-w-mechanical-drawing.pdf",
    "2W": "Raspberry Pi Zero 2 W, https://datasheets.raspberrypi.com/rpizero2/raspberry-pi-zero-2-w-mechanical-drawing.pdf",
}
SIZE, CORNER, LAYERS = (65.0, 30.0), 3.0, ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
TOL = 0.05               # position of what may not move. The header of the project is 0.01 mm off the drawing's 3.5
MOVE_LIMIT = 3.0         # docs/BRIEF.md, "You may do these without asking"
HOLES = [(3.5, 3.5), (61.5, 3.5), (3.5, 26.5), (61.5, 26.5)]
PI_HOLE = 2.75           # "4x M2.5 MOUNTING HOLES DRILLED TO 2.75 +/- 0.05mm"
HEADER = (32.5, 26.5)    # 29 mm between the holes, 3.5 mm from the edge
PITCH = 2.54
# JLCPCB, https://jlcpcb.com/capabilities/pcb-capabilities, multilayer: the 0.15 mm drill and 0.30 mm via option accepted in docs/BRIEF.md.
# The same numbers are in rea/spec.yaml, fab. Ring 0.075 mm is what the two leave.
VIA_DRILL, VIA_SIZE = 0.15, 0.30


@dataclass(frozen=True)
class Port:
    ref: str
    what: str
    axis: str              # the coordinate that runs along the board edge
    pi: float              # Pi Zero position on that axis, already turned
    pi_text: str
    slots: dict            # footprint -> offset of the centre of the opening from the footprint's origin, local x


NO_CASE = "A fit is not required, and mini-HDMI stays where it is (owner decision 2, docs/BRIEF.md, 28 Dec)."
SYMMETRIC = "the lands are symmetric about the opening"
PORTS = [
    Port("HDMI1", "mini-HDMI", "x", 65 - 12.4, "65 - 12.4 [Z]", {"HDMI-SMD_A71-05H4-111N1": 0.0}),
    Port("TYPEC2", "USB (Pi: OTG)", "x", 65 - 41.4, "65 - 41.4 [Z]", {"HRO_TYPE-C-31-M-12": 0.0}),
    Port("TYPEC1", "USB (Pi: power)", "x", 65 - 54, "65 - 54 [Z]", {"HRO_TYPE-C-31-M-12": 0.0}),
    # Hirose DM3 series 2017.1 p3: right side of the shell 7.35 mm from the slot centre. That side is at local x 7.0, rea/assembly-bodies.json
    Port("TF1", "microSD slot", "y", 16.9, "16.9 [Z]", {"SD-SMD_DM3AT-SF-PEJM5": 7.0 - 7.35}),
    Port("J1", "ribbon connector (Pi: camera)", "y", 15.0, "15 [W]", {"FPC-SMD_24P-P0.50_05A20L24P": 0.0}),
]


@dataclass
class Row:
    item: str
    want: str
    have: str
    ok: bool | None        # None: for information


def names(root):
    return {sx.prop(fp, "Reference"): str(sx.value(fp, 1, "")).split(":")[-1] for fp in sx.children(root, "footprint")}


class Seen:
    """A board with positions from its own top left corner."""

    def __init__(self, pcb):
        self.root = sx.load(pcb)
        self.board = routing.load(pcb)
        self.names = names(self.root)
        if not self.board.outline:
            raise ValueError(f"{Path(pcb).name}: no closed outline")
        self.x0, self.y0, self.x1, self.y1 = self.board.outline.bounds

    def port(self, port):
        """(position of the opening along the edge, the other coordinate, angle, face)"""
        if port.ref not in self.board.footprints:
            raise ValueError(f"{port.ref} is not on the board")
        x, y, angle, face = self.board.footprints[port.ref]
        name = self.names[port.ref]
        if name not in port.slots:
            raise ValueError(f"{port.ref}: centre of the opening is not known for footprint {name}, add it to PORTS")
        # KiCad stores a part on the back with its local y mirrored, so local x turns the same way on both faces
        turn = math.radians(angle)
        x += port.slots[name] * math.cos(turn) - self.x0
        y += -port.slots[name] * math.sin(turn) - self.y0
        return (x, y, angle % 360, face) if port.axis == "x" else (y, x, angle % 360, face)


def outline_rows(seen):
    shape = seen.board.outline
    w, h = seen.x1 - seen.x0, seen.y1 - seen.y0
    yield Row("Outline", "65 x 30 mm", f"{w:.3f} x {h:.3f} mm", abs(w - SIZE[0]) < .01 and abs(h - SIZE[1]) < .01)
    want = SIZE[0] * SIZE[1] - (4 - math.pi) * CORNER ** 2
    # An arc read as chords loses a little area. A notch or another radius is far more than 0.5 mm2
    whole = abs(shape.area - want) < .5 and not len(getattr(shape, "interiors", []))
    yield Row("Outline shape", f"corners R 3.0, no cut-out, {want:.1f} mm2", f"{shape.area:.1f} mm2, {len(shape.interiors)} cut-outs", whole)


def via_rows(seen):
    board, root = seen.board, seen.root
    # The layer table is what gets plotted. The stackup is a second list in the file, and routing.load reads only that one
    enabled = [str(row[1]) for row in sx.child(root, "layers")[1:] if str(row[1]).endswith(".Cu")]
    yield Row("Copper layers", "6", f"{len(enabled)} enabled, {len(board.copper)} in the stackup", sorted(enabled) == sorted(board.copper) == sorted(LAYERS))
    kinds = [str(a) for v in sx.children(root, "via") for a in v[1:] if isinstance(a, str) and a in ("blind", "buried", "micro")]
    spans = sum(set(v.layers) != {"F.Cu", "B.Cu"} for v in board.vias)
    yield Row("Through vias only", "0 blind, buried or micro", f"{len(board.vias)} vias, {len(kinds)} blind, buried or micro, {spans} not from F.Cu to B.Cu",
              bool(board.vias) and not kinds and not spans)
    stacks = sum(sx.child(v, "padstack") is not None for v in sx.children(root, "via"))
    yield Row("Vias with one size on all layers", "all", f"{stacks} with their own size per layer", not stacks)
    small = [v for v in board.vias if v.drill < VIA_DRILL - 1e-6 or v.size < VIA_SIZE - 1e-6 or (v.size - v.drill) / 2 < (VIA_SIZE - VIA_DRILL) / 2 - 1e-6]
    least = min(((v.size, v.drill) for v in board.vias), default=(0, 0))
    yield Row("Via size", "at least 0.30 mm, drill 0.15 mm, ring 0.075 mm", f"smallest {least[0]:.2f}/{least[1]:.2f} mm, {len(small)} below",
              bool(board.vias) and not small)
    holes = [p for p in board.pads if p.drill]
    tiny = [f"{p.ref}.{p.num}" for p in holes if p.drill < VIA_DRILL - 1e-6]
    yield Row("Part holes", "drill at least 0.15 mm", f"{len(holes)}, {len(tiny)} below", bool(holes) and not tiny)


def fixed_rows(seen):
    pads = seen.board.pads
    found = {}
    for ref in ("H1", "H2", "H3", "H4"):
        rows = [p for p in pads if p.ref == ref and p.drill]
        if len(rows) == 1:
            found[ref] = rows[0]
    at = {r: (p.x - seen.x0, p.y - seen.y0) for r, p in found.items()}
    off = [min((math.dist(want, have) for have in at.values()), default=math.inf) for want in HOLES]
    yield Row("Mounting hole centres", "3.5 mm from both edges, 58 x 23 mm apart [Z]",
              f"{len(at)} holes, " + (f"largest offset {max(off):.2f} mm" if at else "none found"), len(at) == 4 and max(off) <= TOL)
    size = sorted({p.drill for p in found.values()})
    yield Row("Mounting hole diameter", "2.7 mm, approved by the owner; Pi Zero 2.75 +/-0.05 mm [Z]", (", ".join(f"{d:.2f} mm ({d - PI_HOLE:+.2f} mm)" for d in size)) or "none found",
              bool(size) and all(abs(d - PI_HOLE) <= .05 + 1e-6 for d in size))
    pins = {p.num: (p.x - seen.x0, p.y - seen.y0) for p in pads if p.ref == "DP40"}
    if set(pins) != {str(n) for n in range(1, 41)}:
        yield Row("40-pin header", "40 pins", f"{len(pins)} pins of DP40", False)
        return
    # Pin 1 is in the inner row at the microSD end, square land in the drawing [2W]. That end is on our right
    want = {str(n): (HEADER[0] + 19 * PITCH / 2 - (n - 1) // 2 * PITCH, HEADER[1] + (PITCH / 2 if n % 2 == 0 else -PITCH / 2)) for n in range(1, 41)}
    worst = max(want, key=lambda n: math.dist(want[n], pins[n]))
    x, y = (sum(p[i] for p in pins.values()) / 40 for i in (0, 1))
    yield Row("40-pin header", "centre 32.50, 26.50, pin 1 at 56.63, 25.23 [Z, 2W]",
              f"centre {x:.2f}, {y:.2f}, pin 1 at {pins['1'][0]:.2f}, {pins['1'][1]:.2f}, largest pin offset {math.dist(want[worst], pins[worst]):.2f} mm",
              math.dist(want[worst], pins[worst]) <= TOL)
    face = seen.board.footprints["DP40"][3]
    yield Row("Face of the header", "F.Cu", face, face == "F.Cu")


def port_rows(seen, base):
    for port in PORTS:
        name = f"{port.ref}, {port.what}"
        try:
            along, across, angle, face = seen.port(port)
        except ValueError as exc:
            yield Row(f"{name}: movement", "measured", str(exc), False)
            continue
        was, was_across, was_angle, was_face = base.port(port)
        move = along - was
        text = f"{along:.2f}, moved {move:+.2f} mm"
        ok = abs(move) <= MOVE_LIMIT + 1e-6
        if abs(across - was_across) > .01 + 1e-6:
            text, ok = text + f", and {across - was_across:+.2f} mm across the edge", False
        if (angle, face) != (was_angle, was_face):
            text, ok = text + f", now {angle:g} degrees on {face}", False
        yield Row(f"{name}: movement along the edge", f"at most {MOVE_LIMIT:.0f} mm from {was:.2f} ({port.axis}, {TAG})", text, ok)
        yield Row(f"{name}: offset from the Pi Zero", f"{port.pi:.2f} = {port.pi_text}", f"{along:.2f}, {along - port.pi:+.2f} mm", None)


def check(pcb, base):
    seen = Seen(pcb)
    return [*outline_rows(seen), *via_rows(seen), *fixed_rows(seen), *port_rows(seen, base)]


def fallback():
    """The board the movement is counted from. The tag must still be the board that the brief names."""
    run = subprocess.run(["git", "-C", str(ROOT), "show", f"{TAG}:{PCB}"], capture_output=True)
    if run.returncode or not md5(run.stdout).hexdigest().startswith(TAG_MD5):
        raise ValueError(f"Tag {TAG} is missing or holds another board. Fetch the tags")
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "fallback.kicad_pcb"
        path.write_bytes(run.stdout)
        return Seen(path)


def table(rows):
    mark = {True: "PASS", False: "**FAIL**", None: "for information"}
    return ["| Item | Limit or Pi Zero value | Board | Result |", "|---|---|---|---|",
            *(f"| {r.item} | {r.want} | {r.have} | {mark[r.ok]} |" for r in rows)]


def document(boards, sources=SOURCES):
    """boards: {name: (md5, rows)}"""
    lines = ["# Hard constraints and Raspberry Pi Zero positions", "",
             "Written by `tools/hard_constraints.py`, do not edit. Checklist item R6.13.", "",
             "Coordinates in mm from the corner at the top left, with the USB and HDMI edge at the top and the header at the bottom. The Pi Zero",
             "drawing is turned by 180 degrees to match. A connector position is the centre of its opening.", "",
             f"Movement is counted from the board of tag `{TAG}`. It is pass or fail, limit {MOVE_LIMIT:.0f} mm. The offset from the Pi Zero is a separate row, for information.",
             "The final board has the footprint `MountingHole_2.7mm_M2.5`. A board with 3.0 mm holes is an old state and fails.", ""]
    for name, (digest, rows) in boards.items():
        lines += [f"## {name}", "", f"Board file md5 `{digest}`.", "", *table(rows), ""]
        far = [r for r in rows if r.ok is None and "HDMI1" in r.item and not re.search(r"[+-][0]\.\d\d mm$", r.have)]
        if far:
            miss = re.search(r"([\d.]+) mm$", far[0].have)[1]
            lines += [f"For information: a standard Raspberry Pi Zero case does not fit: the HDMI opening is {miss} mm off. {NO_CASE}", ""]
    lines += ["## Sources", "", *(f"- [{key}] {text}" for key, text in sources.items()),
              "- microSD slot centre: Hirose DM3 series 2017.1 p3, 7.35 mm from the right side of the shell. The other openings are at the centre of their lands.",
              "- Via sizes: JLCPCB capability page, option accepted in docs/BRIEF.md. The Pi Zero drawing gives no tolerance for the connectors.", ""]
    return "\n".join(lines)


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("boards", nargs="*", default=[str(ROOT / PCB)], metavar="[NAME=]BOARD")
    cli.add_argument("--write", type=Path, help="write the table as Markdown")
    args = cli.parse_args()
    base, done = fallback(), {}
    for text in args.boards:
        name, _, path = text.rpartition("=")
        rows = check(path, base)
        name = name or Path(path).stem
        if name in done:
            raise ValueError(f"Two boards named {name}")
        done[name] = md5(Path(path).read_bytes()).hexdigest(), rows
        print("\n".join([name, *table(rows)]))
    if args.write:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(document(done))
    failed = [f"{n}: {r.item}" for n, (_, rows) in done.items() for r in rows if r.ok is False]
    print("FAIL " + "; ".join(failed) if failed else "PASS")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
