"""Keep loose board-level pin 1 indicators on the right face after placement changes."""
import json
import math
from pathlib import Path

from rea_hardware import kicad, sexpr as sx

ROOT = Path(__file__).resolve().parents[1]


def test_board_level_pin_one_marks():
    path = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
    fp = {f.ref: f for f in kicad.load_board(path).footprints}
    manifest = json.loads((ROOT / "rea/orientation-6l.json").read_text())
    marks = [o for o in sx.children(sx.load(path), "gr_circle")
             if sx.value(sx.child(o, "layer")) in {"F.SilkS", "B.SilkS"}]
    by_id = {sx.value(sx.child(o, "uuid")): o for o in marks}
    assert len(marks) == len(by_id) == len(manifest) == len({p["ref"] for p in manifest})
    assert len(marks) >= 20
    assert {p["uuid"] for p in manifest} == set(by_id)
    for row in manifest:
        dot = by_id[row["uuid"]]
        ref, number = row["ref"].split(".")
        assert number in {"1", "A1"}
        part = fp[ref]
        layer = row["layer"]
        assert part.layer == layer + ".Cu", ref
        assert sx.value(sx.child(dot, "layer")) == layer + ".SilkS", ref
        xy, end = [[sx.num(sx.child(dot, key), i) for i in (1, 2)] for key in ("center", "end")]
        width = sx.num(sx.child(sx.child(dot, "stroke"), "width"))
        assert width >= 0.15 and math.dist(xy, end) <= width / 2 + 1e-6, ref
        pin = part.pad_xy[number]
        assert math.dist(pin, row["pad"]) < 0.001 and math.dist(xy, row["xy"]) < 0.001, ref
        assert math.dist(xy, pin) < 1.6, ref
        assert all(math.dist(xy, pin) + 0.02 < math.dist(xy, v)
                   for k, v in part.pad_xy.items() if k != number), ref
