"""Land audit of the eight HDMI clamps ED20 to ED27, in mm, on either face and at any rotation.

Tech Public TPESD0P2RF-02LS p4: two 0.30 x 0.25 lands at a 0.40 pitch. Spacing to other bodies is judged by the
spacing section of board.critical.
"""
from math import dist
from pathlib import Path
import csv
import sys

from rea_hardware import kicad, routing


def audit(pcb):
    board = routing.load(pcb)
    fps = {f.ref: f for f in kicad.load_board(pcb).footprints}
    rows, lanes = [], set()
    for ref in (f"ED{i}" for i in range(20, 28)):
        fields, pads = fps[ref].fields, sorted((p for p in board.pads if p.ref == ref), key=lambda p: p.num)
        if (fields.get("LCSC Part") or fields.get("LCSC")) != "C970028" or [p.num for p in pads] != ["1", "2"]:
            raise ValueError(f"Unexpected part or pads at {ref}")
        a, b = pads
        if not a.net.startswith("HTX") or b.net != "GND":
            raise ValueError(f"Wrong net at {ref}")
        for p in pads:
            if p.shape != "rect" or p.kind != "smd" or abs(p.w - .30) > 1e-6 or abs(p.h - .25) > 1e-6:
                raise ValueError(f"Land mismatch at {ref}.{p.num}")
        pitch = dist((a.x, a.y), (b.x, b.y))
        if abs(pitch - .40) > 1e-6:
            raise ValueError(f"Pitch {pitch:g} at {ref}")
        lanes.add(a.net)
        rows.append([ref, a.net, a.w, a.h, round(pitch, 6)])
    if len(lanes) != 8:
        raise ValueError("Each HDMI net needs its own clamp")
    return rows


if __name__ == "__main__":
    pcb, = Path(sys.argv[1]).glob("*.kicad_pcb")
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["ref", "signal", "pad_width", "pad_length", "pitch"])
    out.writerows(audit(pcb))
