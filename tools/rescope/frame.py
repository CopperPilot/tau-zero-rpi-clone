"""Pin-relative geometry for the layout checks, so they follow a part to any place, rotation or face.

Local coordinates are millimetres in the library frame of a footprint: front face, no rotation, Y down.
"""
from functools import cache
from math import cos, radians, sin
from pathlib import Path

import yaml

from rea_hardware import kicad

ROOT = Path(__file__).resolve().parents[2]
SPEC = ROOT / "rea/spec.yaml"
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
COPPER = ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")


class Frame:
    def __init__(self, x, y, rot, layer):
        self.x, self.y, self.layer = x, y, layer
        self.flip = -1 if layer == "B.Cu" else 1
        self.cos, self.sin = cos(radians(rot)), sin(radians(rot))

    @classmethod
    def of(cls, pcb, ref):
        return cls.part(parts(pcb)[ref])

    @classmethod
    def part(cls, f):
        return cls(f.x, f.y, f.rot, f.layer)

    def board(self, xy):
        u, v = xy[0], xy[1] * self.flip
        return (round(self.x + u * self.cos + v * self.sin, 6), round(self.y - u * self.sin + v * self.cos, 6))

    def local(self, xy):
        dx, dy = xy[0] - self.x, xy[1] - self.y
        return (round(dx * self.cos - dy * self.sin, 6), round((dx * self.sin + dy * self.cos) * self.flip, 6))

    def box(self, window):
        """Board-aligned bounds of a local box. Exact at the orthogonal rotations used here."""
        x, y, u, v = window
        corners = [self.board(c) for c in ((x, y), (u, v))]
        return (*map(min, zip(*corners, strict=True)), *map(max, zip(*corners, strict=True)))


@cache
def _parts(pcb, stamp):
    return {f.ref: f for f in kicad.load_board(pcb).footprints}


def parts(pcb):
    pcb = Path(pcb).resolve()
    return _parts(pcb, pcb.stat().st_mtime_ns)


def layer(nominal, pcb=None):
    """The layer on PCB that has the role ``nominal`` has with the SoC on the front.

    GND is next to the face of the SoC, so its side decides: GND on In1 and In3 under a SoC on the front, the whole order turned over
    under one on the back. ``board.ddr_fill.planes`` in the spec must say the same, and board.ddr_fill then needs the fills on those layers.
    A spec that belongs to the other layout stops here instead of judging the wrong planes.
    """
    pcb = pcb or BOARD
    soc = parts(pcb).get("U1")
    if soc is None:
        raise ValueError(f"No U1 on {Path(pcb).name}, so its plane order is unknown")
    planes = yaml.safe_load(SPEC.read_text())["board"]["ddr_fill"]["planes"]
    ground = {name for name, net in planes.items() if net == "GND"}
    if ground != {"F.Cu": {"In1.Cu", "In3.Cu"}, "B.Cu": {"In4.Cu", "In2.Cu"}}[soc.layer]:
        raise ValueError(f"U1 is on {soc.layer} of {Path(pcb).name}, but the spec has its ground planes on {sorted(ground)}")
    return nominal if soc.layer == "F.Cu" else COPPER[-1 - COPPER.index(nominal)]
