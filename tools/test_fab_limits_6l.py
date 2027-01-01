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


@pytest.fixture(scope="module")
def directed():
    return legend_widths.directed(PCB)


@pytest.fixture
def marks(directed):
    """One good mark for each part that has to have one"""
    return [ring(ref, .2, x=i * 5., filled=True) for i, ref in enumerate(sorted(directed))]


def test_a_thin_legend_shape_is_found_on_any_part(marks, directed):
    check = lambda extra: errors(legend_widths.check([*marks, extra], directed), "legend shapes under")
    line = lambda width: ("C1", "line", "B", width, False, (1., 2.), None)
    assert check(line(.12)) == check(ring("C1", .149 - .01)) == {"C1"}
    assert not check(line(.15)) and not check(ring("C1", .15))


def test_a_filled_shape_counts_by_its_ink(marks, directed):
    """A filled polygon may have a border of 0."""
    poly = lambda w: ("TF9", "poly", "F", 0., True, (0., 0.), box(0, 0, w, 2))
    assert errors(legend_widths.check([*marks, poly(.1)], directed), "legend shapes under") == {"TF9"}
    assert not errors(legend_widths.check([*marks, poly(.3)], directed), "legend shapes under")


def test_a_pin_1_mark_cut_away_on_the_plot_is_found(marks, directed):
    whole = {"F": union_all([m[-1] for m in marks]), "B": Polygon()}
    assert legend_widths.check(marks, directed, whole).status == "PASS"
    spot = dict((m[0], m[5][0]) for m in marks)
    cut = {**whole, "F": whole["F"].difference(Point(spot["U2"], 0).buffer(1))}                      # gone
    cut["F"] = cut["F"].difference(box(spot["U6"] - 1, -1, spot["U6"] + .3, 1))                        # 0.1 mm left
    assert errors(legend_widths.check(marks, directed, cut), "of ink left on the plot") == {"U2", "U6"}


def test_a_mark_taken_out_of_the_board_file_is_found(marks, directed):
    less = [m for m in marks if m[0] != "U2"]
    assert errors(legend_widths.check(less, directed), "no pin 1 mark") == {"U2"}
    assert not errors(legend_widths.check(less, directed, registered={"U2"}), "no pin 1 mark")        # held by the gate fab.package
    assert legend_widths.check([], directed).status == "FAIL"


def test_the_shapes_of_the_board_are_read():
    found = legend_widths.shapes(PCB)
    assert {"line", "circle", "poly"} <= {row[1] for row in found} and {row[2] for row in found} == {"F", "B"}


def board_with(tmp_path, **codes):
    """A board file with one part per name, two lands each, or as many as given: ref=code or ref=(code, lands)"""
    def part(ref, code, lands=2, dnp=False):
        prop = lambda name, value: f'(property "{name}" "{value}" (at 0 0 0) (layer "F.Fab"))'
        pads = "".join(f'(pad "{n}" smd rect (at {n} 0) (size 0.3 0.3) (layers "F.Cu"))' for n in range(1, lands + 1))
        return f'(footprint "t:{ref}" (layer "F.Cu") (at 0 0) {prop("Reference", ref)} {prop("LCSC", code) if code else ""} (attr smd{" dnp" if dnp else ""}) {pads})'
    pcb = tmp_path / "parts.kicad_pcb"
    pcb.write_text('(kicad_pcb (version 20240108) (generator "test") (layers (0 "F.Cu" signal) (31 "B.Cu" signal)) '
                   + " ".join(part(ref, *(row if isinstance(row, tuple) else (row,))) for ref, row in codes.items()) + ")")
    return pcb


def test_the_demand_for_a_mark_follows_the_part_number(tmp_path):
    """The USB clamps: DF2B6M4SL has no direction, the RClamp0522P before it had one. The same references, another demand."""
    usb = lambda **codes: legend_widths.directed(board_with(tmp_path, ED30="C436349", **codes))
    assert usb(ED11="C1973332", ED12="C1973332", ED28="C1973332", ED29="C1973332") == {"ED30"}
    assert usb(ED11=("C117562", 6), ED12="C1973332") == {"ED11", "ED30"}
    assert errors(legend_widths.check([ring("ED30", .2, filled=True)], usb(ED11=("C117562", 6))), "no pin 1 mark") == {"ED11"}


def test_a_part_without_a_source_for_equal_ends_has_to_have_a_mark(tmp_path):
    """Unknown number, no number at all, or more than two lands: asked for. Test points, holes and parts not fitted: not."""
    found = legend_widths.directed(board_with(tmp_path, D90="C999999", D91="", R90=("C1973332", 3), TP90=("", 1), H90=("", 0), C90=("", 2, True), J1="C999999"))
    assert found == {"D90", "D91", "R90"}


def test_every_part_with_a_direction_has_to_have_a_mark(marks, directed):
    """Ordered for h15g on 1 Jan: U9, Y3, ANT1, HDMI1, TYPEC1, TYPEC2. Those with a dot on h15f may not lose its record either. J1 is held by j1_marks.py."""
    assert "J1" not in directed
    wanted = {"U9", "Y3", "ANT1", "HDMI1", "TYPEC1", "TYPEC2"} | {"ED7", "ED9", "ED10", "ED15", "ED17", "D1", "D2", "D17", "CP26", "U3", "U4", "U5", "U7"}
    wanted |= {"U1", "U2", "U6", "U8", "U10", "U61", "UD1", "UW1", "DP40", "TF1", "Q2", "Q4", "Q5", "XS1", "YW1"}
    for ref in sorted(wanted):
        assert errors(legend_widths.check([m for m in marks if m[0] != ref], directed), "no pin 1 mark") == {ref}


def test_every_part_with_a_direction_has_its_mark_on_the_board(directed):
    assert not errors(legend_widths.check(legend_widths.shapes(PCB), directed, registered=legend_widths.registered()), "no pin 1 mark")


def test_every_legend_shape_of_the_board_can_be_printed(directed):
    assert not legend_widths.check(legend_widths.shapes(PCB), directed, registered=legend_widths.registered()).findings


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
