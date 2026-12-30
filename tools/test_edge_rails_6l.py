"""tools/rescope/edge_rails.py: 0.5 mm to a routed edge, and the open 2.5 mm of JLCPCB."""
import pytest
from shapely import box

import mechanical_check as mc
import release
import layout_report
from rescope import answers as an
from rescope import edge_rails as er

BOARD = box(0, 0, 65, 30)
README = (er.ROOT / "README.md").read_text()


def part(ref, x0, y0, x1, y1, land=None, side="top"):
    return er.Part(ref, side, box(x0, y0, x1, y1), box(*(land or (x0, y0, x1, y1))))


def bad(*parts, readme=README, remark=mc.ORDER_REMARK):
    """What is wrong, without the open point on JLCPCB's 2.5 mm."""
    return [b for b in er.problems(BOARD, list(parts), readme, remark) if not b.startswith("OPEN")]


def test_the_order_asks_for_routed_edges_rails_and_free_tabs():
    assert er.ordered(README, mc.ORDER_REMARK) and len(mc.ORDER_REMARK) <= 200 and "Use mouse-bite tabs away from connectors and antenna." in mc.ORDER_REMARK
    for words in er.REMARK:
        assert not er.ordered(README.replace(words, ""), mc.ORDER_REMARK.replace(words, ""))
    for words in er.README:
        assert not er.ordered(README.replace(words, ""), mc.ORDER_REMARK)
    assert not er.ordered(README.replace(mc.ORDER_REMARK, "another text"), mc.ORDER_REMARK)


@pytest.mark.parametrize("gap, ok", [(.499, False), (.5, True)])
def test_body_and_land_keep_050_mm_to_our_own_edge(gap, ok):
    assert (not bad(part("C1", 30, gap, 31, gap + 1))) is ok
    assert (not bad(part("C1", 30, 1, 31, 2, land=(30, gap, 31, 2)))) is ok
    assert bad(part("C1", 30, .7, 31, 2), remark=mc.ORDER_REMARK.replace("no V-cut", "V-cut"))         # without the order text it is no case


def test_only_the_connectors_may_be_nearer():
    assert not bad(part("TYPEC1", 7, -1.4, 16, 6)) and not bad(part("J1", -1.8, 9, 4, 22)) and bad(part("TYPEC3", 7, -1.4, 16, 6))
    assert set(er.OVERHANG) == {"TYPEC1", "TYPEC2", "HDMI1", "J1", "TF1"}
    assert len(bad(part("ANT1", 29, .3, 30, .8, land=(29, .4, 30, .8)))) == 2          # no exception for the antenna: body and land


def test_the_25_mm_of_the_terms_stay_open():
    """No page of JLCPCB connects them with its rails. So the parts are listed as an error, also with rails and 0.5 mm."""
    def ask(*parts):
        return [b for b in er.problems(BOARD, list(parts), README) if b.startswith("OPEN")]
    assert not ask(part("C1", 30, 2.5, 31, 4))
    line, = ask(part("C1", 30, 2.49, 31, 4), part("J1", -1.8, 9, 4, 22), part("C2", 30, 10, 31, 11))
    assert "not met by 2 parts" in line and "C1" in line and "J1" in line and "C2" not in line and "JLCPCB has not confirmed it" in line
    text = er.page(BOARD, [part("C1", 30, 2.49, 31, 4)], [], "x")
    assert "not met by 1 parts" in text and "JLCPCB has not confirmed it" in text


def test_the_places_for_a_tab():
    assert er.tabs(BOARD, []) == {"top": [(0, 65)], "bottom": [(0, 65)], "left": [(0, 30)], "right": [(0, 30)]}
    found = er.tabs(BOARD, [part("U1", 30, 1, 35, 5)])
    left, right = found["top"]
    assert left[0] == 0 and right[1] == 65 and 28.7 < left[1] < 28.9 and 36.1 < right[0] < 36.3 and found["bottom"] == [(0, 65)]     # 1.5 mm along the slant
    assert er.tabs(BOARD, [part("ANT1", 29, .3, 30, .8)])["top"][0][1] <= 29 - er.TAB_CLEAR


def test_a_tab_needs_a_straight_piece_of_the_edge():
    """Found by the reviewer: the corners of the board are rounded, and the first table offered them."""
    board = box(0, 0, 65, 30).buffer(-3).buffer(3)
    found = er.tabs(board, [])
    assert found == {"top": [(3, 62)], "bottom": [(3, 62)], "left": [(3, 27)], "right": [(3, 27)]}
    near = er.tabs(board, [part("U1", 7.4, .5, 60, 5)])["top"]                # 2.9 mm of straight edge are left before it, none after it
    assert near == []
    assert er.tabs(board, [part("U1", 7.6, .5, 60, 5)])["top"] == [(3, pytest.approx(6.1, abs=.11))]


def test_the_page_says_so_too():
    text = er.page(BOARD, [part("TF1", 5, 5, 20, 20)], ["TF1"], "x")
    assert "Do not use this table yet: TF1 has no body on record" in text and "Do not use" not in er.page(BOARD, [part("TF1", 5, 5, 20, 20)], [], "x")


def test_a_connector_without_a_body_is_an_error():
    """Its lands alone would leave its opening free for a tab, as TF1's did when its code changed before the board."""
    assert "TF1" in er.unknown(["R1", "TF1"])[0] and not er.unknown(["R1", "U6"])


def test_no_tab_at_the_clear_area_of_the_antenna():
    clear = box(30, 0, 35, 3)
    runs = er.tabs(BOARD, [part("ANT1", 30.2, .3, 30.8, .8)], clear)["top"]
    assert runs[0][1] <= 30 - er.TAB_CLEAR and runs[1][0] >= 35 + er.TAB_CLEAR and len(runs) == 2


def test_the_clear_area_is_that_of_the_antenna_file():
    """5 mm along the edge and 3 mm deep, with the antenna in it, also when it is turned."""
    for rot in (0, 90, 180, 270):
        area = er.antenna_area(30, 10, rot)
        assert area.area == pytest.approx(15) and area.covers(box(29.99, 9.99, 30.01, 10.01))
    a, b, c, d = er.antenna_area(30, 10, 0).bounds
    assert (a, b, c, d) == pytest.approx((29.15, 5.95, 32.15, 10.95))


def test_a_part_that_the_gate_names_is_answered_only_with_both_distances():
    def ask(body, land, ordered=True, text="1 parts within 1.0 mm of the board edge: CW29 0.375 mm"):
        judge = an.Answers(an.ROOT, waived={})
        judge.edge, judge.edge_land, judge.routed = {"CW29": body}, {"CW29": land}, ordered
        return judge("board.edge_clearance", "CW29", text)
    assert ask(.735, .5)[0] and "2.5 mm of JLCPCB's terms stay open" in ask(.735, .5)[1]
    assert not ask(.735, .499)[0] and not ask(.499, .5)[0] and not ask(.735, .5, ordered=False)[0]


def test_it_runs_with_the_other_checks():
    assert "rescope/edge_rails.py" in release.AUDITS and "rescope/edge_rails.py" in layout_report.TOOLS
