"""tools/rescope/vref_space.py: more than 4 track widths round DDR_VREF, on planted boards."""
import copy
from types import SimpleNamespace

import pytest
from shapely import box

from rea_hardware import routing
from rea_hardware.routing import Pad, Track, Via
import check_design
import layout_report
import release
from rescope import answers as an
from rescope import limits, vref_space as vs

LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]
VREF = Track("DDR_VREF", "In2.Cu", .1, (0, 0), (10, 0))


def board(*tracks, vias=(), pads=(), vref=(VREF,), zones=(), field=None):
    b = SimpleNamespace(tracks=[*vref, *tracks], vias=list(vias), pads=list(pads), copper=LAYERS, span=lambda v: LAYERS[:2] if v.drill == .1 else LAYERS, zones=list(zones))
    b.fields = [SimpleNamespace(bbox=field)] if field else []
    return b


INSIDE = (-1, -1, 11, 1)            # a ball field round all of VREF


def problems(b, fills=(), waived=None):
    return vs.check(b, list(fills), waived or {})[2]


def beside(gap, net="DDR_ODT", layer="In2.Cu", w=.2, x=(2, 5)):
    y = .05 + gap + w / 2
    return Track(net, layer, w, (x[0], y), (x[1], y))


def pour(gap, net="GND", layer="In2.Cu", x=(2, 5)):
    return layer, net, box(x[0], .05 + gap, x[1], 3), ""


def land(net, x, y, ref="UD1", num="M7", layer="In2.Cu", size=.2):
    return Pad(ref, num, net, x, y, size, size, 0, "rect", "smd", [layer])


@pytest.fixture(autouse=True)
def no_field(monkeypatch):
    monkeypatch.setattr(routing, "arrays", lambda b: getattr(b, "fields", []))


@pytest.mark.parametrize("gap, ok", [(.0998, False), (.39, False), (.4, False), (.41, True)])
@pytest.mark.parametrize("net", ["DDR_ODT", "GND", "+1V35_VCC_DRAM", "SDC0_CLK", None])
@pytest.mark.parametrize("kind", ["track", "pour", "pad", "via"])
def test_all_copper_of_every_other_net_needs_more_than_four_widths(kind, net, gap, ok):
    more = dict(vias=[Via(net, 4, .05 + gap + .175, .35, .15)]) if kind == "via" else dict(pads=[land(net, 4, .05 + gap + .1)]) if kind == "pad" else {}
    b = board(*([beside(gap, net)] if kind == "track" else []), **more)
    rows, _, bad, _ = vs.check(b, [pour(gap, net)] if kind == "pour" else [], {})
    assert (not bad) is ok and vs.WIDTHS == 4
    if not ok:
        row, = rows
        assert row["mm"] == pytest.approx(gap) and row["widths"] == pytest.approx(gap / .1) and row["kind"] == kind
        assert (net or "no net") in bad[0] and f"{gap:.3f} mm = {gap / .1:.3f} widths" in bad[0]


def test_only_gnd_and_the_dram_supply_are_quiet():
    said = {n: vs.places(board(beside(.1, n)), [])[0][0]["quiet"] for n in ("GND", "+1V35_VCC_DRAM", "+3V3", "+5V", "VCC_DRAM", "AGND", "DDR_ODT")}
    assert [n for n, q in said.items() if q] == ["GND", "+1V35_VCC_DRAM"]


def test_the_width_is_that_of_the_vref_track():
    wide = Track("DDR_VREF", "In2.Cu", .25, (0, 0), (10, 0))
    far = Track("DDR_ODT", "In2.Cu", .1, (2, .125 + .9 + .05), (5, .125 + .9 + .05))
    assert problems(board(far, vref=[wide])) and not problems(board(far))


def test_another_layer_is_no_neighbour_and_a_via_is_one_on_every_layer():
    assert not problems(board(beside(.1, layer="F.Cu"), beside(.1, layer="In1.Cu"), pads=[land("DDR_A15", 4, .3, layer="F.Cu")]), [pour(.1, layer="In1.Cu")])
    assert "track to via" in problems(board(vias=[Via("DDR_BA2", 4, .3, .35, .15)]))[0]
    assert not problems(board(vias=[Via("DDR_BA2", 4, .3, .35, .1)]))        # blind, it ends on In1
    ours = [Via("DDR_VREF", 10, 0, .35, .15)]
    assert "via to track on F.Cu" in problems(board(Track("DDR_A2", "F.Cu", .1, (10.4, -1), (10.4, 1)), vias=ours))[0]
    assert "via to pad UD1.M7 on F.Cu" in problems(board(vias=ours, pads=[land("DDR_A15", 10.4, 0, layer="F.Cu")]))[0]
    assert "via to pour on In1.Cu" in problems(board(vias=ours), [("In1.Cu", "GND", box(10.3, -1, 12, 1), "")])[0]


def test_a_via_counts_with_the_widest_track_that_meets_it():
    wide = Track("DDR_VREF", "F.Cu", .25, (10, 0), (12, 0))
    other = Track("DDR_A2", "B.Cu", .1, (10.175 + .75, -1), (10.175 + .75, 1))     # 0.7 mm: over 4 x 0.1, under 4 x 0.25
    vias = [Via("DDR_VREF", 10, 0, .35, .15)]
    assert not problems(board(other, vias=vias)) and problems(board(other, vias=vias, vref=[VREF, wide]))


def test_the_length_below_the_limit():
    rows, length, *_ = vs.check(board(beside(.2), beside(.2, "GND", x=(4, 7))), [], {})
    end = (.55 ** 2 - .35 ** 2) ** .5       # centre lines 0.35 apart, the limit is 0.4 + 0.05 + 0.1 between them
    assert length["total"] == (0, 10) and {r["net"] for r in rows} == {"DDR_ODT", "GND"}
    assert length["signal"] == length["quiet"] == pytest.approx((0, 3 + 2 * end), abs=1e-3) and length["all"][1] == pytest.approx(5 + 2 * end, abs=1e-3)
    assert vs.places(board(beside(.2), vref=[VREF, copy.deepcopy(VREF)]), [])[1]["total"][1] == pytest.approx(10)
    assert vs.places(board(beside(.2), field=(0, -1, 2, 1)), [])[1]["total"] == pytest.approx((3, 7))       # and 1 mm round the field


def test_a_ball_field_is_no_excuse():
    assert "in the ball fields" in problems(board(beside(.2), field=INSIDE))[0]


def test_a_track_that_leaves_the_field_is_judged_on_both_sides():
    bad = problems(board(beside(.1, x=(0, 2)), beside(.3, x=(6, 9)), field=(-1, -1, 2, 1)))         # the field ends at x = 3
    assert len(bad) == 2 and "0.100 mm" in bad[0] and " in the ball" in bad[0] and "0.300 mm" in bad[1] and "outside the ball" in bad[1]


def test_the_lands_of_vref_are_shown_and_not_judged():
    own = Pad("UD1", "H1", "DDR_VREF", 11, 0, .35, .35, 0, "circle", "smd", ["In2.Cu"])
    rows, _, bad, _ = vs.check(board(Track("DDR_A1", "In2.Cu", .1, (11.4, -1), (11.4, 1)), pads=[own]), [], {})
    assert not bad and [r["own"] for r in rows if r["net"] == "DDR_A1"] == ["pad UD1.H1"]


def test_a_board_without_the_track_or_without_its_pours_is_no_pass():
    assert "no track" in problems(board(beside(.1), vref=[]))[0]
    assert problems(board(beside(.1), vref=[Track("/DDR3/DDR_VREF", "In2.Cu", .1, (0, 0), (10, 0))]))      # the name with its sheet
    zone = ("In1.Cu", "GND", box(0, 0, 1, 1), "")
    assert "no filled copper" in problems(board(zones=[zone]))[0] and not problems(board(zones=[zone]), [("In1.Cu", "GND", box(0, 0, 1, 1), "")])
    assert not problems(board(zones=[("In1.Cu", "", box(0, 0, 1, 1), "keepout")]))


def test_the_three_runners_have_it():
    script = "rescope/vref_space.py"
    assert [script] in check_design.AUDITS and script in release.AUDITS and script in layout_report.TOOLS and "vref_space.py" in release.PROVES["R6.03"][1]


# ---------------------------------------------------------------- the waiver drafts B1 and B2 do not reach VREF

def test_no_row_for_the_other_lines_changes_the_result():
    assert problems(board(beside(.1), field=INSIDE), waived={"h616.single_gap_widths": .1, "h616.pair_gap_widths": .1})


# ---------------------------------------------------------------- the draft for VREF: what its rows would do. None is accepted

ROWS = {"vref.GND.gap_widths": .656, "vref.+1V35_VCC_DRAM.gap_widths": 1.012, "vref.signal_copper.gap_mm": .14, "vref.signal_pad.gap_mm": .103, "vref.plane.gap_mm": .254}


def test_no_row_for_vref_is_accepted_and_the_draft_names_these():
    assert not [n for n in limits.waived() if "vref" in n.lower()]
    text = (an.ROOT / "docs/fab/COMMON_ROWS.md").read_text()
    assert all(f"`{n}`" in text and f"`{v:g}`" in text for n, v in ROWS.items())


@pytest.mark.parametrize("name, net, kind, just, less", [
    ("vref.GND.gap_widths", "GND", "track", .066, .065), ("vref.GND.gap_widths", "GND", "pad", .066, .065), ("vref.+1V35_VCC_DRAM.gap_widths", "+1V35_VCC_DRAM", "track", .102, .1),
    ("vref.signal_copper.gap_mm", "DDR_A2", "track", .141, .139), ("vref.plane.gap_mm", "GND", "pour", .255, .253), ("vref.plane.gap_mm", "+1V35_VCC_DRAM", "pour", .255, .253), ("vref.plane.gap_mm", "+3V3", "pour", .255, .253),
    ("vref.signal_pad.gap_mm", "DDR_A15", "pad", .104, .102)])
def test_a_row_answers_its_own_net_kind_and_value_inside_the_fields(name, net, kind, just, less):
    def bad(gap, rows, field=INSIDE):
        b = board(*([beside(gap, net)] if kind == "track" else []), pads=[land(net, 4, .05 + gap + .1)] if kind == "pad" else [], field=field)
        return problems(b, [pour(gap, net)] if kind == "pour" else [], rows)
    assert not bad(just, {name: ROWS[name]}) and bad(less, {name: ROWS[name]})
    assert bad(just, {k: v for k, v in ROWS.items() if k != name})              # no other row of the draft answers it
    assert bad(just, ROWS, field=None)                                          # and none of them outside the fields


def test_the_planes_at_the_via_of_m8_are_not_answered_by_the_rows_of_the_tracks():
    """0.100 mm is 0.67 widths of the 0.15 mm track there, over the 0.656 of GND."""
    track = Track("DDR_VREF", "F.Cu", .15, (0, 0), (1, 0))
    b = board(vref=[track], vias=[Via("DDR_VREF", 0, 0, .35, .15)], field=INSIDE)
    fills = [("In1.Cu", "GND", box(.275, -1, 2, 1), "")]
    assert vs.places(b, fills)[0][0]["widths"] > ROWS["vref.GND.gap_widths"]
    rows = {k: v for k, v in ROWS.items() if k != "vref.plane.gap_mm"}
    assert problems(b, fills, rows) and problems(b, fills, ROWS)
    assert not problems(b, [("In1.Cu", "GND", box(.175 + .254, -1, 2, 1), "")], {**ROWS, "vref.plane.gap_mm": .2539})


def test_outside_the_fields_only_a_row_with_the_name_of_the_net_answers():
    b = board(beside(.3))
    assert problems(b, waived=ROWS) and problems(b, waived={"vref.outside.GND.gap_mm": .1}) and problems(b, waived={"vref.outside.DDR_ODT.gap_mm": .31})
    rows, _, bad, answered = vs.check(b, [], {"vref.outside.DDR_ODT.gap_mm": .3 - 1e-9})
    assert not bad and len(answered) == 1 and "docs/WAIVERS.md" in answered[0]
    assert problems(board(beside(.3), field=INSIDE), waived={"vref.outside.DDR_ODT.gap_mm": .1})     # and it is no row for the inside


def test_a_second_place_of_an_answered_net_still_counts():
    b = board(beside(.15), pads=[land("DDR_ODT", 8, .05 + .09 + .1)], field=INSIDE)
    assert len(bad := problems(b, waived=ROWS)) == 1 and "pad UD1.M7" in bad[0]


def test_a_row_in_the_file_is_read_and_a_draft_is_not(tmp_path):
    (tmp_path / "docs").mkdir()
    head = "# T\n\n| # | Limit | Old | New | Source | Measured | Risk |\n|---|---|---|---|---|---|---|\n"
    for number, answers in (("30 ACCEPTED", True), ("V1", False), ("30 REFUSED", False)):
        (tmp_path / "docs/WAIVERS.md").write_text(head + f"| {number} | GND (`vref.GND.gap_widths`) | 4 | `0.656` | a source | 0.66 | a risk |\n")
        assert (not problems(board(beside(.07, "GND"), field=INSIDE), waived=limits.waived(tmp_path))) is answers


# ---------------------------------------------------------------- the names of the other lines

@pytest.mark.parametrize("net, name", [("DDR_ODT", "h616.command_gap_widths"), ("DDR_DQ0", "h616.single_gap_widths"), ("DDR_DQS0_P", "h616.pair_gap_widths")])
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
    