"""Does every file of the board give the ordered thickness and build?  python tools/rescope/board_mm.py [BOARD] [--zip GERBERS.zip] (--quote FILE.json --quote FILE.json | --files)

Owner decision 3 of 30 Dec (docs/BRIEF.md): the board file, fab files, impedance table, JLC preview and quote all say 1.0 mm. The wanted values are
read from rea/spec.yaml, fab. --zip is the archive for JLCPCB (tools/review_package.py): its job file and its impedance table are read. --quote is
the record of a page of JLCPCB, with the names of the page: {"options": {"PCB Thickness": "1.0mm", "Layer Stackup": "JLC06101H-1080B"}}. Give one
for the quote and one for the preview: with fewer it fails, unless --files says that JLCPCB has not seen the board yet. What cannot be read fails.
The archive in fab/ is the default. Exit 0 only when no row fails."""
import argparse
import json
from pathlib import Path
import re
import sys
import zipfile

import yaml

from rea_hardware import sexpr as sx

ROOT = Path(__file__).resolve().parents[2]
SLUG = "tau-zero-rpi-clone"
TOLERANCE = .1      # JLCPCB, multilayer boards of 1.0 mm and more: +/-10 %


def wanted(root=ROOT):
    fab = yaml.safe_load((root / "rea/spec.yaml").read_text())["fab"]
    return fab["thickness_mm"], fab["stackup"].split(",")[0]


def board_rows(path, mm):
    root = sx.load(path)
    said = sx.num(sx.child(sx.child(root, "general"), "thickness"))
    yield "Board file, thickness", said == mm, f"{said:g} mm"
    layers = [(layer[1], sx.num(sx.child(layer, "thickness"))) for layer in sx.children(sx.child(sx.child(root, "setup"), "stackup"), "layer")
              if sx.child(layer, "thickness") and not layer[1].endswith(".Mask")]
    total = sum(t for _, t in layers)
    yield "Board file, sum of the stack without mask", abs(total - mm) <= TOLERANCE * mm, f"{total:.4f} mm in {len(layers)} layers"


def zip_rows(path, mm, build):
    with zipfile.ZipFile(path) as z:
        jobs = [n for n in z.namelist() if n.endswith(".gbrjob")]
        said = [json.loads(z.read(n))["GeneralSpecs"]["BoardThickness"] for n in jobs]
        yield "Fab files, Gerber job", said == [mm], ", ".join(f"{s:g} mm" for s in said) or "no job file"
        table = z.read("impedance-table.txt").decode() if "impedance-table.txt" in z.namelist() else ""
    name = re.search(r"^Stackup: ([\w-]+),", table, re.M)
    yield "Impedance table, build", bool(name) and name[1] == build, name[1] if name else "no table in the archive"
    stack = table.partition("Stack in the board file")[2].partition("\n\n")[0]
    total = sum(float(n) for line in stack.splitlines()[1:] for n in re.findall(r"\) ([\d.]+)|/ ([\d.]+),", line) for n in n if n)
    yield "Impedance table, sum of the stack", abs(total - mm) <= TOLERANCE * mm, f"{total:.4f} mm"


def quote_rows(path, mm, build):
    options = json.loads(Path(path).read_text())["options"]
    said = options.get("PCB Thickness", "not given")
    number = re.fullmatch(r"([\d.]+) ?mm", said)
    yield f"JLCPCB, {Path(path).name}, thickness", bool(number) and float(number[1]) == mm, said
    yield f"JLCPCB, {Path(path).name}, build", options.get("Layer Stackup") == build, options.get("Layer Stackup", "not given")


def rows(board, archive, quotes, root=ROOT):
    mm, build = wanted(root)
    yield "rea/spec.yaml, name of the build", f"{mm:.1f} mm" in yaml.safe_load((root / "rea/spec.yaml").read_text())["fab"]["stackup"], f"{build}, {mm:g} mm"
    for name, make in [("Board file", lambda: board_rows(board, mm)), ("Fab files", lambda: zip_rows(archive, mm, build)),
                       *((f"JLCPCB, {q}", lambda q=q: quote_rows(q, mm, build)) for q in quotes)]:
        try:
            yield from list(make())
        except Exception as exc:  # noqa: BLE001 - what cannot be read is a failed row
            yield name, False, f"not readable, {type(exc).__name__}: {exc}"


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("board", type=Path, nargs="?", default=ROOT / f"hardware/{SLUG}.kicad_pcb")
    cli.add_argument("--zip", type=Path, default=ROOT / f"fab/{SLUG}-gerbers.zip")
    cli.add_argument("--quote", type=Path, action="append", default=[])
    cli.add_argument("--files", action="store_true", help="before the upload: our own files only")
    args = cli.parse_args()
    found = list(rows(args.board, args.zip, args.quote))
    if not args.files:
        found.append(("Records of JLCPCB, preview and quote", len(set(args.quote)) >= 2, f"{len(set(args.quote))} given, 2 needed"))
    for name, ok, said in found:
        print(f"{'ok  ' if ok else 'FAIL'}  {name}: {said}")
    bad = [name for name, ok, _ in found if not ok]
    print(f"FAIL {len(bad)}: {'; '.join(bad)}" if bad else "PASS")
    if args.files:
        print("Preview and quote of JLCPCB are not checked here")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
