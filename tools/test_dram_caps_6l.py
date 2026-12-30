"""Every supply ball of the DRAM, and every VCC-DRAM ball of the SoC, has a capacitor near it, on all sides."""
from types import SimpleNamespace

import pytest
from shapely import box

from rea_hardware.routing import Pad, Via
from rescope import dram_caps as dc

LAYERS = ["F.Cu", "B.Cu"]


def pad(ref, num, net, x, y):
    return Pad(ref, num, net, x, y, .3, .3, 0, "rect", "smd", ["F.Cu" if ref in ("U1", "UD1") else "B.Cu"])


def board(right=True, via=.4):
    """Balls of UD1 at x = 0 and 8, one of U1 at -20, and a capacitor beside each."""
    pads, vias = [pad("UD1", "A1", dc.RAIL, 0, 0), pad("UD1", "R9", dc.RAIL, 8, 0), pad("UD1", "B1", "GND", 0, 1), pad("U1", "L9", dc.RAIL, -20, 0)], []
    for ref, x in [("CD1", 1), ("CD2", -19)] + [("CD3", 9)] * right:
        pads += [pad(ref, "1", dc.RAIL, x, 0), pad(ref, "2", "GND", x, 1)]
        vias += [Via("GND", x, 1 + via, .35, .15)]
    return SimpleNamespace(pads=pads, tracks=[], vias=vias, copper=LAYERS, span=lambda v: LAYERS)


FILLS = [("B.Cu", "GND", box(-30, .5, 30, 4), "")]
VALUES = {"CD1": .1, "CD2": .1, "CD3": .1}


def problems(b, values=VALUES, fills=FILLS):
    return dc.check(b, fills, values)[1]


def test_a_capacitor_on_each_side_passes():
    rows, bad = dc.check(board(), FILLS, VALUES)
    assert not bad and {r["ball"]: (r["cap"], r["mm"]) for r in rows} == {"UD1.A1": ("CD1", 1.), "UD1.R9": ("CD3", 1.), "U1.L9": ("CD2", 1.)}


def test_capacitors_on_one_side_only_fail():
    bad = problems(board(right=False))
    assert len(bad) == 1 and "UD1.R9" in bad[0] and "7.00 mm" in bad[0]


@pytest.mark.parametrize("values", [VALUES | {"CD3": .01}, {"CD1": .1, "CD2": .1}])
def test_a_smaller_part_or_one_without_a_value_does_not_count(values):
    assert any("UD1.R9" in p for p in problems(board(), values))


def test_a_capacitor_without_a_near_ground_via_does_not_count():
    assert not problems(board(via=1.))
    assert len(problems(board(via=1.05))) == 3


def test_the_limit_itself_and_no_ball_at_all():
    b = board()
    b.pads = [p for p in b.pads if p.ref != "UD1"]
    assert any("UD1" in p and "no ball" in p for p in problems(b))
    far = board(right=False)
    far.pads = [pad("UD1", "R9", dc.RAIL, 1 + dc.MAX_MM + d, 0) if p.num == "R9" else p for p in far.pads for d in [.01]]
    assert any("UD1.R9" in p for p in problems(far))
    far.pads = [pad("UD1", "R9", dc.RAIL, 1 + dc.MAX_MM, 0) if p.num == "R9" else p for p in far.pads]
    assert not problems(far)


def test_the_balls_of_this_board():
    """18 VDD and VDDQ balls of the 96-ball DDR3 part, five VCC-DRAM balls of the H616."""
    from rea_hardware import routing
    balls = dc.balls(routing.load(next((dc.ROOT / "hardware").glob("*.kicad_pcb"))))
    assert sum(b.ref == "UD1" for b in balls) == 18 and {b.num for b in balls if b.ref == "U1"} == {"L9", "L10", "L11", "L12", "L13"}


def test_every_ball_of_the_layout():
    from rea_hardware import decap, routing
    pcb = next((dc.ROOT / "hardware").glob("*.kicad_pcb"))
    values = {ref: decap.microfarads(text) for ref, text in decap.values(pcb).items()}
    _, bad = dc.check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb), values)
    assert not bad, bad
