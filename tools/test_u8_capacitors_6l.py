"""Condition of the two U8 waivers: 0.8 mm copper from C45 and C46 to U8, and a ground via of their own at pin 8 and at each capacitor."""
import json
from types import SimpleNamespace

import pytest
from shapely import box
from shapely.affinity import rotate, scale

from rea_hardware.routing import Pad, Track, Via
from rescope import bulk_place, limits
from rescope import u8_capacitors as u8

LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
SPOTS = {"U8.8": (.45, .1), "C45.2": (-3.6, -.8), "C46.2": (3.6, -.8)}


def board(face="B.Cu", cap_face=None, vias=None, tracks=(), net8="GND", turn=0, mirror=False):
    """U8 as on both layouts, seen in its own frame: pins 6 to 10 at y = 0.75, a capacitor on either side."""
    def pad(ref, num, net, x, y, w, h, on=face):
        g = place([box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)], turn, mirror)[0]
        x0, y0, x1, y1 = g.bounds
        return Pad(ref, num, net, g.centroid.x, g.centroid.y, x1 - x0, y1 - y0, 0, "rect", "smd", [on])
    pads = [pad("U8", "10", "+5V", -1, .75, .25, .9), pad("U8", "9", "Net-(U8-L1)", -.5, .75, .25, .9), pad("U8", "8", net8, 0, .55, .25, 1.3),
            pad("U8", "7", "Net-(U8-L2)", .5, .75, .25, .9), pad("U8", "6", "+5V1", 1, .75, .25, .9),
            pad("C45", "1", "+5V", -2.97, .75, .95, .9, cap_face or face), pad("C45", "2", "GND", -2.97, -.8, .95, .9, cap_face or face),
            pad("C46", "1", "+5V1", 2.97, .75, .95, .9, cap_face or face), pad("C46", "2", "GND", 2.97, -.8, .95, .9, cap_face or face)]
    spots = SPOTS.values() if vias is None else vias
    at = [place([box(x - .1, y - .1, x + .1, y + .1)], turn, mirror)[0].centroid for x, y in spots]
    return SimpleNamespace(pads=pads, tracks=list(tracks), vias=[Via("GND", p.x, p.y, .4, .2) for p in at], copper=LAYERS, span=lambda v: LAYERS)


def place(shapes, turn=0, mirror=False):
    out = [rotate(g, turn, origin=(0, 0)) for g in shapes]
    return [scale(g, -1, 1, origin=(0, 0)) for g in out] if mirror else out


def fills(face="B.Cu", left=((-3.4, .3, -.875, 1.2),), right=((.875, .3, 3.4, 1.2),), ground=((-4, -1.3, 4, -.35), (-.3, -.4, .8, .4)), plane="In1.Cu", **how):
    rows = [("+5V", face, left), ("+5V1", face, right), ("GND", face, ground), ("GND", plane, ((-10, -10, 10, 10),))]
    return [(layer, net, g, "") for net, layer, boxes in rows for g in place([box(*b) for b in boxes], **how)]


def problems(b=None, f=None):
    return u8.check(b or board(), f or fills())[1]


@pytest.mark.parametrize("face", ["F.Cu", "B.Cu"])
@pytest.mark.parametrize("turn, mirror", [(0, False), (90, False), (180, False), (270, True)])
def test_a_wide_pour_with_its_vias_passes_on_either_face(face, turn, mirror):
    rows, bad = u8.check(board(face, turn=turn, mirror=mirror), fills(face, turn=turn, mirror=mirror))
    assert not bad and rows["C45"]["face"] == face and rows["C45"]["width_mm"] >= .8


def test_the_numbers_are_the_owners_and_the_projects():
    clamps = json.loads((limits.ROOT / "rea/clamps-6l.json").read_text())
    assert u8.WIDTH_MM == .8 and u8.MAX_VIA_MM == clamps["max_return_mm"] == bulk_place.MAX_VIA_MM == 1.0
    assert "at least 0.8 mm wide" in (limits.ROOT / "docs/BRIEF.md").read_text()


@pytest.mark.parametrize("width, ok", [(.8, True), (.78, False), (.25, False)])
def test_the_width_counts_on_each_side(width, ok):
    y0, y1 = .75 - width / 2, .75 + width / 2
    assert (not problems(f=fills(left=((-3, y0, -.9, y1),)))) is ok
    bad = problems(f=fills(right=((.9, y0, 3, y1),)))
    assert (not bad) is ok and all("C46.1 to U8.6" in b for b in bad)


def test_a_track_alone_counts_with_its_own_width():
    for width, ok in ((.8, True), (.3, False)):
        track = Track("+5V", "B.Cu", width, (-2.97, .75), (-1, .75))
        assert (not problems(board(tracks=[track]), fills(left=()))) is ok


def test_a_neck_in_the_middle_fails():
    assert "C45.1 to U8.10" in problems(f=fills(left=((-3.4, .3, -2, 1.2), (-2, .6, -1.8, .9), (-1.8, .3, -.875, 1.2))))[0]


def test_thermal_spokes_at_the_capacitor_fail():
    """The pour stops 0.2 mm before the land and is joined by a 0.3 mm spoke."""
    assert problems(f=fills(left=((-2.29, .3, -.875, 1.2), (-2.6, .6, -2.2, .9))))


def test_wide_copper_has_to_reach_the_pad_and_not_only_its_corner():
    assert problems(f=fills(left=((-3.4, .3, -1.3, 1.2), (-1.4, .6, -1, .9))))      # 0.175 mm before the pad, then 0.3 mm wide
    assert problems(f=fills(left=((-3.4, 1.1, -.875, 2.),)))                         # meets it on 0.1 mm


def test_copper_of_another_net_or_layer_does_not_count():
    thin = ((-3, .6, -.9, .9),)
    for other in (("B.Cu", "+5V1"), ("In1.Cu", "+5V"), ("F.Cu", "+5V")):
        assert problems(f=fills(left=thin) + [(*other, box(-3.4, .3, -.875, 1.2), "")])


def test_a_wide_way_around_does_not_count():
    way = ((-3.4, .3, -2.5, 4), (-3.4, 3.1, -.6, 4), (-1.5, .3, -.7, 4))
    assert problems(f=fills(left=way))


def test_a_capacitor_on_the_other_face_fails():
    assert "not on B.Cu" in problems(board(cap_face="F.Cu"))[0]


@pytest.mark.parametrize("pin", SPOTS)
def test_each_land_needs_its_via(pin):
    bad = problems(board(vias=[p for k, p in SPOTS.items() if k != pin]))
    assert len(bad) == 1 and f"at {pin}," in bad[0]


def test_a_via_too_far_away_fails():
    assert not problems(board(vias=[(.45, .1), (-3.92, -.8), (3.6, -.8)]))
    assert "at C45.2," in problems(board(vias=[(.45, .1), (-3.99, -.8), (3.6, -.8)]))[0]


def test_a_via_that_is_not_joined_to_the_land_fails():
    apart = ((-4, -1.3, 4, -.35), (.3, -.1, .8, .3))      # the copper around the via at pin 8 is an island
    assert "at U8.8," in problems(f=fills(ground=apart))[0]
    bad = problems(f=fills(plane="F.Cu"))                 # no GND pour inside the board
    assert len(bad) == 3


@pytest.mark.parametrize("width, ok", [(.04, False), (.2, False), (.24, False), (.25, True), (.5, True)])
def test_the_joint_from_land_to_via_needs_the_width_of_the_net_class(width, ok):
    """C45.2 (3.445 to 2.495 mm left) has a via 0.85 mm below its centre, on a pour that only a strip joins to the land."""
    vias = [(.45, .1), (-2.97, -1.65), (3.6, -.8)]
    pour = ((-3.4, -2, -2.5, -1.45), (-2.97 - width / 2, -1.5, -2.97 + width / 2, -1.2), (2.4, -1.3, 4, -.35), (-.3, -.4, .8, .4))
    bad = problems(board(vias=vias), fills(ground=pour))
    assert (not bad) is ok and all("at C45.2," in b and "0.25 mm wide" in b for b in bad)


def test_a_track_to_the_via_counts_with_its_own_width():
    for width, ok in ((.25, True), (.1, False)):
        track = Track("GND", "B.Cu", width, (-2.97, -.8), (-2.97, -1.65))
        b = board(vias=[(.45, .1), (-2.97, -1.65), (3.6, -.8)], tracks=[track])
        assert (not problems(b, fills(ground=((2.4, -1.3, 4, -.35), (-.3, -.4, .8, .4))))) is ok


def test_two_thin_strips_are_not_one_wide_one():
    pour = ((-3.4, -2, -2.5, -1.45), (-3.3, -1.5, -3.15, -1.2), (-2.8, -1.5, -2.65, -1.2), (2.4, -1.3, 4, -.35), (-.3, -.4, .8, .4))
    assert problems(board(vias=[(.45, .1), (-2.97, -1.65), (3.6, -.8)]), fills(ground=pour))


def test_the_joint_width_is_the_ground_net_class():
    settings = json.loads((limits.ROOT / "hardware/tau-zero-rpi-clone.kicad_pro").read_text())["net_settings"]
    name, = {p["netclass"] for p in settings["netclass_patterns"] if p["pattern"] == "GND"}
    assert u8.JOINT_MM == next(c["track_width"] for c in settings["classes"] if c["name"] == name) == .25


def test_one_via_for_two_lands_fails():
    """Capacitors turned so that both ground lands are near one via."""
    b = board(vias=[(0, -.6), (.45, .1)])
    b.pads = [p if f"{p.ref}.{p.num}" not in ("C45.2", "C46.2") else Pad(p.ref, p.num, "GND", -.6 if p.ref == "C45" else .6, -.8, .5, .5, 0, "rect", "smd", ["B.Cu"]) for p in b.pads]
    assert any("share a via" in x for x in problems(b))


@pytest.mark.parametrize("change", ["net", "gone"])
def test_a_board_without_these_parts_or_nets_is_no_pass(change):
    b = board(net8="Net-(U8-L1)") if change == "net" else board()
    if change == "gone":
        b.pads = [p for p in b.pads if p.ref != "C46"]
    assert "not on the board" in problems(b)[0]
