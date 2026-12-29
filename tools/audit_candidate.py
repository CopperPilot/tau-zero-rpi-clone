"""Screen an engineering package with KiCad 10 and cached EasyEDA geometry.

Run with system Python, passing the review fab directory. Output is CSV.
A geometry match cannot validate a manufacturer's pinout.
"""
import csv
import math
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

import jlc_angles
import pcbnew as k


def centers(fp):
    points = {}
    for pad in fp.Pads():
        name = pad.GetNumber()
        if name:
            xy = k.ToMM(pad.GetPosition() - fp.GetPosition())
            points.setdefault(name, []).append(complex(*xy))
    return points


def compare(actual, library, angle):
    if not library or library.keys() != actual.keys():
        return "numbering", "", ""
    if any(len(actual[n]) != 1 or len(library[n]) != 1 for n in actual):
        return "repeated", "", ""
    def error(deg):
        a = math.radians(deg)
        rot = complex(math.cos(a), -math.sin(a))
        return max(abs(actual[n][0] - rot * library[n][0]) for n in actual)
    angles = [0, 90, 180, 270]
    best = min(angles, key=error)
    delta = error(angle)
    return ("review" if delta > .025 + 1e-12 else "aligned"), best, round(delta, 5)


def main():
    hw = Path(__file__).resolve().parents[1] / "hardware"
    fab = Path(sys.argv[1])
    cache = Path.home() / ".cache/rea-hardware/easyeda"
    pcb = hw / "tau-zero-rpi-clone.kicad_pcb"
    board = k.LoadBoard(str(pcb))
    with tempfile.TemporaryDirectory() as tmp:
        xml = Path(tmp) / "net.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", xml, pcb.with_suffix(".kicad_sch")], check=True, stdout=sys.stderr)
        root = ET.parse(xml)
    parts = {p.get("ref"): p for p in root.findall("./components/comp")}
    nets = {(p.get("ref"), p.get("pin")): net.get("name")
            for net in root.findall("./nets/net") for p in net.findall("node")}
    cpl, = fab.glob("*cpl.csv")
    bom, = fab.glob("*bom.csv")
    with cpl.open() as stream:
        rows = list(csv.DictReader(stream))
    angles = {r["Designator"]: jlc_angles.drawing_angle(float(r["Rotation"]), r["Layer"]) for r in rows}
    if len(angles) != len(rows):
        raise ValueError("Duplicate placement")
    sides = {r["Designator"]: r["Layer"] for r in rows}
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["ref", "code", "numbered_pads", "net_or_identity_differences", "cpl_deg",
                     "library_screen", "best_deg", "max_error_mm"])
    seen = set()
    failures = []
    for row in csv.DictReader(bom.open()):
        code = row["LCSC Part #"]
        files = list((cache / code / "lib.pretty").glob("*.kicad_mod"))
        template = centers(k.FootprintLoad(str(files[0].parent), files[0].stem)) if len(files) == 1 else None
        for ref in row["Designator"].split(","):
            if ref in seen:
                raise ValueError(ref)
            seen.add(ref)
            fp = board.FindFootprintByReference(ref)
            mismatches = [p.GetNumber() for p in fp.Pads() if p.GetNumber()
                          and nets.get((ref, p.GetNumber()), "") != p.GetNetname().replace("{slash}", "/")]
            if sides[ref] != ("Bottom" if fp.IsFlipped() else "Top"):
                mismatches.append("side")
            codes = {field.text for field in parts[ref].findall("./fields/field")
                     if field.get("name") in ("LCSC", "LCSC Part")}
            if codes != {code}:
                mismatches.append("code")
            if parts[ref].findtext("footprint") != fp.GetFPIDAsString():
                mismatches.append("footprint")
            # KiCad flips local Y before rotating into board coordinates.
            lib = template
            if lib and fp.IsFlipped():
                lib = {n: [z.conjugate() for z in pts] for n, pts in lib.items()}
            result = compare(centers(fp), lib, angles[ref]) if lib else ("missing", "", "")
            if mismatches or (lib and result[1] != angles[ref] % 360):
                failures.append(ref)
            writer.writerow([ref, code, sum(bool(p.GetNumber()) for p in fp.Pads()), " ".join(mismatches), angles[ref], *result])
    if failures:
        raise SystemExit(f"Identity, net or rotation discrepancies {failures}")
    if seen != set(angles) or seen != set(parts) - {"TP1"}:
        raise ValueError("Placement coverage changed")


if __name__ == "__main__":
    main()
