"""Drafts B28 to B31: a row for the supply via of exactly one capacitor each, CS19, CS13, CD11 and CC6. Read by cap_vias.py and answers.py.

The copper is cut from board h13 (tools/testdata/cap_rows.json). Every fault is planted on it."""
import copy
import json
from pathlib import Path

import pytest
from shapely.geometry import Polygon

from rea_hardware import routing

from rescope import answers as an
from rescope import cap_vias, limits

CASES = {c["ref"]: c for c in json.loads((Path(__file__).parent / "testdata/cap_rows.json").read_text())}
ROWS = {"CS19": ("decoupling.CS19.ball_way_mm", 1.5), "CS13": ("decoupling.CS13.supply_via_mm", 1.3), "CD11": ("decoupling.CD11.supply_via_mm", 1.), "CC6": ("decoupling.CC6.supply_via_mm", 1.1)}
ALL = {name: value for name, value in ROWS.values()}


def said(ref, waived, edit=None, net=None, of=None):
    """The answer to the gate's finding on the supply pad of ref, on the copper of case of, after edit(case)."""
    case = copy.deepcopy(CASES[of or ref])
    if edit:
        edit(case)
    layers, name = case["copper"], net or case["net"]
    fills = [(layer, case["net"], Polygon(shell, holes), False) for layer, shell, holes in case["pours"]]
    board = routing.Board(path=None, copper=layers, zones=fills, outline=None, rules={}, stack=None, power_layers=set(case["planes"]),
                          pads=[routing.Pad(**{"net": case["net"], **p}) for p in case["pads"]],
                          tracks=[routing.Track(case["net"], layer, w, (x, y), (u, v)) for layer, w, x, y, u, v in case["tracks"]],
                          vias=[routing.Via(case["net"], *v, layers=(layers[0], layers[-1])) for v in case["vias"]])
    judge = an.Answers(waived=waived, pcb="none.kicad_pcb")
    judge.__dict__.update(board=board, fills=fills, values={ref: case["value"]}, vias=({}, {}))
    out = judge.waiver("board.decoupling", ref, f"{ref} {name} pad has no via contacting refilled copper within 0.7 mm (nearest 4.65 mm)")
    return bool(out and out[0])


def pad(case, name):
    return next(p for p in case["pads"] if f"{p['ref']}.{p['num']}" == name)


def supply(case):
    return next(p for p in case["pads"] if p["ref"] == case["ref"])


@pytest.mark.parametrize("ref", ROWS)
def test_the_row_answers_h13_and_nothing_does_without_it(ref):
    name, value = ROWS[ref]
    assert said(ref, {name: value})
    assert not said(ref, {}) and not said(ref, {k: v for k, v in ALL.items() if k != name})


@pytest.mark.parametrize("ref, least, short", [("CS19", 1.5, 1.4), ("CS13", 1.28, 1.26), ("CD11", .98, .96), ("CC6", 1.05, 1.04)])
def test_only_up_to_its_value(ref, least, short):
    assert said(ref, {ROWS[ref][0]: least}) and not said(ref, {ROWS[ref][0]: short})


@pytest.mark.parametrize("ref", ROWS)
def test_no_other_capacitor_on_the_same_copper(ref):
    """Another capacitor in the same place, with the same distances, keeps the 0.7 mm, even when somebody writes a row for it."""
    def renamed(case):
        supply(case)["ref"] = case["ref"] = "CS16"
    every = ALL | {"decoupling.CS16.supply_via_mm": 99., "decoupling.CS16.ball_way_mm": 99., "decoupling.supply_via_mm": 99.}
    assert not said("CS16", every, renamed, of=ref)


@pytest.mark.parametrize("ref", ROWS)
def test_no_other_pad_and_no_smaller_or_missing_capacitor(ref):
    assert not said(ref, ALL, net="GND")
    assert not said(ref, ALL, lambda c: c.update(value="10nF")) and not said(ref, ALL, lambda c: c.update(value="?"))
    assert not said(ref, ALL, lambda c: c["pads"].remove(supply(c)))
    assert not said(ref, ALL, lambda c: c.update(net="+1V2"), net="+1V2")


@pytest.mark.parametrize("ref", ROWS)
def test_the_pin_it_serves_has_to_be_there_and_near(ref):
    ball = CASES[ref]["ball"]
    assert not said(ref, ALL, lambda c: c["pads"].remove(pad(c, ball)))
    assert not said(ref, ALL, lambda c: pad(c, ball).update(x=supply(c)["x"] + 3.1, y=supply(c)["y"]))


@pytest.mark.parametrize("ref", ROWS)
def test_a_way_that_is_cut_is_no_way(ref):
    def without_vias(case):
        case["vias"] = []

    def without_the_copper_at_the_pad(case):
        s = supply(case)
        layer = s["layers"][0]
        case["tracks"] = [t for t in case["tracks"] if t[0] != layer]
        case["pours"] = [p for p in case["pours"] if p[0] != layer]
    assert not said(ref, ALL, without_vias) and not said(ref, ALL, without_the_copper_at_the_pad)


def test_cs19_keeps_its_own_via_within_0_7_mm():
    """The way to the ball alone does not hold the row: the guide asks one supply via for each capacitor."""
    def farther(case):      # the same way in length, its via 0.75 mm from the pad and under the ball's side
        s = supply(case)
        x, y = s["x"], s["y"]
        case["vias"], case["pours"] = [[x + .75, y, .3, .15]], []
        case["tracks"] = [["B.Cu", .13, x, y, x + .75, y], ["F.Cu", .13, x + .75, y, x + .85, y]]
        pad(case, "U1.E18").update(x=x + .85, y=y)

    def near(case):
        farther(case)
        case["vias"][0][0] -= .1
    assert not said("CS19", ALL, farther) and said("CS19", ALL, near)


def test_cs19_a_detour_counts_in_full():
    """The ball stays 0.43 mm away in a straight line, the copper goes 1.7 mm."""
    def detour(case):
        s, e = supply(case), pad(case, "U1.E18")
        x, y, a = s["x"], s["y"], s["x"] - .6
        case["vias"], case["pours"] = [[a, y, .3, .15]], []
        case["tracks"] = [["B.Cu", .13, x, y, a, y], ["F.Cu", .13, a, y, a - .3, y], ["F.Cu", .13, a - .3, y, a - .3, e["y"]], ["F.Cu", .13, a - .3, e["y"], e["x"], e["y"]]]
    assert not said("CS19", ALL, detour) and said("CS19", {ROWS["CS19"][0]: 2.6}, detour)


def test_the_rows_in_force_are_cs13_cs19_and_c54_only():
    assert {name for name in limits.waived() if name.startswith("decoupling.")} == {ROWS["CS13"][0], ROWS["CS19"][0], "decoupling.C54.ball_mm"}
    for ref, uF in (("CS13", .1), ("CD11", .1), ("CC6", .1), ("CS19", 1.), ("CS18", .1)):
        assert cap_vias.limit_name("+3V3", uF, "+3V3") is None, ref       # the group limits of draft B11 do not reach them


@pytest.mark.parametrize("gap, joined", [(0., True), (.06, False)])
def test_the_way_is_measured_along_the_copper(gap, joined):
    """1 mm on the back, a via, 0.8 and 0.6 mm at a right angle and a slanted 1.0 mm on the front: 3.4 mm. A gap of 0.06 mm in the track is no way."""
    net, layers = "+1V8", ["F.Cu", "B.Cu"]
    end = [routing.Pad(ref=r, num="1", net=net, x=x, y=y, w=.2, h=.2, rot=0., shape="rect", kind="smd", layers=[side]) for r, x, y, side in (("C1", 0., 0., "B.Cu"), ("U1", 2.4, 1.4, "F.Cu"))]
    points = [("B.Cu", (0., 0.), (1. - gap - (.1 + .15 if gap else 0.), 0.)), ("F.Cu", (1., 0.), (1.8, 0.)), ("F.Cu", (1.8, 0.), (1.8, .6)), ("F.Cu", (1.8, .6), (2.4, 1.4))]
    board = routing.Board(path=None, copper=layers, pads=end, tracks=[routing.Track(net, layer, .1 if not gap else .2, a, b) for layer, a, b in points], vias=[routing.Via(net, 1., 0., .3, .15)],
                          zones=[], outline=None, rules={}, stack=None)
    mm = cap_vias.way(board, [], *end, reach=3.)
    assert mm == pytest.approx(3.4, abs=.12) if joined else mm == float("inf")
