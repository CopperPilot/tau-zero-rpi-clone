"""Each switching converter has its output capacitance at the inductor and its input capacitance at the chip."""
from types import SimpleNamespace

import pytest
from shapely import box

from rea_hardware.routing import Pad, Via
from rescope import converter_caps as cc

LAYERS = ["F.Cu", "B.Cu"]
OUT, SW, IN = "+0V9", "Net-(U2-LX1)", "+5V"


def pins(extra=()):
    """One AXP313A output with its inductor. Chip at x = 0, inductor at 4 and 6, output to x = 40."""
    return [("U2", "18", "LX1_18", SW), ("U2", "17", "VIN1_17", IN), ("LP1", "1", "1_1", SW), ("LP1", "2", "2_2", OUT), ("U2", "16", "DCDC1_16", OUT),
            ("CP4", "1", "", OUT), ("CP4", "2", "", "GND"), ("CP6", "1", "", IN), ("CP6", "2", "", "GND"), *extra]


def design(rows, parts=None):
    nets = {}
    for ref, num, name, net in rows:
        nets.setdefault(net, []).append((ref, num, name))
    base = {"U2": ("AXP313A", "x"), "LP1": ("1uH", "x"), "CP4": ("10uF", "x"), "CP6": ("22uF", "x")}
    return cc.Netlist(nets, base | (parts or {}))


def board(cap_x=8., via=.5):
    def pad(ref, num, net, x, y):
        return Pad(ref, num, net, x, y, .5, .5, 0, "rect", "smd", ["B.Cu"])
    pads = [pad("U2", "18", SW, 0, 0), pad("LP1", "1", SW, 4, 0), pad("LP1", "2", OUT, 6, 0), pad("CP4", "1", OUT, cap_x, 0), pad("CP4", "2", "GND", cap_x, 2),
            pad("U2", "17", IN, 0, -5), pad("CP6", "1", IN, 1.5, -5), pad("CP6", "2", "GND", 1.5, -3)]
    vias = [Via("GND", cap_x, 2 + via, .35, .15)] * bool(via) + [Via("GND", 1.5, -2.5, .35, .15)]
    return SimpleNamespace(pads=pads, tracks=[], vias=vias, copper=LAYERS, span=lambda v: LAYERS)


FILLS = [("B.Cu", OUT, box(5.5, -.5, 40, .5), ""), ("B.Cu", IN, box(-1, -5.5, 5, -4.5), ""), ("B.Cu", "GND", box(-1, 1.5, 40, 3), ""), ("B.Cu", "GND", box(-1, -3.5, 5, -2), "")]


def problems(b, d=None, fills=FILLS):
    return cc.check(b, fills, d or design(pins()), {})[1]


def test_a_capacitor_at_the_inductor_passes():
    rows, bad = cc.check(board(), FILLS, design(pins()), {})
    assert not bad
    assert {(r["converter"], r["side"], r["at"]) for r in rows} == {("LP1 of U2", "out", "LP1.2"), ("U2", "in", "U2.17")}
    assert rows[0]["near"] == [("CP4", pytest.approx(2, rel=.03), 10.)]


def test_a_far_capacitor_a_small_one_and_one_without_a_via_fail():
    assert any("LP1.2" in p and "CP4" in p for p in problems(board(cap_x=30.)))
    assert problems(board(via=0)) and any("0.95" not in p and "via 1.05 mm" in p for p in problems(board(via=1.05), fills=[*FILLS[:2], ("B.Cu", "GND", box(-1, 1.5, 40, 4), ""), FILLS[3]]))
    assert not problems(board(via=.95))
    assert problems(board(), design(pins(), {"CP4": ("1uF", "x")}))


def test_a_cut_in_the_copper_fails():
    split = [("B.Cu", OUT, box(5.5, -.5, 7, .5), ""), ("B.Cu", OUT, box(7.2, -.5, 40, .5), ""), *FILLS[1:]]
    assert any("LP1.2" in p for p in problems(board(), fills=split))


def test_the_input_is_held_at_the_pin():
    b = board()
    b.pads = [p for p in b.pads if (p.ref, p.num) != ("CP6", "1")]
    assert any("U2.17" in p for p in problems(b))


def two_inputs(value):
    """A second input pin 3 mm from the first. CP6 between them is near to both."""
    b, d = board(), design(pins([("U2", "20", "VIN2_20", IN)]), {"CP6": (value, "x")})
    b.pads.append(Pad("U2", "20", IN, 3, -5, .5, .5, 0, "rect", "smd", ["B.Cu"]))
    return problems(b, d)


def test_a_shared_input_capacitor_covers_the_sum_of_its_pins():
    """X-Powers draws 4.7 uF at each VIN, so one part of 4.7 uF does not serve two pins."""
    assert not two_inputs("10uF")
    bad = two_inputs("4.7uF")
    assert len(bad) == 1 and "U2.17" in bad[0] and "U2.20" in bad[0] and "9.4 uF" in bad[0]


@pytest.mark.parametrize("value, x, bad", [("22uF", 1.5, False), ("10uF", 1.5, True), ("22uF", 3.2, True)])
def test_the_input_of_u3_is_held_by_value_and_place(value, x, bad):
    """22 uF as Silergy draws, within 3 mm, whatever the part is called. Until 30 Dec control_paths.py asked for C44 by name, beside C40."""
    rows = [("U3", "4", "IN_4", IN), ("U3", "3", "LX_3", SW), ("L2", "1", "", SW), ("L2", "2", "", OUT), ("C40", "1", "", IN), ("C40", "2", "", "GND"), ("C41", "1", "", OUT), ("C41", "2", "", "GND")]
    d = design(rows, {"U3": ("SY8089AAC", "x"), "L2": ("2.2uH", "x"), "C40": (value, "x"), "C41": ("47uF", "x")})
    b = board()
    names = {("U2", "18"): ("U3", "3"), ("U2", "17"): ("U3", "4"), ("LP1", "1"): ("L2", "1"), ("LP1", "2"): ("L2", "2")}
    for p in b.pads:
        p.ref, p.num = names.get((p.ref, p.num), ({"CP4": "C41", "CP6": "C40"}.get(p.ref, p.ref), p.num))
        if p.ref == "C40":
            p.x = x
    b.vias[-1].x = x
    found = problems(b, d)
    assert bool(found) is bad and all("U3.4" in p for p in found)


def test_converters_come_from_the_netlist_and_an_unknown_chip_fails():
    new = [("U77", "1", "SW_1", "N1"), ("L9", "1", "1_1", "N1"), ("L9", "2", "2_2", "+9V"), ("C9", "1", "", "+9V"), ("C9", "2", "", "GND")]
    d = design(pins(new), {"U77": ("NEW123", "x"), "L9": ("1uH", "x"), "C9": ("22uF", "x")})
    assert [c.name for c in cc.converters(d)] == ["LP1 of U2", "L9 of U77"]
    assert any("U77" in p and "NEW123" in p for p in problems(board(), d))


def test_an_inductor_between_two_supplies_is_said_not_skipped():
    d = design(pins([("L8", "1", "", IN), ("L8", "2", "", OUT)]), {"L8": ("1uH", "x")})
    assert any("L8" in p for p in problems(board(), d))


def test_the_converters_of_this_board():
    d = cc.netlist(next((cc.ROOT / "hardware").glob("tau-zero*.kicad_sch")))
    assert {c.name: (c.starts, c.output) for c in cc.converters(d)} == {
        "LP1 of U2": (["LP1.2"], "+0V9_VDD_SYS"), "LP2 of U2": (["LP2.2"], "+0V9_VDD_CPU"), "LP3 of U2": (["LP3.2"], "+1V35_VCC_DRAM"),
        "L2 of U3": (["L2.2"], "+3V3"), "L3 of U8": (["U8.6"], "+5V1"), "LW1 of UW1": (["LW1.2"], "/Wi-Fi BT AP6212/WL_BUCK_OUT")}
    assert {c.chip: c.inputs for c in cc.converters(d)} == {"U2": ["U2.2", "U2.17", "U2.20"], "U3": ["U3.4"], "U8": ["U8.10"], "UW1": ["UW1.9"]}


def test_effective_capacitance_takes_the_losses_that_the_makers_name():
    """CYW43438 p74 note 2: tolerance, bias, temperature, ageing. Not the loss at a small signal, which pdn.py has."""
    curves = cc.curves()
    assert cc.effective("4.7uF", "C368809", 1.45, curves) == pytest.approx(2.54, abs=.01)
    assert 2 * cc.effective("22uF", "C86295", 5.25, curves) == pytest.approx(8.4, abs=.05)
    assert cc.effective("22uF", "C0", 5.25, curves) is None


def test_every_converter_of_the_layout():
    from rea_hardware import routing
    pcb = next((cc.ROOT / "hardware").glob("*.kicad_pcb"))
    rows, bad = cc.check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb), cc.netlist(pcb.with_suffix(".kicad_sch")), cc.curves())
    assert len(rows) == 12 and not bad, bad
