"""Top HDMI clamp land and package envelope audit for Tau, in mm.

Tech Public TPESD0P2RF-02LS p4 and SK hynix H9HCNNN8KUMLHR-NME
200-ball package outline. Centered packages, no placement offset.
"""
from pathlib import Path
import csv
import sys

from shapely.geometry import box
from rea_hardware import kicad, routing

pcb, = Path(sys.argv[1]).glob("*.kicad_pcb")
board = routing.load(pcb)
fps = {f.ref: f for f in kicad.load_board(pcb).footprints}
ram = fps["UD1"]
if ram.rot != -90 or ram.fields.get("LCSC") != "C2912103":
    raise ValueError("Check memory assignment and rotation")
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["ref","signal","pad_width","pad_length","gap","pitch","outer","nominal_gap","max_body_gap"])
for i in range(20,28):
    ref = f"ED{i}"
    part = fps[ref]
    pads = sorted((p for p in board.pads if p.ref == ref), key=lambda p:p.num)
    a,b = pads
    if (part.fields.get("LCSC Part") != "C970028" or part.rot != 0 or
            (a.num,b.num) != ("1","2") or not a.net.startswith("HTX") or b.net != "GND"):
        raise ValueError(ref)
    for p,dy in [(a,-.2),(b,.2)]:
        if (p.shape != "rect" or p.rot or p.kind != "smd" or not p.on("F.Cu")
                or max(abs(p.x-part.x), abs(p.y-part.y-dy), abs(p.w-.30), abs(p.h-.25)) > 1e-6):
            raise ValueError(f"Land mismatch at {ref}.{p.num}")
    def distance(extra):
        return round(box(ram.x-5-extra, ram.y-7.5-extra, ram.x+5+extra, ram.y+7.5+extra).distance(
            box(part.x-.15-extra/2, part.y-.30-extra/2, part.x+.15+extra/2, part.y+.30+extra/2)),6)
    pitch = round(b.y-a.y,6)
    out.writerow([ref,a.net,a.w,a.h,round(pitch-a.h,6),pitch,round(pitch+a.h,6),distance(0),distance(.05)])
