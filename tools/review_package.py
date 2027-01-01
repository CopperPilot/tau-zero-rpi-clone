"""Export every fabrication file of the committed board and check each against the board and the schematic.

    PYTHONPATH=<rea-hardware>/src python tools/review_package.py NEW_DIR [--once]

Writes NEW_DIR/fab: Gerber zip with drill files and the impedance table, BOM, CPL, schematic PDF, STEP, SHA256SUMS. NEW_DIR/REPORT.md lists
every check. All files are written even when a check fails, then NEW_DIR/HOLD.txt says so and the exit code is 1. The export runs twice, and
both must have identical checksums (--once skips that and is itself a failure). Nothing in the repository is changed, fab/ included.

Dates inside the files are set to the date of the last commit of hardware/, so a signature or a page in rea/ does not change the Gerbers. KiCad writes the colour records of a STEP file in random
order, so they are sorted. Nothing else is altered after KiCad wrote it.
Rotations: rea/tau-zero-rpi-clone.jlc-pads.json records supplier pads per part. The face of a part is taken from the board, since that file
was written for another layout. A part without a record keeps KiCad's angle. tools/jlc_angles.py then turns the angles to those that JLCPCB
needs, and the export stops where it knows none. JLCPCB publishes no rule for the bottom, so NEW_DIR/PREVIEW.md lists every part that must not be turned, and the check fails until rea/tau-zero-rpi-clone.jlc-preview.json records that all of
them were seen right in JLCPCB's assembly preview of exactly this CPL and BOM (tools/jlc_preview.py).
"""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass, field
from datetime import datetime, timezone
from fnmatch import fnmatch
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from xml.etree import ElementTree
import zipfile

import jlc_angles
import jlc_preview
import one_thread
from rea_hardware import fab, kicad
from rea_hardware import sexpr as sx
from rea_hardware.gates import run_gates
from rescope import legend_widths

ROOT = Path(__file__).resolve().parents[1]
SLUG = "tau-zero-rpi-clone"
TABLE = "impedance-table.txt"
COPPER = {"F_Cu": "gtl", "In1_Cu": "g1", "In2_Cu": "g2", "In3_Cu": "g3", "In4_Cu": "g4", "B_Cu": "gbl"}
OTHER = {"F_Mask": "gts", "B_Mask": "gbs", "F_Paste": "gtp", "B_Paste": "gbp", "F_Silkscreen": "gto", "B_Silkscreen": "gbo", "Edge_Cuts": "gm1"}
PLOTS = {f"{SLUG}-{k}.{v}" for k, v in {**COPPER, **OTHER}.items()} | {f"{SLUG}-PTH.drl", f"{SLUG}-NPTH.drl", f"{SLUG}-job.gbrjob"}
BARE = ("TestPoint*", "MountingHole*")  # copper or a hole only, nothing to buy or place

# Date fields only. Never touch other text on a matching line, or image commands.
STAMP = re.compile(
    rb'^(%TF\.CreationDate,|; #@! TF\.CreationDate,| +"CreationDate": "|'
    rb"G04 Created by KiCad \(PCBNEW [^)\r\n]+\) date |; DRILL file KiCad [^\r\n]*? date )"
    rb"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:[+-]\d{2}:\d{2}|Z)?",
    flags=re.M,
)
STEP_STAMP = re.compile(rb"(\AISO-10303-21;\s+HEADER;.{0,400}?FILE_NAME\('[^']*',\s*')\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d", re.S)
PDF_STAMP = re.compile(rb"(/(?:CreationDate|ModDate) ?\(D:)[^)]*")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass
class Report:
    rows: list = field(default_factory=list)

    def add(self, name, problems, good="ok"):
        problems = [str(p) for p in problems]
        self.rows.append((name, not problems, "; ".join(problems[:12]) + (f"; and {len(problems) - 12} more" if len(problems) > 12 else "") or good))

    def run(self, name, call, good="ok"):
        """A check that crashes has failed."""
        try:
            self.add(name, call(), good)
        except Exception as exc:  # noqa: BLE001 - whatever stops a check is its failure
            self.add(name, [f"{type(exc).__name__}: {exc}"])

    @property
    def failed(self):
        return [name for name, ok, _ in self.rows if not ok]


# ---------------------------------------------------------------- board

def without_fills(pcb):
    """(board without its fills, fills per zone), to tell a refill from any other change."""
    root = sx.load(pcb)
    fills = []
    for zone in sx.children(root, "zone"):
        fills.append([c for c in zone if isinstance(c, list) and c and c[0] == "filled_polygon"])
        zone[:] = [c for c in zone if not (isinstance(c, list) and c and c[0] == "filled_polygon")]
    return root, fills


def refill_changes(before, after):
    (a, fills_a), (b, fills_b) = without_fills(before), without_fills(after)
    if a != b:
        yield "the refill changed more than zone fills"
    if fills_a != fills_b:
        n = sum(x != y for x, y in zip(fills_a, fills_b)) + abs(len(fills_a) - len(fills_b))
        yield f"{n} of {len(fills_b)} zones differ after the refill: refill all zones and save the board before the commit"


def schematic_parts(sch):
    """{ref: (value, footprint name, LCSC code)} of everything the schematic wants fitted."""
    with tempfile.TemporaryDirectory() as folder:
        xml = Path(folder) / "net.xml"
        run = kicad.run_cli("sch", "export", "netlist", "--format", "kicadxml", "-o", str(xml), str(sch))
        if run.returncode or not xml.exists():
            raise ValueError(f"No netlist: {run.stderr[-300:]}")
        tree = ElementTree.parse(xml)
    parts = {}
    for comp in tree.findall("./components/comp"):
        flags = {p.get("name") for p in comp.findall("property")}
        name = (comp.findtext("footprint") or "").split(":")[-1]
        if flags & {"dnp", "exclude_from_bom"} or any(fnmatch(name, b) for b in BARE):
            continue
        codes = {(f.text or "").strip() for f in comp.findall("./fields/field") if f.get("name") in ("LCSC", "LCSC Part")} - {""}
        parts[comp.get("ref")] = comp.findtext("value") or "", name, codes.pop() if len(codes) == 1 else ""
    if not parts:
        raise ValueError("The schematic has no parts")
    return parts


def table(path):
    with open(path, newline="") as stream:
        return list(csv.DictReader(stream))


def bom_errors(rows, parts):
    """BOM against the schematic, part for part."""
    seen = Counter()
    for row in rows:
        refs = [r.strip() for r in row["Designator"].split(",") if r.strip()]
        seen.update(refs)
        for ref in refs:
            if ref not in parts:
                yield f"{ref} is not a fitted part of the schematic"
                continue
            value, name, code = parts[ref]
            if not code or row["LCSC Part #"].strip() != code:
                yield f"{ref}: LCSC code {row['LCSC Part #'] or 'missing'}, schematic {code or 'missing or two codes'}"
            if row["Footprint"].strip() != name:
                yield f"{ref}: footprint {row['Footprint']}, schematic {name}"
            if row["Comment"].strip() != value.strip():
                yield f"{ref}: value {row['Comment']}, schematic {value}"
    yield from (f"{ref} is missing in the BOM" for ref in sorted(set(parts) - set(seen)))
    yield from (f"{ref} is {n} times in the BOM" for ref, n in sorted(seen.items()) if n > 1)


def board_places(pcb):
    """KiCad's own position file: {ref: (x, y, angle, face)}, all footprints."""
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "pos.csv"
        run = kicad.run_cli("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", str(out), str(pcb))
        if run.returncode or not out.exists():
            raise ValueError(f"No position file: {run.stderr[-300:]}")
        return {r["Ref"]: (float(r["PosX"]), float(r["PosY"]), float(r["Rot"]) % 360, r["Side"].capitalize()) for r in table(out)}


def cpl_errors(rows, parts, places, angles):
    """CPL against the schematic and KiCad's own position file. angles: those taken from the supplier's pads."""
    seen = Counter(r["Designator"] for r in rows)
    yield from (f"{ref} is missing in the CPL" for ref in sorted(set(parts) - set(seen)))
    yield from (f"{ref} is not a fitted part of the schematic" for ref in sorted(set(seen) - set(parts)))
    yield from (f"{ref} is {n} times in the CPL" for ref, n in sorted(seen.items()) if n > 1)
    for row in rows:
        ref = row["Designator"]
        if ref not in places:
            yield f"{ref} is not in KiCad's position file"
            continue
        x, y, angle, face = places[ref]
        have = float(row["Mid X"].removesuffix("mm")), float(row["Mid Y"].removesuffix("mm"))
        if abs(have[0] - x) > .001 or abs(have[1] - y) > .001:
            yield f"{ref}: at {have}, board {x}, {y}"
        if row["Layer"] != face:
            yield f"{ref}: on {row['Layer']}, board {face}"
        try:
            want = jlc_angles.cpl_angle(angles.get(ref, angle), face, parts[ref][2] if ref in parts else "", ref)
        except ValueError as exc:
            yield f"{ref}: {exc}"
            continue
        if abs((float(row["Rotation"]) - want + 180) % 360 - 180) > .06:
            yield f"{ref}: {row['Rotation']} degrees, expected {want:g}"


def turn_errors(angles, places, codes):
    """An angle taken from a supplier record that differs from KiCad's. A record turned by 180 degrees still fits the lands of a symmetric part."""
    for ref, angle in sorted(angles.items()):
        if ref not in places or ref not in codes:
            yield f"{ref} is not on the board"
            continue
        want = jlc_preview.supplier_turn(codes[ref], places[ref][3])
        have = (angle - places[ref][2]) % 360
        if abs((have - want + 180) % 360 - 180) > .06:
            yield f"{ref}: the supplier record of {codes[ref]} turns it by {have:g} degrees, known is {want}"


def jlc_rule(path, bom):
    """Turn the angles of the pipeline's CPL to JLCPCB's, once. By the code each part is ordered with. When one is unknown, the file is removed."""
    codes = {ref.strip(): row["LCSC Part #"].strip() for row in bom for ref in row["Designator"].split(",")}
    rows = table(path)
    for row in rows:
        try:
            row["Rotation"] = f"{jlc_angles.cpl_angle(float(row['Rotation']), row['Layer'], codes.get(row['Designator']), row['Designator']):.1f}"
        except ValueError as exc:
            path.unlink()
            raise ValueError(f"{row['Designator']}: {exc}") from exc
    with open(path, "w", newline="") as stream:
        out = csv.DictWriter(stream, rows[0].keys())
        out.writeheader()
        out.writerows(rows)


def supplier_angles(work, pcb):
    """(angles, problems). Writes the record with the faces of this board into the copy, for the gate."""
    path = work / "rea" / f"{SLUG}.jlc-pads.json"
    parts = fab._rows_for_bom(kicad.load_board(pcb))
    face = {f.ref: f.side for f in parts}
    angles, problems, good = {}, [], {}
    for key, item in json.loads(path.read_text()).items():
        item["bottom_refs"] = [r for r in item["refs"] if face.get(r) == "bottom"]
        path.write_text(json.dumps({key: item}))
        try:
            angles.update(fab.jlc_rotations(work, SLUG, parts, pcb))
            good[key] = item
        except ValueError as exc:
            problems.append(f"{key}: {exc}")
    path.write_text(json.dumps(good, indent=1) + "\n")
    return angles, problems


# ---------------------------------------------------------------- files

def commit_time():
    run = subprocess.run(["git", "-C", str(ROOT), "log", "-1", "--format=%ct", "--", "hardware"], capture_output=True, text=True)
    if run.returncode or not run.stdout.strip():
        raise ValueError("Not a git checkout, the date of the commit is unknown")
    return datetime.fromtimestamp(int(run.stdout), timezone.utc).replace(microsecond=0)


def set_dates(folder, when):
    """Every file of KiCad that carries a date must match its pattern. A new format is then a failure and not a silent difference."""
    iso = when.strftime("%Y-%m-%dT%H:%M:%SZ").encode()
    for path in sorted(folder.rglob("*")):
        if path.suffix in (".csv", ".zip", ".txt") or path.is_dir():
            continue
        data = path.read_bytes()
        if path.suffix == ".step":
            new, n = STEP_STAMP.subn(rb"\g<1>" + iso[:-1], data)
            new = sort_step_styles(new.decode("latin-1")).encode("latin-1")
        elif path.suffix == ".pdf":
            new, n = PDF_STAMP.subn(lambda m: m[1] + when.strftime("%Y%m%d%H%M%SZ").encode()[:len(m[0]) - len(m[1])].ljust(len(m[0]) - len(m[1])), data)
        else:
            new, n = STAMP.subn(rb"\g<1>" + iso, data)
        if not n:
            raise ValueError(f"No date found in {path.name}")
        path.write_bytes(new)


STEP_ENTITY = re.compile(r"#(\d+) = ((?:'(?:[^']|'')*'|[^';])*);\r?\n")
STEP_TOKEN = re.compile(r"'(?:[^']|'')*'|#(\d+)")
STEP_STYLES = "MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION("


def sort_step_styles(text):
    """KiCad writes the colour records at the end of a STEP file in an order that differs from run to run. Put them into one order, with
    equal records once, and number them again. The geometry before them is not touched."""
    begin = re.search(r"(?m)^#(\d+) = " + re.escape(STEP_STYLES), text)
    stop = text.rindex("ENDSEC;")
    if not begin:
        raise ValueError("No colour records in the STEP file")
    first, tail = int(begin[1]), text[begin.start():stop]
    body = {int(m[1]): re.sub(r"\s*\n\s*", "", m[2]) for m in STEP_ENTITY.finditer(tail)}
    if STEP_ENTITY.sub("", tail).strip() or min(body) != first:
        raise ValueError("The end of the STEP file is not a list of records")
    roots = [n for n, b in body.items() if b.startswith(STEP_STYLES)]
    key, order = {}, {}

    def refs(n):
        return [int(m[1]) for m in STEP_TOKEN.finditer(body[n]) if m[1] and int(m[1]) >= first]

    def walk(n):
        """The record's text with every reference to another colour record replaced by a digest of that one."""
        if n not in key:
            parts = STEP_TOKEN.sub(lambda m: m[0] if not m[1] or int(m[1]) < first else "@" + walk(int(m[1])), body[n])
            if n in roots:  # a set, its order has no meaning
                head, items, end = re.fullmatch(r"(.*?,\()(.*?)(\),.*)", parts, re.S).groups()
                parts = head + ",".join(sorted(items.split(","))) + end
            key[n] = hashlib.sha256(parts.encode()).hexdigest()
        return key[n]

    for n in body:
        walk(n)
    out = []

    def emit(n):
        if key[n] in order:
            return
        below = sorted(refs(n), key=key.get) if n in roots else refs(n)
        order[key[n]] = first + len(order)
        place = len(out)
        out.append("")
        for k in below:
            emit(k)
        line = STEP_TOKEN.sub(lambda m: m[0] if not m[1] or int(m[1]) < first else f"#{order[key[int(m[1])]]}", body[n])
        if n in roots:
            head, _, end = re.fullmatch(r"(.*?,\()(.*?)(\),.*)", line, re.S).groups()
            line = head + ",".join(dict.fromkeys(f"#{order[key[k]]}" for k in below if f"#{k}" in body[n])) + end
        out[place] = f"#{order[key[n]]} = {line};\n"

    for n in sorted(roots, key=key.get):
        emit(n)
    if len(order) != len(set(key.values())):
        raise ValueError("Colour records that nothing refers to")
    return text[:begin.start()] + "".join(out) + text[stop:]


def pack(archive, files, when):
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(files, key=lambda p: p.name):
            info = zipfile.ZipInfo(path.name, when.timetuple()[:6])
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, path.read_bytes())


def zip_errors(archive, gerbers, want=None):
    want = PLOTS | {TABLE} if want is None else want
    with zipfile.ZipFile(archive) as z:
        names = z.namelist()
        yield from (f"{n} is missing in the zip" for n in sorted(want - set(names)))
        yield from (f"{n} does not belong in the zip" for n in sorted(set(names) - want))
        yield from (f"{n} is twice in the zip" for n, k in Counter(names).items() if k > 1)
        for n in set(names) & want:
            if z.read(n) != (gerbers / n).read_bytes():
                yield f"{n} in the zip differs from the plotted file"
            if len(z.read(n)) < 50:
                yield f"{n} is empty"
        for n in names:
            if n.endswith(".drl"):
                span = re.search(rb"TF\.FileFunction,\w+,(\d+),(\d+),(\w+)", z.read(n))
                if not span or (span[1], span[2]) != (b"1", b"6") or span[3] not in (b"PTH", b"NPTH"):
                    yield f"{n} is not a drill file through layers 1 to 6"


def private_words():
    """What must not leave this machine: names of the user, of the machine, and of the committers. Read here, not typed in."""
    words = {getpass.getuser(), socket.gethostname(), Path.home().name}
    for key in ("user.name", "user.email"):
        words.add(subprocess.run(["git", "-C", str(ROOT), "config", key], capture_output=True, text=True).stdout.strip())
    log = subprocess.run(["git", "-C", str(ROOT), "log", "--format=%an%n%ae%n%cn%n%ce"], capture_output=True, text=True).stdout
    words |= set(log.splitlines())
    words = {w for w in words if w} - {"noreply@github.com", "GitHub"}
    return {w for w in words if len(w) > 3 and w.lower() not in ("root", "user", "localhost")}


PATHS = re.compile(rb"(?:/home/|/Users/|/media/|/mnt/|/tmp/|/root/|[A-Z]:\\\\?(?:Users|Documents))[\w.\\/-]*|[\w.+-]+@[\w-]+\.[a-z]{2,}", re.I)


def zip_frame(path):
    """A zip without the packed data of its files: names, extra fields, comments and anything put between them. Packed bytes are random and
    match an address now and then; the unpacked files are searched instead."""
    data = bytearray(path.read_bytes())
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            head = i.header_offset
            start = head + 30 + int.from_bytes(data[head + 26:head + 28], "little") + int.from_bytes(data[head + 28:head + 30], "little")
            data[start:start + i.compress_size] = bytes(i.compress_size)
    return bytes(data)


def privacy_errors(folder, words):
    want = re.compile(rb"|".join(sorted((re.escape(w.encode()) for w in words), key=len, reverse=True)) or rb"(?!)", re.I)
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        rel = path.relative_to(folder).as_posix()
        texts = {rel: zip_frame(path) if path.suffix == ".zip" else path.read_bytes()}
        if path.suffix == ".zip":
            with zipfile.ZipFile(path) as z:
                texts.update({f"{rel}:{i.filename}": z.read(i) + i.comment for i in z.infolist()})
        if path.suffix == ".pdf":  # the text sits in compressed streams
            for tool in (["pdftotext", str(path), "-"], ["pdfinfo", str(path)]):
                texts[f"{rel}:{tool[0]}"] = subprocess.run(tool, capture_output=True, check=True).stdout
        for name, data in texts.items():
            for hit in {m[0] for rx in (want, PATHS) for m in rx.finditer(data)}:
                yield f"{name} contains {hit[:60].decode(errors='replace')!r}"


# ---------------------------------------------------------------- package

def export(out, when):
    """One export into out/fab. Returns its Report."""
    rep, work = Report(), out / "work"
    shutil.copytree(ROOT / "hardware", work / "hardware", ignore=shutil.ignore_patterns("*.lck", "*.kicad_prl", "*-backups"))
    shutil.copytree(ROOT / "rea", work / "rea", ignore=shutil.ignore_patterns("evidence", "reviews"))
    pcb, sch = (work / "hardware" / f"{SLUG}.kicad_{e}" for e in ("pcb", "sch"))
    committed = ROOT / "hardware" / pcb.name
    proj = kicad.find_project(work)
    angles, problems = {}, ["not read"]

    def refill():
        kicad.refill_zones(proj)
        return refill_changes(committed, pcb)

    rep.run("Zones: the refill changes nothing", refill, "saved fills are those of a fresh refill")
    try:
        angles, problems = supplier_angles(work, pcb)
    except Exception as exc:  # noqa: BLE001 - the export goes on without the record, the row fails
        problems = [f"{type(exc).__name__}: {exc}"]
    rep.add("Rotations: supplier pad records fit the board", problems, f"{len(angles)} parts turned to their supplier pads")

    files = work / "fab"
    log = fab._board_package(work, proj, "jlcpcb", files)
    gerbers = files / "gerbers"
    for path in gerbers.glob("*-drl_map.gbr"):  # a drawing for people. JLCPCB would read it as another layer
        path.unlink()
    wanted = {f"{SLUG}{s}" for s in ("-gerbers.zip", "-bom.csv", "-cpl.csv", ".step", "-schematic.pdf")}
    rep.add("Export: all files", [f"{n} is missing" for n in sorted(wanted) if not (files / n).is_file()] + ([log["step_error"]] if "step_error" in log else []),
            f"{len(wanted)} files")

    def gate():
        result, = run_gates(work, only=["fab.package"], offline=True)["results"]
        if result["status"] not in ("PASS", "WARN") or result["id"] != "fab.package":
            yield from ([f["message"] for f in result["findings"] if f["severity"] == "error"] or [f"gate is {result['status']}"])
            return
        seen = result["metrics"]
        if (seen.get("gerber_copper_layers_checked"), seen.get("gerber_layers_checked"), seen.get("drill_files_checked")) != (6, 13, 2) or seen.get("plot_mismatches"):
            yield f"compared {seen.get('gerber_copper_layers_checked')} copper layers and {seen.get('drill_files_checked')} drill files"

    # Before the table goes in: the gate takes every file that KiCad did not plot for a stray
    rep.run("Gerbers and drill: a second plot of the board is the same (gate fab.package)", gate, "6 copper layers, 7 others, 2 drill files")
    rep.run("Legend: shapes wide enough, pin 1 marks left on the new plots (legend_widths.py)", lambda: [f"{f.where}: {f.message}" for f in legend_widths.check(
        legend_widths.shapes(pcb), legend_widths.directed(pcb), legend_widths.read_plots(files / f"{SLUG}-gerbers.zip"), legend_widths.registered()).findings], "both faces")
    rep.run("Solder mask webs of the new plots (gate fab.mask_web)", lambda: mask_errors(work), "both faces")
    set_dates(files, when)
    run = subprocess.run([sys.executable, str(ROOT / "tools/rescope/impedance_table.py"), str(pcb), str(gerbers / TABLE)], capture_output=True, text=True, cwd=ROOT)
    lines = (run.stderr or run.stdout).strip().splitlines()
    lost = run.returncode or not (gerbers / TABLE).is_file()
    rep.add("Impedance table", [(lines[0] if lines else "no output")[:600]] if lost else [], lines[-1].split(": ", 1)[-1] if lines else "written")
    archive = files / f"{SLUG}-gerbers.zip"
    archive.unlink()
    pack(archive, gerbers.iterdir(), when)
    rep.run("Zip: exactly the plotted files and the impedance table", lambda: zip_errors(archive, gerbers), f"{len(PLOTS) + 1} files, all drills through layers 1 to 6")

    cpl_path, places, turned, seen = files / f"{SLUG}-cpl.csv", board_places(pcb), [], ["the table of parts was not made"]
    jlc_rule(cpl_path, table(files / f"{SLUG}-bom.csv"))  # an unknown angle ends the export: no CPL with a wrong one is left in the package
    try:
        turned = jlc_preview.write(pcb, cpl_path, sch, out)
        seen = jlc_preview.open_points(turned, cpl_path, files / f"{SLUG}-bom.csv")
    except Exception as exc:  # noqa: BLE001 - the row for the preview then fails
        seen = [f"{type(exc).__name__}: {exc}"]
    parts, bom, cpl = {}, table(files / f"{SLUG}-bom.csv"), table(cpl_path)

    def bom_check():
        parts.update(schematic_parts(sch))
        return bom_errors(bom, parts)

    rep.run("BOM: matches the schematic part for part", bom_check, f"{len(cpl)} parts on {len(bom)} lines")
    faces = Counter(r["Layer"] for r in cpl)
    rep.run("CPL: matches the schematic and KiCad's positions", lambda: cpl_errors(cpl, parts, places, angles),
            f"{faces['Top']} on top, {faces['Bottom']} on the bottom")
    rep.run("Supplier records turn no part", lambda: turn_errors(angles, places, {r: p[2] for r, p in parts.items()}), f"{len(angles)} parts")
    rep.run("Pin 1 seen in JLCPCB's preview", lambda: seen, "all parts of PREVIEW.md confirmed")
    rep.run("Privacy: no names, addresses or local paths", lambda: privacy_errors(files, private_words()), "none found")
    shutil.rmtree(gerbers)  # the zip has them
    shutil.move(files, out / "fab")
    shutil.rmtree(work)
    sums = "".join(f"{sha(p)}  {p.name}\n" for p in sorted((out / "fab").iterdir()))
    (out / "fab/SHA256SUMS").write_text(sums)
    bare = sorted({r["Designator"] for r in cpl} - set(angles))
    text = "# Look at these parts in JLCPCB's assembly preview\n\n" + jlc_preview.table(turned)
    text += f"\nNo record of the supplier's pads, so their angle rests on our footprint alone: {', '.join(p.ref for p in turned if p.ref in bare) or 'none'}.\n"
    (out / "PREVIEW.md").write_text(text)
    return rep, turned


def mask_errors(work):
    """The gate compares the lands of the board with the zip in fab/, so it says something only about a zip of the same board."""
    result, = run_gates(work, only=["fab.mask_web"], offline=True)["results"]
    sides = (result["metrics"].get("mask_web") or {}).get("sides") or {}
    if result["status"] != "PASS" or set(sides) != {"F", "B"}:
        yield from ([f["message"] for f in result["findings"] if f["severity"] == "error"] or [f"gate is {result['status']}, measured {sorted(sides) or 'nothing'}"])


def differences(a, b):
    one, two = ({p.name: sha(p) for p in folder.iterdir()} for folder in (a, b))
    return [f"{n} differs" for n in sorted(one.keys() | two.keys()) if one.get(n) != two.get(n)]


def build(out, once=False):
    out = Path(out).resolve()
    if out == ROOT or out.is_relative_to(ROOT):
        raise ValueError("Choose a new directory outside the repository")
    out.mkdir(parents=True, exist_ok=False)
    when = commit_time()
    pcb = ROOT / "hardware" / f"{SLUG}.kicad_pcb"
    digest = sha(pcb)
    rep, turned = export(out, when)
    if once:
        rep.add("Two exports have identical checksums", ["not checked, --once"])
    else:
        with tempfile.TemporaryDirectory(dir=os.environ.get("TMPDIR")) as folder:
            export(Path(folder), when)
            rep.add("Two exports have identical checksums", differences(out / "fab", Path(folder) / "fab"), "all files")
    rep.add("The committed board is unchanged", ["it changed during the export"] if sha(pcb) != digest else [], digest[:16])
    lines = ["# Fabrication package", "", f"Board sha256 `{digest}`.", "", "| Check | Result | Detail |", "|---|---|---|",
             *(f"| {n} | {'PASS' if ok else '**FAIL**'} | {d.replace('|', '/').replace(chr(10), ' ')} |" for n, ok, d in rep.rows), "",
             f"[PREVIEW.md](PREVIEW.md) lists the {len(turned)} parts that must not be turned, with the place of pin 1. The angles follow",
             "tools/jlc_angles.py, a rule read from JLCPCB's preview of two trial boards. Only the preview of this very package proves them.", ""]
    (out / "REPORT.md").write_text("\n".join(lines))
    if rep.failed:
        (out / "HOLD.txt").write_text("Do not order. Failed checks:\n" + "".join(f"- {n}\n" for n in rep.failed))
    return rep


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("destination", type=Path)
    cli.add_argument("--once", action="store_true", help="skip the second export. The result is then a failure")
    args = cli.parse_args()
    one_thread.use()
    rep = build(args.destination, args.once)
    for name, ok, detail in rep.rows:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    print(f"{len(rep.failed)} of {len(rep.rows)} checks failed")
    return bool(rep.failed)


if __name__ == "__main__":
    sys.exit(main())
