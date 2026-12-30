"""Figures under waivers 19 and 20: tools/rescope/u8_loop.py."""
import math
from types import SimpleNamespace

import pytest
from shapely import box

from rescope import u8_loop

STACK = [("F.Cu", .035, True), ("dielectric 1", .0764, False), ("In1.Cu", .0152, True), ("dielectric 2", .3, False), ("In2.Cu", .0152, True),
         ("dielectric 3", .0918, False), ("In3.Cu", .0152, True), ("dielectric 4", .3, False), ("In4.Cu", .0152, True), ("dielectric 5", .0764, False), ("B.Cu", .035, True)]


def microstrip(depth, width):
    """nH/mm of a strip in air over a plane, Hammerstad, width at least the depth."""
    u = width / depth
    return 376.73 / (u + 1.393 + .667 * math.log(u + 1.444)) / 299.792


def strip(depth, length, middle=None):
    """A 0.8 mm strip, joined at its far end to the plane under it. middle: floating copper of another net between them."""
    window = (0, 0, 4.4, 3.2)
    layers = [(0., {"S": box(1, 1.2, 1 + length, 2)})] + ([(.0764, {"other": middle})] if middle else []) + [(depth, {"S": box(*window)})]
    vias = [(.95 + length, 1.3 + .2 * i, .2, "S") for i in range(4)]
    land = box(1, 1.2, 1.1, 2)
    return u8_loop.loop(layers, vias, window, [[("S", land, 0)], [("S", land, len(layers) - 1)]], .1)


@pytest.mark.parametrize("depth", [.0764, .3916])
def test_strip_over_a_plane_as_the_microstrip_formula(depth):
    assert strip(depth, 2.4) - strip(depth, 1.4) == pytest.approx(microstrip(depth, .8), rel=.05)


def test_copper_of_another_net_shields_only_when_it_is_there():
    bare, covered = strip(.3916, 2), strip(.3916, 2, box(.2, .2, 4.2, 3))
    assert strip(.0764, 2) < covered < .8 * bare


def test_open_loop_is_no_number():
    with pytest.raises(ValueError, match="open"):
        u8_loop.loop([(0., {"S": box(0, 0, 1, 1)}), (.1, {"S": box(0, 0, 1, 1)})], [], (0, 0, 1, 1), [[("S", box(0, 0, .3, .3), 0)], [("S", box(0, 0, .3, .3), 1)]], .1)


def test_the_layers_under_the_face_of_u8():
    assert [(n, round(z, 4)) for n, z in u8_loop.depths(STACK, "B.Cu")] == [("B.Cu", 0), ("In4.Cu", .0764), ("In3.Cu", .3916)]
    assert [n for n, _ in u8_loop.depths(STACK, "F.Cu")] == ["F.Cu", "In1.Cu", "In2.Cu"]


def test_a_moved_capacitor_takes_its_own_ground_via_along(monkeypatch):
    """TI's capacitor stands beside its via at any distance from the chip. A via of another part or net stays."""
    pad = lambda ref, num, net, x, y: SimpleNamespace(ref=ref, num=num, net=net, x=x, y=y, on=lambda layer: layer == "B.Cu", geom=lambda: box(x - .4, y - .4, x + .4, y + .4))  # noqa: E731
    via = lambda x, y, net: SimpleNamespace(x=x, y=y, drill=.2, net=net)  # noqa: E731
    pads = [pad("U8", "8", "GND", 0, 0), pad("U8", "6", "+5V1", 1, .2), pad("C46", "1", "+5V1", 3, .2), pad("C46", "2", "GND", 3, -1.35)]
    board = SimpleNamespace(pads=pads, copper=["F.Cu", "B.Cu"], vias=[via(3.8, -1.25, "GND"), via(1.15, -.7, "GND"), via(3.7, -.8, "+5V1")])
    monkeypatch.setattr(u8_loop.bulk_place, "copper", lambda *_: {})
    monkeypatch.setattr(u8_loop, "loop", lambda layers, vias, *_: [(round(x, 3), y, net) for x, y, _, net in vias])
    assert u8_loop.measure(board, [], STACK, "C46", .15, .6) == [(3.2, -1.25, "GND"), (1.15, -.7, "GND"), (3.7, -.8, "+5V1")]
