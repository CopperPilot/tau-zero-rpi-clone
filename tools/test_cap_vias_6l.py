"""tools/rescope/cap_vias.py and its limits in answers.py: which capacitor may be answered by a row, and which never."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from shapely.geometry import Polygon

from rea_hardware import routing

from rescope import answers as an
from rescope import cap_vias, limits

CASES = json.loads((Path(__file__).parent / "testdata/cap_vias.json").read_text())
GND, IO, CPU, DRAM = "GND", "+3V3_VCC_IO", "+0V9_VDD_CPU", "+1V35_VCC_DRAM"


@pytest.mark.parametrize("rail, uF, net, name", [
    (IO, 1., GND, "decoupling.io.gnd_via_mm"), ("+1V8", .1, GND, "decoupling.io.gnd_via_mm"), (IO, .1, IO, None), ("+3V3", 10., "+3V3", None), ("+3V3", 10., GND, None),
    (CPU, .1, CPU, None), (CPU, .1, GND, None), ("+0V9_VDD_SYS", .1, GND, None), (DRAM, 10., DRAM, None), ("+3V3", None, GND, None)])
def test_only_ground_of_a_small_capacitor_on_a_slow_rail_has_a_limit(rail, uF, net, name):
    assert cap_vias.limit_name(rail, uF, net) == name


def one_pad(monkeypatch, case, planes=(), **change):
    """The way of one pad, on the copper of its net within 6.5 mm (tools/testdata/cap_vias.json, cut from the two boards)."""
    case = {**case, **change}
    ref, net = case["ref"], case["net"]
    fills = [(layer, net, Polygon(shell, holes), False) for layer, shell, holes in case["pours"]]
    board = routing.Board(path=None, copper=case["copper"], pads=[routing.Pad(ref=ref, net=net, **case["pad"])], zones=fills, outline=None, rules={}, stack=None, power_layers=set(planes),
                          tracks=[routing.Track(net, layer, w, (x, y), (u, v)) for layer, w, x, y, u, v in case["tracks"]],
                          vias=[routing.Via(net, *v, layers=(case["copper"][0], case["copper"][-1])) for v in case["vias"]])
    monkeypatch.setattr(cap_vias.decap, "audit", lambda bd: SimpleNamespace(caps=[SimpleNamespace(ref=ref)]))
    return cap_vias.measure(board, fills)[ref, net]


@pytest.mark.parametrize("ref, net, mm", [("CS18", IO, None), ("CS19", IO, None), ("CS17", GND, 1.04), ("C51", "+3.3V", None), ("C62", "+3.3V", 1.82), ("C62", GND, 2.35)])
def test_only_a_via_joined_by_copper_counts(monkeypatch, ref, net, mm):
    """The nearest via of the net was taken, joined or not: CS18 1.72 mm, CS19 4.23 and C51 of the reference 5.03 were none."""
    case, = [c for c in CASES if (c["ref"], c["net"]) == (ref, net)]
    assert one_pad(monkeypatch, case) == (mm and pytest.approx(mm, abs=.01))


def test_a_pour_via_beside_the_pad_needs_a_track_to_it(monkeypatch):
    pad = dict(num="1", x=0., y=0., w=.5, h=.5, rot=0., shape="rect", kind="smd", layers=["F.Cu"])
    case = dict(ref="C1", net=IO, copper=["F.Cu", "In1.Cu", "B.Cu"], pad=pad, vias=[[1.5, 0., .3, .15]], tracks=[],
                pours=[["In1.Cu", [[1, -1], [2, -1], [2, 1], [1, 1]], []]])
    assert one_pad(monkeypatch, case) is None
    assert one_pad(monkeypatch, case, tracks=[["F.Cu", .15, 0., 0., 1.5, 0.]]) == pytest.approx(1.5)
    assert one_pad(monkeypatch, case, tracks=[["B.Cu", .15, 0., 0., 1.5, 0.]]) is None


def test_a_scrap_of_pour_on_a_signal_layer_is_no_plane(monkeypatch):
    """C12 of D (g1, 2d774d7c): its via at 0.30 mm touches 0.1 mm2 of +3V3 on F.Cu and no pour on a plane layer. The gate said 6.24 mm, this script 0.30."""
    pad = dict(num="1", x=0., y=0., w=.3, h=.35, rot=0., shape="rect", kind="smd", layers=["B.Cu"])
    case = dict(ref="C12", net="+3V3", copper=["F.Cu", "In1.Cu", "In4.Cu", "B.Cu"], pad=pad, vias=[[.3, 0., .3, .15]], tracks=[["B.Cu", .17, 0., 0., .3, 0.]],
                pours=[["F.Cu", [[.1, -.15], [.5, -.15], [.5, .15], [.1, .15]], []], ["In4.Cu", [[3, -1], [5, -1], [5, 1], [3, 1]], []]])
    assert one_pad(monkeypatch, case, planes=("In1.Cu", "In4.Cu")) is None
    assert one_pad(monkeypatch, case) == pytest.approx(.3)     # a board without declared planes, as the reference
    on_plane = [["In4.Cu", [[-1, -1], [1, -1], [1, 1], [-1, 1]], []]]
    assert one_pad(monkeypatch, case, planes=("In1.Cu", "In4.Cu"), pours=on_plane) == pytest.approx(.3)


def answer(ref, net, waived):
    out = an.Answers(waived=waived, pcb="none.kicad_pcb")
    out.__dict__["vias"] = ({("CS18", IO): None, ("CS18", GND): .28, ("CS17", IO): .75, ("CS17", GND): 1.04, ("CP10", DRAM): 3.86, ("CP10", GND): .8},
                            {"CS18": (IO, .1), "CS17": (IO, .1), "CP10": (DRAM, 10.)})
    said = out.waiver("board.decoupling", ref, f"{ref} {net} pad has no via contacting refilled copper within 0.7 mm (nearest 9.17 mm)")
    return bool(said and said[0])


def test_a_row_answers_only_its_own_kind_and_only_up_to_its_value():
    ground, every = "decoupling.io.gnd_via_mm", {f"decoupling.{k}.{n}_via_mm": 99. for k in ("io", "bulk") for n in ("supply", "gnd")}
    assert not answer("CS17", GND, {}) and answer("CS17", GND, {ground: 1.05}) and not answer("CS17", GND, {ground: 1.03})
    assert not answer("CS17", IO, every) and not answer("CS18", IO, every)      # the supply side keeps the 0.7 mm, B10 is refused
    assert not answer("CP10", DRAM, every) and not answer("CP10", GND, every)


def test_no_row_for_a_group_of_capacitors_is_in_force():
    """Only rows for one capacitor each: test_cap_rows_6l.py, and row 50 for C54, which cap_vias.py does not read."""
    assert not [name for name in limits.waived() if name.startswith("decoupling.") and name not in {own.limit for own in cap_vias.OWN.values()} | {"decoupling.C54.ball_mm"}]
