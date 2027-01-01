"""JLCPCB's limits that no check covered until 1 Jan 2027: legend shapes, pin 1 marks on the plot, small lands, webs in fills.
Each is tried on planted shapes, then asked of the board in hardware/."""
from dataclasses import replace

import pytest
from shapely import Point, Polygon, box, union_all

from rea_hardware import routing
from rescope import fill_webs, legend_widths, process_checks

PCB = process_checks.BOARD


def errors(result, text):
    return {f.where for f in result.findings if f.severity == "error" and text in f.message}


@pytest.fixture(scope="module")
def board():
    return routing.load(PCB)


@pytest.fixture(scope="module")
def fills():
    return routing.filled_zones(PCB)


# ---- legend

def ring(ref, width, side="F", x=0., filled=False, r=.3):
    ink = Point(x, 0).buffer(r + width / 2, 64)
    return ref, "circle", side, width, filled, (x, 0.), ink if filled else ink.difference(Point(x, 0).buffer(r - width / 2, 64))


@pytest.fixture
def marks():
    """One good mark for each part that has to have one"""
    return [ring(ref, .2, x=i * 5., filled=True) for i, ref in enumerate(sorted(legend_widths.MARKED))]


def test_a_thin_legend_shape_is_found_on_any_part(marks):
    check = lambda extra: errors(legend_widths.check([*marks, extra]), "legend shapes under")
    line = lambda width: ("C1", "line", "B", width, False, (1., 2.), None)
    assert check(line(.12)) == check(ring("C1", .149 - .01)) == {"C1"}
    assert not check(line(.15)) and not check(ring("C1", .15))


def test_a_filled_shape_counts_by_its_ink(marks):
    """A filled polygon may have a border of 0."""
    poly = lambda w: ("TF9", "poly", "F", 0., True, (0., 0.), box(0, 0, w, 2))
    assert errors(legend_widths.check([*marks, poly(.1)]), "legend shapes under") == {"TF9"}
    assert not errors(legend_widths.check([*marks, poly(.3)]), "legend shapes under")


def test_a_pin_1_mark_cut_away_on_the_plot_is_found(marks):
    whole = {"F": union_all([m[-1] for m in marks]), "B": Polygon()}
    assert legend_widths.check(marks, whole).status == "PASS"
    spot = dict((m[0], m[5][0]) for m in marks)
    cut = {**whole, "F": whole["F"].difference(Point(spot["U2"], 0).buffer(1))}                      # gone
    cut["F"] = cut["F"].difference(box(spot["U6"] - 1, -1, spot["U6"] + .3, 1))                        # 0.1 mm left
    assert errors(legend_widths.check(marks, cut), "of ink left on the plot") == {"U2", "U6"}


def test_a_mark_taken_out_of_the_board_file_is_found(marks):
    less = [m for m in marks if m[0] != "U2"]
    assert errors(legend_widths.check(less), "no pin 1 mark") == {"U2"}
    assert not errors(legend_widths.check(less, registered={"U2"}), "no pin 1 mark")        # held by the gate fab.package
    assert legend_widths.check([]).status == "FAIL"


def test_the_shapes_of_the_board_are_read():
    found = legend_widths.shapes(PCB)
    assert {"line", "circle", "poly"} <= {row[1] for row in found} and {row[2] for row in found} == {"F", "B"}


def test_every_part_with_a_direction_has_to_have_a_mark(marks):
    """Ordered for h15g on 1 Jan: U9, Y3, ANT1, HDMI1, TYPEC1, TYPEC2. Those with a dot on h15f may not lose its record either. J1 is held by j1_marks.py."""
    wanted = {"U9", "Y3", "ANT1", "HDMI1", "TYPEC1", "TYPEC2"} | {"ED7", "ED9", "ED10", "ED11", "ED12", "ED15", "ED17", "D1", "D2", "D17", "CP26", "U3", "U4", "U5", "U7"}
    for ref in sorted(wanted):
        assert errors(legend_widths.check([m for m in marks if m[0] != ref]), "no pin 1 mark") == {ref}


def test_every_part_with_a_direction_has_its_mark_on_the_board():
    assert not errors(legend_widths.check(legend_widths.shapes(PCB), registered=legend_widths.registered()), "no pin 1 mark")


def test_every_legend_shape_of_the_board_can_be_printed():
    assert not legend_widths.check(legend_widths.shapes(PCB), registered=legend_widths.registered()).findings


# ---- small lands

def test_a_land_under_the_least_size_is_found(board):
    small = lambda w, h, ref="C40", **more: {name for name, *_ in process_checks.small_lands(
        replace(board, pads=[replace(p, w=w, h=h, **more) for p in board.pads if (p.ref, p.num) == (ref, "1")]), .25)}
    assert small(.2, .6) == small(.6, .249) == {"C40.1"} and not small(.25, .25)
    assert not small(.1, .1, shape="custom", prims=[("poly", [(-1, -1), (1, -1), (1, 1), (-1, 1)], 0)])


def test_ball_lands_have_their_own_row(board):
    balls = [p for p in board.pads if p.ref in {"U1", "UD1", "U4", "U5", "U9"}]
    assert min(p.w for p in balls) < .25 and not process_checks.small_lands(replace(board, pads=balls), .25)


def test_no_land_of_the_board_is_too_small(board):
    assert not process_checks.small_lands(board, process_checks.limits()["land_mm"])


# ---- webs

def test_a_web_is_found_below_the_least_track_only():
    two = lambda web: union_all([box(0, 0, 1, 1), box(1.2, 0, 1.6, 1), box(.9, .5, 1.3, .5 + web)])
    found, = fill_webs.webs(two(.075))
    width, (x, y), side = found
    assert width == .08 and abs(x - 1.1) < .05 and abs(y - .5375) < .05 and abs(side.area - .4) < .05
    assert not fill_webs.webs(two(.09)) and not fill_webs.webs(box(0, 0, 1, 1))


def test_two_webs_on_one_fill_are_both_found():
    shape = union_all([box(0, 0, 3, 3), box(3.2, 0, 3.6, 1), box(2.9, .5, 3.3, .525), box(3.2, 2, 3.6, 3), box(2.9, 2.5, 3.3, 2.565)])
    assert [w[0] for w in fill_webs.webs(shape)] == [.03, .07]


def test_a_small_piece_that_shrinks_away_does_not_hide_the_next_web():
    """Found by the reviewer: the count of pieces stayed at 2."""
    shape = union_all([box(0, 0, 3, 3), box(3.2, .5, 3.26, .9), box(2.9, .6, 3.21, .615), box(3.2, 2, 3.8, 2.8), box(2.9, 2.4, 3.3, 2.455)])
    assert [w[0] for w in fill_webs.webs(shape)] == [.02, .06]


def test_a_chain_of_two_webs_is_found_whole():
    """Found by the reviewer: the second piece touched the side found first."""
    shape = union_all([box(0, 0, 3, 3), box(3.2, 0, 3.8, 1), box(2.9, .5, 3.3, .515), box(4, 0, 4.6, 1), box(3.7, .5, 4.1, .55)])
    found = fill_webs.webs(shape)
    assert [w[0] for w in found] in ([.02, .05], [.02, .06]) and found[0][2].area > found[1][2].area


def test_what_stands_on_the_smaller_side_is_named(board):
    pad, = [p for p in board.pads if (p.ref, p.num) == ("C40", "1")]
    layer = "F.Cu" if pad.on("F.Cu") else "B.Cu"
    x, y = pad.x, pad.y
    shape = union_all([box(x - 1, y - 1, x + 1, y + 1), box(x + .9, y, x + 1.3, y + .05), box(x + 1.2, y - 3, x + 6, y + 3)])
    lone = replace(board, pads=[pad], tracks=[], vias=[])
    planted = [(on, "OTHER", box(50, 50, 51, 51), "") for on in board.copper] + [(layer, pad.net, shape, "")]
    row, = fill_webs.check(lone, planted).metrics["webs"]
    assert row["on_it"] == ["C40.1"] and row["web_at_most_mm"] in (.05, .06) and row["layer"] == layer


def test_a_layer_without_a_fill_is_not_passed(board):
    assert fill_webs.check(board, []).status == "FAIL"


def test_no_fill_of_the_board_hangs_on_a_thin_web(board, fills):
    assert not fill_webs.check(board, fills).metrics["webs"]
