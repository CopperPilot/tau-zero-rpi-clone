"""What to compare in JLCPCB's assembly preview: every part that must not be turned, its angle in the CPL and where its pin 1 has to appear.

    PYTHONPATH=<rea-hardware>/src:tools python tools/jlc_preview.py BOARD.kicad_pcb CPL.csv NEW_DIR

JLCPCB publishes no rule for the angle of parts on the bottom. Our CPL has KiCad's angle K. KiKit and kicad-jlcpcb-tools write 180 - K, and
users report K - 180 as well. So the bottom angles are open until somebody has looked at the preview and saved the record
rea/tau-zero-rpi-clone.jlc-preview.json:

    {"cpl_sha256": "...", "bom_sha256": "...", "date": "2026-12-31", "rule": "K", "pictures": {"docs/fab/preview-bottom.png": "sha256"}, "correct": ["U1", "UD1", ...]}

"rule" is K, 180-K or K-180: what the bottom angles of that CPL were made with. "correct" names every part of the table that was seen with
pin 1 in its place. The record counts only for the CPL and the BOM with these checksums:
with another BOM another part can lie on the same land.
"""
import argparse
import csv
from dataclasses import dataclass
import hashlib
from html import escape
import json
from pathlib import Path
import sys
import tempfile
from xml.etree import ElementTree

from rea_hardware import kicad, routing

ROOT = Path(__file__).resolve().parents[1]
RECORD = ROOT / "rea/tau-zero-rpi-clone.jlc-preview.json"
RULES = {"K": lambda k: k % 360, "180-K": lambda k: (180 - k) % 360, "K-180": lambda k: (k - 180) % 360}
MLCC = "multilayer ceramic, two equal terminations: "
# LCSC codes of two-pad parts that may be turned by 180 degrees, with the maker's sheet that shows it. Links: docs/fab/parts-audit.md. Read on
# 28 Dec 2026. A code that is not here counts as polarised, so a new or changed part is listed until somebody has read its sheet.
SYMMETRIC = {code: source for codes, source in (
    ("C106224 C106225 C106226 C106227 C138135 C138163 C138165 C142018 C155737 C155745 C273283 C274341 C274346 C295780 C295785 C295786 C295802 "
     "C327390 C327392 C57784 C77623 C851667", "thick film resistor: YAGEO RC_L series V.12, marking and construction"),
    ("C852211 C852795 C852949", "thin film resistor: YAGEO RT series V.16, marking and construction"),
    ("C100162", "thick film resistor: LIZ, Approval Specification for Thick Film Chip Resistors Type CR"),
    ("C15525", MLCC + "Samsung CL05A106MQ5NUNC reference sheet p1"), ("C315248", MLCC + "Samsung CL05A106MP5NUNC reference sheet p1"),
    ("C96446", MLCC + "Samsung CL10A106MA8NRNC reference sheet p1"), ("C59461 C86295 C170153 C368809", MLCC + "Samsung MLCC catalogue Nov 2015, CL series"),
    ("C6204143", MLCC + "Murata GRM035R61C225ME01 sheet"), ("C335103", MLCC + "Murata GRM035R60J475ME15 sheet"), ("C140782", MLCC + "Murata GRM188R60J476ME15-01A sheet p2"), ("C76932", MLCC + "Murata GRM033R60J224ME15 sheet"),
    ("C85901 C85923", MLCC + "Murata chip MLCC catalogue 2018, GRM series"), ("C62164 C285110", MLCC + "FH General Series MLCC specification"),
    ("C272854", MLCC + "YAGEO X7R series V.26, fig. 1"), ("C190183 C326573", MLCC + "YAGEO X5R series V.30, fig. 1"), ("C541209", MLCC + "YAGEO NP0 series V.21, fig. 1"),
    ("C24383011", "inductor without a start mark: Abracon AOTA-B252010S sheet, 'No Marking'"),
    ("C668312", "inductor without a start mark: Murata J(E)TE243A-0006B-01 p1, 'No Marking'"),
    ("C5122469", "inductor without a start mark: Cybermax CMLO252010T sheet p1, drawing and picture"),
    ("C2849424", "inductor without a start mark: DMBJ PNLS specification A2 p3, fig. 1 (larger sizes in fig. 2 have one)"),
    ("C2443373", "bidirectional clamp with two cathodes: Nexperia PESD24VF1BL, 14 Feb 2014, p2"),
    ("C231329", "push button, one contact between two equal terminals: Omron B3U sheet A162-CN1-04, drawing of B3U-1000P")) for code in codes.split()}
# Names of two equal ends in the symbol. With others, as K and A or + and -, a part is listed whatever the table says
EQUAL = ({"K1", "K2"}, {"1", "2"}, {"~"}, {""})


@dataclass
class Directed:
    ref: str
    value: str
    face: str            # Top or Bottom
    angle: float         # in the CPL
    pin: str             # the land to look for
    name: str            # its function
    place: str           # where it appears, looking at that face
    dx: float            # from the middle of the lands, mm, right and up as seen
    dy: float
    pads: int
    x: float             # middle of the lands, from the top left corner as seen
    y: float
    size: tuple          # of all lands, as seen


def pin_names(sch):
    """{ref: (value, {pin number: name}, LCSC code or "" when it is missing or not clear)} from the schematic."""
    with tempfile.TemporaryDirectory() as folder:
        xml = Path(folder) / "net.xml"
        run = kicad.run_cli("sch", "export", "netlist", "--format", "kicadxml", "-o", str(xml), str(sch))
        if run.returncode or not xml.exists():
            raise ValueError(f"No netlist: {run.stderr[-300:]}")
        tree = ElementTree.parse(xml)
    parts = {(p.get("lib"), p.get("part")): {n.get("num"): n.get("name") for n in p.findall("./pins/pin")} for p in tree.findall("./libparts/libpart")}
    out = {}
    for comp in tree.findall("./components/comp"):
        source = comp.find("libsource")
        codes = {(f.text or "").strip() for f in comp.findall("./fields/field") if f.get("name") in ("LCSC", "LCSC Part")} - {""}
        out[comp.get("ref")] = comp.findtext("value") or "", parts.get((source.get("lib"), source.get("part")), {}), codes.pop() if len(codes) == 1 else ""
    return out


def symmetric(code, pins, lands):
    """May the part be turned by 180 degrees without harm? Only when its data sheet shows it and its symbol does not say otherwise."""
    return len(lands) == 2 and code in SYMMETRIC and {pins.get(n, "?") for n in lands} in EQUAL


def first_pin(numbers):
    """Pin 1, or the corner ball or contact A1."""
    for want in ("1", "A1"):
        if want in numbers:
            return want
    return min((n for n in numbers if n.startswith("A1")), default=min(numbers))


def where(dx, dy, size):
    """In words. Less than a tenth of the part off the middle is the middle."""
    x = "" if abs(dx) < size[0] / 10 else "right" if dx > 0 else "left"
    y = "" if abs(dy) < size[1] / 10 else "upper" if dy > 0 else "lower"
    return {"": "middle", "upper": "top", "lower": "bottom"}[y] if not x else f"{y} {x}" if y else x


def directed(pcb, cpl, sch):
    """The parts of the CPL that must not be turned, both faces."""
    board, pins = routing.load(pcb), pin_names(sch)
    x0, y0, x1, _ = board.outline.bounds
    lands = {}
    for p in board.pads:
        if p.num:
            lands.setdefault(p.ref, []).append(p)
    out = []
    for row in cpl:
        ref, face = row["Designator"], row["Layer"]
        value, names, code = pins.get(ref, ("", {}, ""))
        mine = lands.get(ref)
        if not mine:
            raise ValueError(f"{ref} of the CPL has no numbered land on the board")
        numbers = {p.num for p in mine}
        if symmetric(code, names, numbers):
            continue
        boxes = [p.geom().bounds for p in mine]
        box = [f(b[i] for b in boxes) for i, f in enumerate((min, min, max, max))]
        middle = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        pin = first_pin(numbers)
        at = next(p for p in mine if p.num == pin)
        # The back is seen with the board turned over left to right, so x changes its sign and the connector edge stays at the top
        flip = -1 if face == "Bottom" else 1
        dx, dy = flip * (at.x - middle[0]), middle[1] - at.y
        size = box[2] - box[0], box[3] - box[1]
        out.append(Directed(ref, value, face, float(row["Rotation"]) % 360, pin, names.get(pin, ""), where(dx, dy, size), round(dx, 2) + 0.0, round(dy, 2) + 0.0, len(mine),
                            middle[0] - x0 if flip == 1 else x1 - middle[0], middle[1] - y0, size))
    return sorted(out, key=lambda d: (d.face == "Top", -d.pads, d.ref))



def table(parts):
    lines = ["Seen from the face the part sits on. For the bottom the board is turned over left to right: the edge with HDMI and USB stays at the top.",
             "Pin 1 is given from the middle of the lands, in mm to the right and up. For a diode look for the band: K is the cathode. For the",
             "tantalum capacitor CP26 the stripe on the body is the positive end.", ""]
    for face in ("Bottom", "Top"):
        rows = [p for p in parts if p.face == face]
        lines += [f"### {face}: {len(rows)} parts", ""]
        if face == "Bottom":
            lines += ["| Part | Value | Pads | Angle K in the CPL | 180 - K | K - 180 | Pin | Must appear | Right, up |", "|---" * 9 + "|"]
            lines += [f"| {p.ref} | {p.value} | {p.pads} | {p.angle:g} | {RULES['180-K'](p.angle):g} | {RULES['K-180'](p.angle):g} | {p.pin} {p.name} | **{p.place}** | {p.dx:+.2f}, {p.dy:+.2f} |" for p in rows]
        else:
            lines += ["| Part | Value | Pads | Angle in the CPL | Pin | Must appear | Right, up |", "|---" * 7 + "|"]
            lines += [f"| {p.ref} | {p.value} | {p.pads} | {p.angle:g} | {p.pin} {p.name} | **{p.place}** | {p.dx:+.2f}, {p.dy:+.2f} |" for p in rows]
        lines.append("")
    return "\n".join(lines)


def picture(parts, face, size):
    """The face as it is seen, with the lands' outline of each part and a dot at pin 1."""
    s, (w, h) = 20, size
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-2 -2 {w + 4} {h + 4}" width="{(w + 4) * s}" height="{(h + 4) * s}" font-family="sans-serif">',
           f'<rect x="-2" y="-2" width="{w + 4}" height="{h + 4}" fill="white"/><rect width="{w}" height="{h}" rx="3" fill="#eef5ee" stroke="black" stroke-width="0.1"/>',
           f'<text x="0" y="-0.6" font-size="1.1">{face}, seen from this side. HDMI and USB edge at the top. Red: pin 1</text>']
    for p in (p for p in parts if p.face == face):
        a, b = p.size
        out += [f'<rect x="{p.x - a / 2:.2f}" y="{p.y - b / 2:.2f}" width="{a:.2f}" height="{b:.2f}" fill="none" stroke="#335" stroke-width="0.08"/>',
                f'<circle cx="{p.x + p.dx:.2f}" cy="{p.y - p.dy:.2f}" r="{min(.35, max(a, b) / 6):.2f}" fill="red"/>',
                f'<text x="{p.x:.2f}" y="{p.y + .3:.2f}" font-size="{min(1.2, max(.6, a / 3)):.2f}" text-anchor="middle">{escape(p.ref)}</text>']
    return "\n".join([*out, "</svg>", ""])


def open_points(parts, cpl_path, bom_path, record=None, root=ROOT):
    """(rule of the bottom angles, what keeps them from being proven). Without a record everything on the bottom is open."""
    record = record or RECORD
    bottom = [p.ref for p in parts if p.face == "Bottom"]
    if not record.is_file():
        return "K", [f"OPEN: no preview record. JLCPCB publishes no rule for the bottom, other tools write 180 - K. {len(bottom)} parts to look at, first: {', '.join(bottom[:12])}"]
    seen = json.loads(record.read_text())
    rule, lost = seen.get("rule"), []
    if rule not in RULES:
        raise ValueError(f"{record.name}: unknown rule {rule}")
    lost += [f"OPEN: the preview record is of another {name.upper()}" for name, path in (("cpl", cpl_path), ("bom", bom_path))
             if seen.get(f"{name}_sha256") != hashlib.sha256(Path(path).read_bytes()).hexdigest()]
    if missing := sorted({p.ref for p in parts} - set(seen.get("correct") or [])):
        lost.append(f"OPEN: not confirmed in the preview: {', '.join(missing)}")
    pictures = seen.get("pictures") or {}
    if not pictures:
        lost.append("OPEN: the preview record has no picture")
    lost += [f"OPEN: picture {name} is missing or another one" for name, digest in pictures.items()
             if not (root / name).is_file() or hashlib.sha256((root / name).read_bytes()).hexdigest() != digest]
    return rule, lost


def write(pcb, cpl_path, sch, out):
    with open(cpl_path, newline="") as stream:
        parts = directed(pcb, list(csv.DictReader(stream)), sch)
    x0, y0, x1, y1 = routing.load(pcb).outline.bounds
    for face in ("Top", "Bottom"):
        (out / f"pin1-{face.lower()}.svg").write_text(picture(parts, face, (x1 - x0, y1 - y0)))
    return parts


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", type=Path)
    cli.add_argument("cpl", type=Path)
    cli.add_argument("out", type=Path, help="new directory")
    args = cli.parse_args()
    args.out.mkdir(parents=True)
    parts = write(args.pcb, args.cpl, args.pcb.with_suffix(".kicad_sch"), args.out)
    (args.out / "PREVIEW.md").write_text("# Assembly preview\n\n" + table(parts))
    print(f"{sum(p.face == 'Bottom' for p in parts)} on the bottom, {sum(p.face == 'Top' for p in parts)} on the top")


if __name__ == "__main__":
    sys.exit(main())
