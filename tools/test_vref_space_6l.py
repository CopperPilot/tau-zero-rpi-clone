"""tools/rescope/vref_space.py: more than 4 track widths round DDR_VREF, on planted boards."""
import copy
import json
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


# ---------------------------------------------------------------- rows 42 to 46 for VREF: what they do. In force since 1 Jan 2027

ROWS = {"vref.GND.gap_widths": .656, "vref.+1V35_VCC_DRAM.gap_widths": 1.012, "vref.signal_copper.gap_mm": .14, "vref.signal_pad.gap_mm": .103, "vref.plane.gap_mm": .254}


def test_the_rows_for_vref_in_force_are_these_and_the_draft_names_them():
    assert {n: v for n, v in limits.waived().items() if "vref" in n.lower()} == ROWS | {"vref.land.gap_mm": .2}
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
    

# --- the lands of VREF

LAND = land("DDR_VREF", 20, 0, "RD2", "2", "B.Cu", .3)
OWN = {("RD2.2", "RD2.1"): dict(land="RD2.2", pad="RD2.1", mm=.3, reason="the two pads of one resistor")}


def other_pad(gap, ref="RD2", num="1", net="+1V35_VCC_DRAM"):
    return land(net, 20 + .3 + gap, 0, ref, num, "B.Cu", .3)


def land_problems(*pads, named=OWN, tracks=(), vias=(), fills=(), field=None, row=None, vref=(VREF,)):
    b = board(*tracks, vias=vias, pads=[LAND, *pads], field=field, vref=vref)
    return vs.lands(vs.places(b, list(fills))[0], named, row)


@pytest.mark.parametrize("gap, ok", [(.1, False), (.4, False), (.41, True)])
@pytest.mark.parametrize("kind", ["pour", "via", "track", "pad"])
@pytest.mark.parametrize("net", ["GND", "+1V35_VCC_DRAM", "Net-(U1C-~{RESET})"])
def test_a_land_outside_the_fields_needs_four_widths_to_all_copper(kind, net, gap, ok):
    x = 20.15 + gap
    more = dict(pour=dict(fills=[("B.Cu", net, box(x, -1, x + 1, 1), "")]), via=dict(vias=[Via(net, x + .15, 0, .3, .15)]),
                track=dict(tracks=[Track(net, "B.Cu", .1, (x + .05, -1), (x + .05, 1))]), pad=dict())[kind]
    bad = land_problems(*([other_pad(gap, "ED16", "1", net)] if kind == "pad" else []), named={}, **more)
    assert (not bad) is ok and (ok or "RD2.2" in bad[0] and net in bad[0] and f"{gap:.3f} mm" in bad[0])


def test_a_named_gap_may_not_shrink_and_names_one_pad_only():
    assert not land_problems(other_pad(.3)) and not land_problems(other_pad(.35))
    assert land_problems(other_pad(.298))                                                 # smaller than named
    assert land_problems(other_pad(.3), named={})
    assert land_problems(other_pad(.3, "RD2", "3")) and land_problems(other_pad(.3, "RD3", "1"))
    both = land_problems(other_pad(.3), fills=[("B.Cu", "+1V35_VCC_DRAM", box(20.35, -1, 21, 1), "")])      # a pour of the same net is not the pad
    assert len(both) == 1 and "pour" in both[0]


def test_a_name_without_its_gap_is_an_error():
    assert "RD2.1" in land_problems()[0] and "RD2.1" in land_problems(other_pad(.41))[0]


FIELD = (19, -1, 21, 1)
WIDE = Track("DDR_VREF", "B.Cu", .25, (19, 0), (20, 0))         # 4 of its widths are 1.0 mm


@pytest.mark.parametrize("gap, ok", [(.1, False), (.4, False), (.41, True)])
def test_a_land_in_the_ball_fields_needs_040_mm_whatever_its_track(gap, ok):
    for vref in ((VREF,), (WIDE,)):
        for more in (dict(vias=[Via("GND", 20.3 + gap, 0, .3, .15)]), dict(tracks=[Track("DDR_A1", "B.Cu", .1, (20.2 + gap, -1), (20.2 + gap, 1))]),
                     dict(fills=[("B.Cu", "GND", box(20.15 + gap, -1, 21, 1), "")])):
            assert (not land_problems(named={}, field=FIELD, vref=vref, row=.1, **more)) is ok
        assert (not land_problems(other_pad(gap), named={}, field=FIELD, vref=vref, row=.1)) is ok


def test_a_land_is_searched_to_040_mm_under_a_thin_track():
    thin = Track("DDR_VREF", "B.Cu", .08, (19, 0), (20, 0))                 # 4 of its widths are 0.32 mm
    via = [Via("GND", 20.3 + .39, 0, .3, .15)]
    assert land_problems(named={}, field=FIELD, vref=(thin,), vias=via) and land_problems(named={}, vref=(thin,), vias=via)


def test_a_place_in_the_fields_passes_named_and_with_the_row_only():
    name = {("RD2.2", "via GND"): dict(mm=.2, reason="x", reference="C3", reference_mm=.235)}
    def bad(gap=.2, named=name, row=.2, net="GND", field=FIELD):
        return land_problems(named=named, field=field, row=row, vias=[Via(net, 20.3 + gap, 0, .3, .15)])
    assert not bad() and not bad(gap=.25)
    assert "names 0.2 mm" in bad(gap=.198)[0]                              # it may not shrink
    assert "WAIVERS" in bad(row=None)[0] and "WAIVERS" in bad(row=.21)[0]  # no row, or a gap under the row
    assert bad(named={}) and bad(net="DDR_A1") and bad(gap=.41)            # not named, another net, a name without its gap
    assert bad(field=None)                                                 # outside the fields no via can be named
    more = land_problems(named=name, field=FIELD, row=.2, vias=[Via("GND", 20.5, 0, .3, .15)], tracks=[Track("GND", "B.Cu", .1, (19.6, -1), (19.6, 1))])
    assert len(more) == 1 and "to track" in more[0]                        # a track of the same net is another place


def test_a_place_in_the_fields_needs_its_figure_of_the_reference_board():
    """Planted by the reviewer: a via of A15 named at 0.20 mm without a reference went through names() unseen. The measured place decides, not the list."""
    vias = [Via("DDR_A15", 20.5, 0, .3, .15)]
    row = dict(mm=.2, reason="x", reference="U2.M8", reference_mm=.15)
    def bad(field=FIELD, **row):
        return land_problems(named={("RD2.2", "via DDR_A15"): row}, field=field, row=.2, vias=vias)
    assert not bad(**row)
    for missing in ("reference", "reference_mm"):
        assert "reference board" in bad(**{k: v for k, v in row.items() if k != missing})[0]
    assert "reference board" in bad(**{**row, "reference": " "})[0]
    assert "reference board" in bad(**{**row, "reference_mm": .301})[0] and "reference board" in bad(**{**row, "reference_mm": None})[0]   # nearer than there, or not there
    ground = {("RD2.2", "RD2.1"): dict(mm=.3, reason="x")}
    assert land_problems(other_pad(.3, net="GND"), named=ground, field=FIELD, row=.2) and not land_problems(other_pad(.3, net="GND"), named=ground)      # outside it needs none


def test_a_row_does_not_help_the_lands_outside():
    assert land_problems(vias=[Via("GND", 20.6, 0, .3, .15)], named={}, row=.1) and not land_problems(other_pad(.3), row=None)


def test_every_place_of_a_net_is_said_not_only_the_nearest():
    bad = land_problems(named={}, vias=[Via("GND", 20.4, 0, .3, .15), Via("GND", 19.55, 0, .3, .15)], fills=[("B.Cu", "GND", box(19, .4, 21, 1), "")])
    assert len(bad) == 2 and any("pour" in b for b in bad) and any("0.100 mm" in b for b in bad)       # one line for each kind of copper, its nearest


def test_the_list_names_the_pads_of_the_divider():
    named = vs.names()
    assert set(named) >= {("RD2.2", "RD2.1"), ("RD3.1", "RD3.2")} and all(row["mm"] < .4 and row["reason"] for row in named.values())
    inside = {pair for pair in named if pair[0] in ("UD1.H1", "UD1.M8", "CD14.1", "CD15.1")}
    assert set(named) - inside <= {("RD2.2", "RD2.1"), ("RD3.1", "RD3.2"), ("RD3.1", "ED16.1"), ("RD3.1", "ED16.2")}
    signals = {pair for pair in inside if pair[1].split()[-1].startswith("DDR_")}
    assert {("CD15.1", "track DDR_RAS_N"), ("UD1.M8", "track DDR_A1")} <= signals
    assert signals <= {("CD15.1", "track DDR_RAS_N"), ("UD1.M8", "track DDR_A1"), ("UD1.M8", "via DDR_A15")}      # the coordinator, 30 Dec: these three


def test_a_name_in_the_fields_needs_the_support_of_the_reference_or_is_gnd(tmp_path):
    """The coordinator's conditions for row 47: signals and supplies at or above the reference, GND never under 0.2 mm."""
    path = tmp_path / "named.json"
    def read(pad, mm, there, **more):
        path.write_text(json.dumps([dict(land="CD15.1", pad=pad, mm=mm, reason="x", reference="C3", reference_mm=there, **more)]))
        return vs.names(path)
    for ok in (("track DDR_RAS_N", .2, .2), ("via +1V35_VCC_DRAM", .3, .2), ("via GND", .2, .4), ("CD15.2", .24, .4), ("track GND", .3, None)):
        assert read(*ok)
    for bad in (("track DDR_RAS_N", .2, .21), ("via +1V35_VCC_DRAM", .2, .21), ("track DDR_A1", .3, None), ("via GND", .199, .1), ("CD15.2", .19, .1)):
        with pytest.raises(ValueError):
            read(*bad)


def test_a_named_pad_in_the_fields_is_the_second_pad_of_the_same_part():
    pair = {("RD2.2", "RD2.1"): dict(mm=.24, reason="x", reference="C3", reference_mm=.4)}
    assert not land_problems(other_pad(.24, net="GND"), named=pair, field=FIELD, row=.2)
    assert land_problems(other_pad(.24, net="DDR_A1"), named=pair, field=FIELD, row=.2)         # the name of a pad is for GND only
