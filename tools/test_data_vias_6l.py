"""Byte 0 of the DRAM keeps a via difference of 0, whatever the gate allows for the other lines."""
import pytest
from shapely.geometry import box

from rea_hardware import hispeed
from rea_hardware.gates import ddr
from rescope import data_vias

COPPER = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
FACES = pytest.mark.parametrize("face", ["F.Cu", "B.Cu"])


def board(face, vias=None):
    """SoC and DRAM on one face, 22 data lines and two commands. Lines with 2 vias run on the other face in between."""
    vias = {**dict.fromkeys(data_vias.names(0), 2), "DDR_A0": 2} | (vias or {})
    far = "B.Cu" if face == "F.Cu" else "F.Cu"
    stack = hispeed.Stack(copper=COPPER, cu_t=dict.fromkeys(COPPER, .035), gaps=[(.1, 4.), (.6, 4.), (.1, 4.), (.6, 4.), (.1, 4.)])
    segs, holes, pads = [], [], []
    balls = {n: b for byte, row in data_vias.BALLS.items() for n, b in zip(data_vias.names(byte), row, strict=True)}
    for i, (net, ball) in enumerate({**balls, "DDR_A0": "N3", "DDR_A1": "P7"}.items()):
        def track(layer, a, b, y=i):
            segs.append(hispeed.Seg(net, layer, .1, (a, y), (b, y), b - a))
        for ref, x in (("U1", 0), ("UD1", 10)):
            pads.append(ddr.Pad(net, (x, i), {face}, .15, ref, ref == "UD1", ball, land=box(x - .15, i - .15, x + .15, i + .15)))
        if vias.get(net, 0):
            track(face, 0, 3), track(far, 3, 7), track(face, 7, 10)
            holes += [ddr.Via(net, (x, i), .3, ("F.Cu", "B.Cu"), "") for x in (3, 7)]
        else:
            track(face, 0, 10)
    return ddr.BoardDDR(segs, stack, holes, pads, [], list(balls), [("UD1", "K4B4G1646E")], set(balls) | {"DDR_A0", "DDR_A1"})


@FACES
def test_equal_byte_passes_and_the_other_groups_are_only_reported(face):
    got = data_vias.measure(board(face, {"DDR_DM1": 2, "DDR_DQS1_P": 2, "DDR_DQS1_N": 2}))
    assert got["ok"], got["faults"]
    assert {g: d["vias"] for g, d in got["difference"].items()} == {"byte 0": 0, "byte 1": 2, "commands and clock": 2, "ODT and reset": None}
    assert len(got["lines"]["byte 0"]) == len(got["lines"]["byte 1"]) == 11
    assert got["lines"]["byte 1"]["DDR_DM1"] == dict(vias=2, layer_changes=2) and got["lines"]["byte 1"]["DDR_DQ8"]["vias"] == 0


@FACES
@pytest.mark.parametrize("net", data_vias.names(0))
def test_one_line_of_byte_0_without_vias_fails(face, net):
    got = data_vias.measure(board(face, {net: 0}))
    assert not got["ok"] and any(f"{net} 0, the others 2" in f for f in got["faults"])


@FACES
def test_an_extra_via_fails_even_if_the_path_does_not_use_it(face):
    b = board(face)
    b.vias.append(ddr.Via("DDR_DQ3", (1, 3), .3, ("F.Cu", "B.Cu"), ""))
    assert [f.split(" in ")[0] for f in data_vias.measure(b)["faults"]] == ["vias"]


@FACES
def test_vias_that_change_no_layer_do_not_make_a_line_equal(face):
    b, flat = board(face), board(face, dict.fromkeys(data_vias.names(0), 0))
    b.segs = [s for s in b.segs if s.net != "DDR_DQ3"] + [s for s in flat.segs if s.net == "DDR_DQ3"]
    assert [f.split(" in ")[0] for f in data_vias.measure(b)["faults"]] == ["layer changes"]


@FACES
def test_an_open_line_fails(face):
    b = board(face)
    b.segs = [s for s in b.segs if not (s.net == "DDR_DQ5" and s.a[0] == 7)]
    got = data_vias.measure(b)
    assert not got["ok"] and "DDR_DQ5 has no complete path" in got["faults"][0]


@FACES
def test_lines_are_taken_from_the_balls(face):
    """A line with another count cannot leave byte 0 by its name, and a missing DRAM is no pass."""
    b = board(face, {"DDR_DQ8": 0})
    for p in b.pads:
        if p.number == "E3":
            p.net = "DDR_DQ8"
    assert any("DRAM ball E3" in f for f in data_vias.measure(b)["faults"])
    for p in b.pads:
        if p.number == "E3":
            p.net = "GND"
    assert any("DRAM ball E3" in f for f in data_vias.measure(b)["faults"])
    b = board(face)
    b.pads = [p for p in b.pads if not p.dram]
    assert not data_vias.measure(b)["ok"]
