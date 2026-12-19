"""Apply a placement table: python3 tools/rescope/place.py tools/rescope/placement.json

Each entry: "REF": [x_mm, y_mm, rotation_deg, "top"|"bottom"]. Parts not listed stay where they are.
"""
import json
import sys

import pcbnew

PCB = "hardware/tau-zero-rpi-clone.kicad_pcb"


def main(table):
    moves = json.load(open(table))
    b = pcbnew.LoadBoard(PCB)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    for ref, spec in moves.items():
        if ref.startswith("_"):
            continue
        x, y, rot, side = spec
        f = fps[ref]
        want_bottom = side == "bottom"
        if f.IsFlipped() != want_bottom:
            f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        f.SetOrientationDegrees(rot)
        f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
    pcbnew.SaveBoard(PCB, b)
    print("placed", len([k for k in moves if not k.startswith("_")]))


if __name__ == "__main__":
    main(sys.argv[1])
