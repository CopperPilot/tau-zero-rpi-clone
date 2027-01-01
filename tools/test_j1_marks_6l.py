"""The warnings beside J1 are printed on the board (R6.15). The other cases move or spoil planted marks, without a board."""
import copy

import pytest
from rescope import j1_marks


def test_the_three_warnings_are_on_this_board():
    bad = [r for r in j1_marks.judge(j1_marks.read(j1_marks.BOARD)) if not r[-1]]
    assert not bad, "\n".join(f"{mark}: {what}: {value} (limit: {limit})" for mark, what, limit, value, _ in bad)


def box(x, y, u, v):
    return [[x, y], [u, y], [u, v], [x, v]]


def planted():
    """J1 with pad 1 at y 4 and pad 24 at y 16, a part beside it on the front."""
    def text(words, ink):
        return {"ref": None, "face": "F", "text": words, "visible": True, "mirrored": False, "height": 1.0, "width": 1.0, "line": .15, "knockout": False, "ink": [ink]}

    return {"outline": [box(0, 0, 40, 20)],
            "bodies": [{"ref": "J1", "face": "F", "drawn": [], "yard": [box(0, 2, 4, 18)]}, {"ref": "R1", "face": "F", "drawn": [box(20, 9, 22, 11)], "yard": [box(19, 8, 23, 12)]},
                       {"ref": "TP1", "face": "F", "drawn": [], "yard": [box(5, 3, 6, 5)]}],
            "openings": [{"pad": "J1.1", "face": "F", "ink": [box(3, 3.9, 4, 4.1)]}, {"pad": "R1.1", "face": "F", "ink": [box(20, 9, 21, 11)]}],
            "j1": {"1": {"net": "ACC_5V", "xy": [3.5, 4]}, "23": {"net": "ACC_5V", "xy": [3.5, 15.5]}, "24": {"net": "GND", "xy": [3.5, 16]}},
            "texts": [text("NOT ORANGE PI", box(5, 6, 6, 14)), text("1 +5V", box(4.2, 3, 6, 4)), text("24 GND", box(4.2, 15, 6, 16))]}


def failed(seen):
    return {(mark, what) for mark, what, _, _, ok in j1_marks.judge(seen) if not ok}


def test_good_marks_pass_on_either_face():
    seen = planted()
    assert failed(seen) == set()
    for t in seen["texts"]:
        t.update(face="B", mirrored=True)
    assert failed(seen) == set()


@pytest.mark.parametrize("change, what", [
    ({"text": "NOT ORANGE"}, "printed"), ({"visible": False}, "printed"), ({"mirrored": True}, "face"), ({"face": "B"}, "face"),
    ({"height": .8}, "letters"), ({"line": .12}, "letters"), ({"knockout": True}, "letters"), ({"ink": [box(5, -1, 6, 7)]}, "on the board"),
    ({"ink": []}, "on the board"), ({"ink": [box(18, 10.9, 20.5, 12)]}, "under a part"), ({"ink": [box(4.1, 3.9, 5, 9)]}, "nearest pad opening"),
    ({"ink": [box(7.1, 6, 8, 14)]}, "distance to J1")])
def test_a_spoiled_warning_fails(change, what):
    seen = planted()
    seen["texts"][0].update(change)
    assert (j1_marks.WARNING, what) in failed(seen)


def test_a_part_counts_with_its_courtyard_when_its_drawing_is_only_a_dot():
    """UW1 has three small circles on its Fab layer. A mark under the module used to pass."""
    seen = planted()
    seen["bodies"].append({"ref": "UW1", "face": "F", "drawn": [box(30, 2, 30.5, 2.5)], "yard": [box(4.5, 5, 32, 19)]})
    assert failed(seen) == {(j1_marks.WARNING, "under a part"), ("24 GND", "under a part")}


def test_a_mark_that_is_there_twice_fails():
    seen = planted()
    seen["texts"].append(copy.deepcopy(seen["texts"][0]))
    assert (j1_marks.WARNING, "printed") in failed(seen)


def test_the_ends_must_not_be_swapped_and_the_nets_must_fit():
    seen = planted()
    one, last = seen["texts"][1:]
    one["ink"], last["ink"] = last["ink"], one["ink"]
    assert failed(seen) == {("1 +5V", "distance to J1.1"), ("24 GND", "distance to J1.24")}
    seen = planted()
    seen["j1"]["1"]["net"], seen["j1"]["24"]["net"] = "GND", "ACC_5V"
    assert failed(seen) == {("1 +5V", "J1.1"), ("24 GND", "J1.24")}
    seen["j1"] = {}
    assert {("1 +5V", "J1.1"), ("24 GND", "J1.24")} <= failed(seen)


def sockets():
    """TYPEC1 and TYPEC2 side by side, a mounting hole left of TYPEC1."""
    words = lambda name, ink: {**planted()["texts"][0], "text": name, "ink": [ink]}
    return {"outline": [box(0, 0, 40, 20)], "j1": {},
            "bodies": [{"ref": "TYPEC1", "face": "F", "drawn": [], "yard": [box(10, 0, 19, 7)]}, {"ref": "TYPEC2", "face": "F", "drawn": [], "yard": [box(24, 0, 33, 7)]}],
            "openings": [*({"pad": f"{ref}.", "face": "F", "ink": [box(x, y, x + 2, y + 2)]} for ref, x, y in (("H1", 3, 2), ("H2", 36, 2), ("H3", 3, 16), ("H4", 36, 16))),
                         {"pad": "TYPEC1.1", "face": "F", "ink": [box(10, 6, 11, 7)]}],
            "texts": [words("PWR", box(11, 7.5, 14, 8.5)), words("USB", box(25, 7.5, 28, 8.5))]}


def wrong(seen):
    return {(mark, what) for mark, what, _, _, ok in j1_marks.judge_sockets(seen) if not ok}


def test_the_two_usb_sockets_are_named_on_this_board():
    """Power only into TYPEC1: both sockets look alike, so the words are on the board from h15g on."""
    bad = [r for r in j1_marks.judge_sockets(j1_marks.read(j1_marks.BOARD)) if not r[-1]]
    assert not bad, "\n".join(f"{mark}: {what}: {value} (limit: {limit})" for mark, what, limit, value, _ in bad)


def test_good_socket_names_pass_and_swapped_ones_fail():
    seen = sockets()
    assert wrong(seen) == set()
    one, two = seen["texts"]
    one["ink"], two["ink"] = two["ink"], one["ink"]
    assert wrong(seen) == {("PWR", "distance to TYPEC1"), ("USB", "distance to TYPEC2")}


@pytest.mark.parametrize("change, what", [
    ({"text": "POWER"}, "printed"), ({"face": "B", "mirrored": True}, "on the socket's face"), ({"height": .8}, "letters"), ({"ink": [box(20.2, 1, 23.2, 2)]}, "distance to TYPEC1"),
    ({"ink": [box(6.5, 2, 9.5, 3)]}, "distance to a mounting hole"), ({"ink": [box(12, 5, 15, 6)]}, "under a part")])
def test_a_spoiled_socket_name_fails(change, what):
    seen = sockets()
    seen["texts"][0].update(change)
    assert ("PWR", what) in wrong(seen)


def test_a_missing_socket_fails():
    seen = sockets()
    seen["bodies"] = seen["bodies"][1:]
    assert ("PWR", "distance to TYPEC1") in wrong(seen)


@pytest.mark.parametrize("gone", [["H1"], ["H4"], ["H1", "H2", "H3", "H4"]])
def test_a_mounting_hole_that_is_not_found_fails(gone):
    """Without the hole there is no distance, and that is no pass."""
    seen = sockets()
    seen["openings"] = [p for p in seen["openings"] if p["pad"].split(".")[0] not in gone]
    assert wrong(seen) == {("PWR", "distance to a mounting hole"), ("USB", "distance to a mounting hole")}
