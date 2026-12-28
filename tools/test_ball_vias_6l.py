"""No via in a ball land of U1 or UD1, and JLCPCB's size rule for one if the spec ever allows it. Both faces."""
from dataclasses import replace

import pytest

from rea_hardware import routing
from rescope import ball_vias

RULES, FILLED = ball_vias.spec()
CASES = pytest.mark.parametrize("face", ["F.Cu", "B.Cu"])
PARTS = pytest.mark.parametrize("ref, land", [("U1", .256), ("UD1", .35)])


@pytest.fixture(scope="module")
def loaded():
    return routing.load(ball_vias.BOARD)


def plant(loaded, ref, face, *via):
    """The lands of the repository's board on the given face, without any via but the planted one: offset in x, diameter, drill."""
    pads = [replace(p, layers={face, face.replace("Cu", "Mask"), face.replace("Cu", "Paste")}) for p in loaded.pads if p.ref in ball_vias.BALLS]
    ball = next(p for p in pads if p.ref == ref and p.net == "GND")
    vias = [routing.Via("GND", ball.x + via[0], ball.y, via[1], via[2], uuid="plant")] if via else []
    return replace(loaded, pads=pads, vias=vias, tracks=[]), ball


def faults(board, **change):
    return [f.message for f in ball_vias.check(board, RULES | change, FILLED).findings if f.severity == "error"]


@CASES
@PARTS
def test_a_via_beside_the_land_passes(loaded, face, ref, land):
    board, ball = plant(loaded, ref, face, land / 2 + .075 + .1, .3, .15)
    assert ball.w == pytest.approx(land) and ball.on(face) and not ball.on("B.Cu" if face == "F.Cu" else "F.Cu")
    assert not faults(board)


@CASES
@PARTS
@pytest.mark.parametrize("dx, size, drill, jlc", [
    (0, .30, .15, None),                     # centred. U1's land is too small for it, UD1's is not
    ("edge", .30, .15, "crosses the edge"),
    (0, .45, .20, "larger than the land")])
def test_a_via_in_a_land_fails(loaded, face, ref, land, dx, size, drill, jlc):
    board, _ = plant(loaded, ref, face, land / 2 if dx == "edge" else dx, size, drill)
    now = faults(board)
    assert any("overlap array lands despite disabled" in m for m in now)
    # The size rule stands without the spec's ban.
    allowed = [m for m in faults(board, bga_via_in_pad_pofv=True, bga_min_bore_clearance_mm=0.) if "[JLCPCB" in m]
    if jlc or ref == "U1":
        assert len(allowed) == 1 and (jlc or "larger than the land") in allowed[0]
    else:
        assert not allowed


@CASES
def test_a_land_too_small_for_the_drill_fails(loaded, face):
    board, _ = plant(loaded, "U1", face, 0, .25, .15)
    message, = [m for m in faults(board) if "[JLCPCB" in m]
    assert "land under drill" in message and "larger" not in message


def test_missing_lands_are_no_pass(loaded):
    board, _ = plant(loaded, "U1", "F.Cu")
    assert faults(replace(board, pads=[p for p in board.pads if p.ref == "U1"]))


def test_the_board_itself(loaded):
    assert not faults(loaded)
