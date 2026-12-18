"""Create an isolated KiCad 10 trial. Run with system Python and a new output path."""
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

import pcbnew as k

variant = sys.argv[2] if len(sys.argv) > 2 else "E"
extra = {"M": .035, "N": .025}.get(variant, 0)
recenter = variant in ("L", "M", "N")
if recenter:
    variant = "K"
if variant not in {"E", "led", "F", "G", "H", "I", "J", "K"}:
    raise ValueError("Expected E, led or F through N")
root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1]) / 'hardware'
source = Path(sys.argv[3]) if len(sys.argv)>3 else root
pcb, = (source/"hardware").glob("*.kicad_pcb")
if hashlib.sha256(pcb.read_bytes()).hexdigest() != "ba6390f2de145ff3a421e2e5116a2fa52cd299a67dbeaa59396c703e905f2182":
    raise ValueError("Trial requires D. Extract git archive 48ea282 hardware and provide its parent as argument 3.")
shutil.copytree(source/'hardware', out,ignore=shutil.ignore_patterns("*.lck","*.kicad_prl"))
with (root/'docs/compact-radio/checks/v230/pads.csv').open() as stream:
    codes = {row['ref']: row['code'] for row in csv.DictReader(stream)}

# Samsung section 5-4 and Murata reflow table 2. Gap is pitch minus length.
sizes = {'C15525': (.535, .66), 'C96446': (.825, .95), 'C335103': (.35, .4)}
moves = {'CD2': (0,-.01), 'CC1': (0,-.01), 'CP2': (0,-.01),
         'C16': (0,.015), 'CP5': (.015,0), 'D1': (0,.055)}
if variant == "led":
    moves = {"D1": moves["D1"]}
    sizes = {}
elif variant in {"F","G","H","I","J","K"}:
    moves["C5"] = (0, -.04)
if variant in {"G","H","I","J","K"}:
    moves["CP4"] = (-.035, 0)
if variant in {"H", "I", "J", "K"}:
    delta = json.loads((root / f"docs/compact-radio/checks/v232/{variant}-moves.json").read_text())
    if moves.keys() & delta.keys():
        raise ValueError("Trial offsets must be relative to G")
    moves.update(delta)
board, = out.glob('*.kicad_pcb')
b = k.LoadBoard(str(board))
lib = out/'lcsc.pretty'
updated = {}
for fp in b.GetFootprints():
    ref = fp.GetReference()
    code = codes.get(ref)
    if ref in moves:
        fp.Move(k.VECTOR2I(*[k.FromMM(x) for x in moves[ref]]))
    if code not in sizes:
        continue
    old = str(fp.GetFPID().GetLibItemName())
    name = old + '_' + code
    updated[ref] = (old, name)
    fp.SetFPID(k.LIB_ID('lcsc', name))
    w,h = sizes[code]
    for p in list(fp.Pads()):
        if not p.GetNumber():
            fp.Remove(p)
            continue
        p.SetSize(k.VECTOR2I(k.FromMM(w), k.FromMM(h)))
        layers = p.GetLayerSet()
        layers.AddLayer(k.F_Paste)
        p.SetLayerSet(layers)
    data = (lib/(old+'.kicad_mod')).read_text().replace('"' + old + '"', '"' + name + '"', 1)
    data = re.sub(r'\n\t\(pad "" .*?\n\t\)', '', data, flags=re.S)
    data = re.sub(r'(\(pad "[12]" smd roundrect\s+\(at [^)]+\)\s+)\(size [^)]+\)',
                  rf'\g<1>(size {w} {h})', data)
    data = data.replace('(layers "F.Cu" "F.Mask")','(layers "F.Cu" "F.Mask" "F.Paste")')
    (lib/(name+'.kicad_mod')).write_text(data)
assert len(updated) == (0 if variant == "led" else 25)
for path in out.glob('*.kicad_sch'):
    lines = path.read_text().splitlines(keepends=True)
    ref = None
    for i,line in enumerate(lines):
        match = re.search(r'\(property "Reference" "([^"]+)"', line)
        if match:
            ref = match[1]
        if ref in updated and '(property "Footprint"' in line:
            lines[i] = line.replace(*updated[ref])
            ref = None
    path.write_text(''.join(lines))
if recenter:
    for i in (20,21,22,23,25,26,27):
        pad = b.FindFootprintByReference(f"ED{i}").FindPadByNumber("2")
        via, = [v for v in b.GetTracks() if isinstance(v, k.PCB_VIA)
                and (v.GetPosition()-pad.GetPosition()).EuclideanNorm() < k.FromMM(.08)]
        if via.GetNetname() != "GND" or via.GetDrillValue() != k.FromMM(.1):
            raise ValueError(f"Unexpected stitch for ED{i}")
        via.SetPosition(pad.GetPosition())
        if extra:
            move = k.VECTOR2I(0, -k.FromMM(extra))
            b.FindFootprintByReference(f"ED{i}").Move(move)
            if extra == .035:
                via.Move(move)
k.SaveBoard(str(board), b)
