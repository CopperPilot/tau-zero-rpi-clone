"""Bulk capacitors of the SoC: a short way in copper to a ball, longer to the inductor, their own GND via, and enough of them."""
import json
from types import SimpleNamespace

import pytest
from shapely import box

from rea_hardware.gates.mlcc import Characterization
from rea_hardware.routing import Pad, Track, Via
from rescope import bulk_place as bp

NET, LAYERS = "+0V9_VDD_CPU", ["F.Cu", "In1.Cu", "B.Cu"]


def pad(ref, num, net, x, y, size=.8):
    return Pad(ref, num, net, x, y, size, size, 0, "rect", "smd", ["B.Cu"])


def board(cap_x=3., ground=((3., 2.6),), extra=(), tracks=()):
    """Ball at x = 0, inductor at x = 12. The capacitor between them on the same pour."""
    pads = [pad("U1", "H8", NET, 0, 0, .4), pad("LP2", "2", NET, 12, 0), pad("C53", "1", NET, cap_x, 0), pad("C53", "2", "GND", cap_x, 1.6), *extra]
    return SimpleNamespace(pads=pads, tracks=list(tracks), vias=[Via("GND", x, y, .35, .15) for x, y in ground], copper=LAYERS,
                           span=lambda v: LAYERS)


WHOLE = [("B.Cu", NET, box(-1, -1, 13, 1), ""), ("B.Cu", "GND", box(-1, 1.1, 13, 4), "")]


def problems(b, fills=WHOLE):
    return bp.check(b, fills, {"C53": (NET, "LP2.2")})[1]


def test_a_near_capacitor_passes():
    rows, bad = bp.check(board(), WHOLE, {"C53": (NET, "LP2.2")})
    assert not bad and rows["C53"]["ball"] == "U1.H8"
    assert rows["C53"]["ball_mm"] == pytest.approx(3, rel=.03) and rows["C53"]["inductor_mm"] == pytest.approx(9, rel=.03)
    assert rows["C53"]["via_mm"] == pytest.approx(1)


@pytest.mark.parametrize("x, words", [(5.4, "over 5.0 mm"), (7., "not nearer to the SoC")])
def test_too_far(x, words):
    assert any(words in p for p in problems(board(x, ground=((x, 2.5),))))


def test_a_detour_counts_as_it_runs():
    """A slot between ball and capacitor: 3 mm as the crow flies, more in copper."""
    cut = WHOLE[0][2].difference(box(1.4, -1, 1.6, .8))
    wide = cut.union(box(-1, .9, 13, 1.05))
    straight = bp.check(board(), WHOLE, {"C53": (NET, "LP2.2")})[0]["C53"]["ball_mm"]
    assert bp.check(board(), [("B.Cu", NET, wide, "")] + WHOLE[1:], {"C53": (NET, "LP2.2")})[0]["C53"]["ball_mm"] > straight + .3


def test_islands_are_not_joined():
    split = [("B.Cu", NET, box(-1, -1, 1.4, 1), ""), ("B.Cu", NET, box(1.6, -1, 13, 1), ""), WHOLE[1]]
    assert any("no copper" in p for p in problems(board(), split))
    # a track over the gap joins them again
    assert not problems(board(tracks=[Track(NET, "B.Cu", .3, (1, 0), (2, 0))]), split)


def test_another_net_does_not_join():
    split = [("B.Cu", NET, box(-1, -1, 1.4, 1), ""), ("B.Cu", "GND", box(1.4, -1, 1.6, 1), ""), ("B.Cu", NET, box(1.6, -1, 13, 1), ""), WHOLE[1]]
    assert any("no copper" in p for p in problems(board(), split))


def test_the_way_may_change_the_layer_only_at_a_via():
    split = [("B.Cu", NET, box(-1, -1, 1.4, 1), ""), ("B.Cu", NET, box(1.6, -1, 13, 1), ""), ("In1.Cu", NET, box(-1, -1, 13, 1), ""), WHOLE[1]]
    assert any("no copper" in p for p in problems(board(), split))
    b = board()
    b.vias += [Via(NET, 1, 0, .35, .15), Via(NET, 2, 0, .35, .15)]
    assert not problems(b, split)


@pytest.mark.parametrize("ground", [(), ((3., 2.75),)])
def test_the_ground_via_is_missing_or_far(ground):
    assert any("GND via" in p for p in problems(board(ground=ground)))


def test_the_ground_via_of_another_part_does_not_count():
    other = pad("C9", "2", "GND", 3., 3.1)
    assert any("GND via" in p for p in problems(board(extra=(other,))))


def test_a_missing_part_or_a_wrong_net_fails():
    b = board()
    b.pads = [p for p in b.pads if p.ref != "C53"]
    assert any("C53" in p for p in problems(b))
    b = board()
    b.pads[2].net = "+1V8"
    assert problems(b)


def test_the_sum_at_the_soc_counts_and_not_the_name(monkeypatch):
    """C53 may go to the inductor when another part takes its place. A part that is far, or at the inductor, does not count."""
    monkeypatch.setattr(bp, "RAILS", {NET: ("LP2.2", 28.6)})
    monkeypatch.setattr(bp, "NEAR", {})
    def ask(x, small=20):
        extra = (pad("CP7", "1", NET, 4., 0), pad("CP7", "2", "GND", 4., 1.6))
        b = board(x, ground=((x, 2.6), (4., 2.6)), extra=extra)
        sums, _, out, bad = bp.at_soc(b, WHOLE, {"C53": 22., "CP7": small})
        return sums[NET][0], set(out), bad
    assert ask(2.) == (42., set(), [])
    assert ask(11.)[:2] == (20., {"C53"}) and "C53 22 uF" in ask(11.)[2][0]
    assert ask(11., 30.) == (30., {"C53"}, [])
    assert not ask(2., None)[1] and ask(2., None)[2]


@pytest.mark.parametrize("small, x, want", [
    ({}, (), 0),                                                                  # the sum is met by one large part: that alone was the gap in this check
    ({"C1": 2.2, "C2": 2.2}, (1., 2.), 2),
    ({"C1": 10., "C2": 2.2}, (1., 2.), 2),                                         # a larger part in the same place is no less
    ({"C1": 2.2, "C2": 1.}, (1., 2.), 1),
    ({"C1": 2.2, "C2": 2.2}, (1., 2.7), 1)])
def test_the_guide_also_draws_small_capacitors_near_the_balls(monkeypatch, small, x, want):
    monkeypatch.setattr(bp, "RAILS", {NET: ("LP2.2", 28.6)})
    monkeypatch.setattr(bp, "NEAR", {NET: (2, 2.2)})
    extra = [q for ref, at in zip(small, x) for q in (pad(ref, "1", NET, at, 0), pad(ref, "2", "GND", at, 1.6))]
    b = board(4., ground=[(at, 2.5) for at in (4., *x)], extra=extra)
    sums, _, _, bad = bp.at_soc(b, WHOLE, {"C53": 47.} | small)
    assert sums[NET][0] >= 47 and bool(bad) == (want < 2)
    assert want == 2 or f"{want} of 2 capacitors of 2.2 uF or more" in bad[0]


def test_the_small_capacitors_are_those_of_the_guide():
    assert bp.NEAR == {"+0V9_VDD_CPU": (3, 2.2), "+0V9_VDD_SYS": (2, 2.2)} and bp.MAX_NEAR_MM == 2.55


def test_the_rails_of_this_board():
    from rescope.make_critical import ROOT, STEM, Design
    net = Design(ROOT / f"hardware/{STEM}.kicad_sch").net
    assert set(bp.RAILS) == {"+0V9_VDD_CPU", "+0V9_VDD_SYS", "+1V35_VCC_DRAM"}
    assert all(net[inductor] == rail for rail, (inductor, _) in bp.RAILS.items())
    assert [round(v, 1) for _, v in bp.RAILS.values()] == [28.6, 48.4, 10]


def test_c54_gives_what_the_guide_leaves_to_it():
    """TABLES.md section 2d. The 22 uF part that was there before is too small."""
    mlcc = json.loads((bp.ROOT / "rea/critical.json").read_text())["mlcc"]
    row = mlcc["requirements"]["C54"]
    part = Characterization.model_validate(mlcc["parts"][row["lcsc"]])
    c = row["conditions"]["bounded"]
    left = (1 - part.tolerance) * (1 - c["thermal"]) * (1 - c["aging"]) * (1 - c["signal"])
    assert row["lcsc"] == "C140782" and part.mpn == "GRM188R60J476ME15D"
    assert 47 * part.fraction(row["bias_V"]) * left > row["minimum_uF"] > 22 * .92 * left
    assert row["minimum_uF"] / left == pytest.approx(44.4 - 17.5, abs=.2)
