"""tools/rescope/vref_space.py: more than 4 track widths round DDR_VREF, on planted boards."""
import copy
import json
from types import SimpleNamespace

import pytest

from rea_hardware import routing
from rea_hardware.routing import Pad, Track, Via
import check_design
import layout_report
import release
from rescope import answers as an
from rescope import limits, vref_space as vs

LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
VREF = Track("DDR_VREF", "In2.Cu", .1, (0, 0), (10, 0))


def board(*tracks, vias=(), pads=(), vref=(VREF,)):
    span = lambda v: LAYERS[:2] if v.drill == .1 else LAYERS  # noqa: E731
    return SimpleNamespace(tracks=[*vref, *tracks], vias=list(vias), pads=list(pads), copper=LAYERS, span=span)


def beside(gap, net="DDR_ODT", layer="In2.Cu", w=.2, x=(2, 5)):
    y = .05 + gap + w / 2
    return Track(net, layer, w, (x[0], y), (x[1], y))


@pytest.fixture(autouse=True)
def no_field(monkeypatch):
    monkeypatch.setattr(routing, "arrays", lambda b: getattr(b, "fields", []))


@pytest.mark.parametrize("gap, ok", [(.0998, False), (.39, False), (.4, False), (.41, True)])
@pytest.mark.parametrize("net", ["DDR_ODT", "GND", "+1V35_VCC_DRAM", "SDC0_CLK", None])
def test_every_other_net_needs_more_than_four_widths(net, gap, ok):
    near, _, _, bad = vs.check(board(beside(gap, net)))
    assert (not bad) is ok and vs.WIDTHS == 4
    if not ok:
        row, = near.values()
        assert row["mm"] == pytest.approx(gap) and row["widths"] == pytest.approx(gap / .1) and row["static"] is (net in ("GND", "+1V35_VCC_DRAM"))
        assert (net or "no net") in bad[0] and row["layer"] == "In2.Cu"


def test_the_width_is_that_of_the_vref_track():
    wide = Track("DDR_VREF", "In2.Cu", .25, (0, 0), (10, 0))
    far = Track("DDR_ODT", "In2.Cu", .1, (2, .125 + .9 + .05), (5, .125 + .9 + .05))
    assert vs.check(board(far, vref=[wide]))[3] and not vs.check(board(far))[3]


def test_another_layer_is_no_neighbour_and_a_via_is_one_on_every_layer():
    assert not vs.check(board(beside(.1, layer="F.Cu"), beside(.1, layer="In1.Cu")))[3]
    assert "track to via" in vs.check(board(vias=[Via("DDR_BA2", 4, .3, .35, .15)]))[3][0]
    assert "via to track on F.Cu" in vs.check(board(Track("DDR_A2", "F.Cu", .1, (10.4, -1), (10.4, 1)), vias=[Via("DDR_VREF", 10, 0, .35, .15)]))[3][0]
    assert not vs.check(board(vias=[Via("DDR_BA2", 4, .3, .35, .1)]))[3]        # blind, it ends on In1


def test_a_via_counts_with_the_widest_track_that_meets_it():
    wide = Track("DDR_VREF", "F.Cu", .25, (10, 0), (12, 0))
    other = Track("DDR_A2", "B.Cu", .1, (10.175 + .75, -1), (10.175 + .75, 1))     # 0.7 mm: over 4 x 0.1, under 4 x 0.25
    vias = [Via("DDR_VREF", 10, 0, .35, .15)]
    assert not vs.check(board(other, vias=vias))[3] and vs.check(board(other, vias=vias, vref=[VREF, wide]))[3]


def test_the_length_below_the_limit():
    near, _, length, _ = vs.check(board(beside(.2), beside(.2, "GND", x=(4, 7))))
    assert length["total"] == (0, 10) and set(near) == {"DDR_ODT", "GND"}
    end = (.55 ** 2 - .35 ** 2) ** .5       # centre lines 0.35 apart, the limit is 0.4 + 0.05 + 0.1 between them
    assert length["signal"] == length["supply"] == pytest.approx((0, 3 + 2 * end), abs=1e-3) and length["all"][1] == pytest.approx(5 + 2 * end, abs=1e-3)
    twice = vs.check(board(beside(.2), vref=[VREF, copy.deepcopy(VREF)]))[2]
    assert twice["total"][1] == pytest.approx(10)
    b = board(beside(.2))
    b.fields = [SimpleNamespace(bbox=(0, -1, 2, 1))]        # and 1 mm round it: to x = 3
    assert vs.check(b)[2]["total"] == pytest.approx((3, 7))


def test_a_ball_field_is_no_excuse():
    b = board(beside(.2))
    b.fields = [SimpleNamespace(bbox=(-1, -1, 11, 1))]
    assert vs.check(b)[3]


def test_lands_are_shown_and_not_judged():
    land = Pad("UD1", "H1", "DDR_VREF", 11, 0, .35, .35, 0, "circle", "smd", ["In2.Cu"])
    near, lands, _, bad = vs.check(board(Track("DDR_A1", "In2.Cu", .1, (11.4, -1), (11.4, 1)), pads=[land]))
    assert not near and not bad and lands["DDR_A1"]["own"] == "UD1.H1"


def test_a_board_without_the_track_is_no_pass():
    assert "no track" in vs.check(board(beside(.1), vref=[]))[3][0]
    assert vs.check(board(beside(.1), vref=[Track("/DDR3/DDR_VREF", "In2.Cu", .1, (0, 0), (10, 0))]))[3]      # the name with its sheet


def test_the_three_runners_have_it():
    script = "rescope/vref_space.py"
    assert [script] in check_design.AUDITS and script in release.AUDITS and script in layout_report.TOOLS and "vref_space.py" in release.PROVES["R6.03"][1]


# ---------------------------------------------------------------- the waiver drafts B1 and B2 do not reach VREF

def test_no_row_for_the_other_lines_changes_the_result(tmp_path, monkeypatch):
    waived = {"h616.single_gap_widths": .1, "h616.pair_gap_widths": .1}
    monkeypatch.setattr(limits, "waived", lambda *a: waived)
    assert vs.check(board(beside(.1)))[3]


@pytest.mark.parametrize("net, name", [("DDR_ODT0", "h616.single_gap_widths"), ("DDR_DQS0_P", "h616.pair_gap_widths")])
def test_the_row_of_a_line_does_not_answer_when_the_near_neighbour_is_vref(net, name, monkeypatch):
    text = "[vendor] H616 DDR 2W single / 4W pair edge spacing screen flags 1 neighbors"

    def said(neighbour, gap):
        answer = an.Answers(an.ROOT, waived={name: .9})
        answer.board = board(Track(net, "In2.Cu", .1, (0, 0), (5, 0)), beside(.1, "DDR_A0"), beside(gap, neighbour, x=(6, 7)), vref=[])
        answer.board.tracks.append(Track(neighbour, "In2.Cu", .1, (0, -(.1 + gap)), (5, -(.1 + gap))))
        return bool((r := answer("board.critical", net, text)) and r[0])
    assert said("DDR_A1", .15) and not said("DDR_VREF", .15)
    assert said("DDR_VREF", .5)                              # far enough for this screen, vref_space.py judges it


def test_the_name_of_vref_itself_is_never_answered():
    answer = an.Answers(an.ROOT, waived={"h616.single_gap_widths": .01, "h616.pair_gap_widths": .01})
    for text in ("[vendor] H616 DDR 2W single / 4W pair edge spacing screen flags 1 neighbors", "DDR_VREF to DDR_ODT: 0.110 mm"):
        assert not answer("board.critical", "DDR_VREF", text)
    assert json.dumps(sorted(limits.waived())).count("vref") == 0
