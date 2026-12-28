"""U8 and its rail +5V1 on the schematic, and the numbers written about it."""
import json
from pathlib import Path

import pytest

from rescope import five_volt as fv
from rescope.make_critical import ROOT, STEM, Design

SCH = Design(ROOT / f"hardware/{STEM}.kicad_sch")


def on(net):
    return {p for p, n in SCH.net.items() if n == net}


def test_u8_feeds_the_two_switches_and_nothing_else():
    assert on("+5V1") == {"U8.6", "U4.B1", "U5.B1", "R50.1", "C46.1", "C47.1", "CU4.1", "CC7.1"}
    assert {p for p in on("+5V") if p.split(".")[0] in ("U4", "U5", "U8")} == {"U8.10"}


def test_u8_pins_follow_the_data_sheet():
    """SLVSEU9D Table 7-1. MODE to GND is PFM: no reverse current."""
    assert on("Net-(U8-L1)") == {"U8.9", "L3.1"} and on("Net-(U8-L2)") == {"U8.7", "L3.2"}
    assert on("Net-(U8-FB)") == {"U8.4", "R50.2", "R51.1"} and on("Net-(U8-EN)") == {"U8.1", "R52.2", "R53.1"}
    assert {"U8.2", "U8.3", "U8.8", "R51.2", "R53.2"} <= on("GND") and SCH.net["R52.1"] == "+5V"
    assert SCH.net["U8.5"].startswith("unconnected-")
    assert {r: SCH.code[r] for r in ("U8", "L3", "R50", "R51", "R52", "R53")} == {
        "U8": "C2845237", "L3": "C668312", "R50": "C852949", "R51": "C852211", "R52": "C273283", "R53": "C106225"}


def test_output_fits_both_ports():
    low, nominal, high = fv.output()
    assert nominal == pytest.approx(5.045)
    assert low - fv.USB_A * fv.SWITCH_OHM > 4.75 + .1 and low - fv.HDMI_A * fv.SWITCH_OHM > 4.8 + .1 and high < 5.25


def test_u8_stays_on_over_the_whole_input_range():
    on_v, off_v = fv.enable()
    assert off_v[1] < on_v[1] < fv.solve(4.75)["u8_V"]


@pytest.mark.parametrize("plug,margin,spare", [(4.75, .004, 0.), (4.845, .053, .05), (5., .13, .12), (5.1, .176, .17)])
def test_efuse_margin(plug, margin, spare):
    assert fv.solve(plug)["margin_A"] == pytest.approx(margin, abs=.001) and fv.spare(plug) == pytest.approx(spare, abs=.01)


def test_shared_budget():
    """The TYPEC2 device, J1 and DP40 together: 0.55 A from a source of 4.845 V, however it is divided."""
    text = " ".join((ROOT / "firmware/BRINGUP.md").read_text().split())
    assert "share **0.55 A**" in text and "**0.05 A**" in text
    for usb in (0., .1, .25, .5):
        assert fv.solve(4.845, .55 - usb, usb=usb + .0055)["margin_A"] > 0


def test_profile_uses_these_numbers():
    d = json.loads(Path(ROOT / "rea/critical.json").read_text())
    five, = [c["currents_A"]["+5V"] for c in d["dc_drop"]["cases"]]
    u8 = d["protection"]["converters"]["U8"]
    assert u8["efficiency"] == fv.PLANNING and u8["output_V"][0] <= fv.output()[0] and u8["output_V"][1] >= fv.output()[2]
    # Highest output at the lowest input: more than at 5 V, and at least what the load line takes at its floor.
    assert five["U8.10"] == pytest.approx(fv.u8_input(u8["input_V"], u8["efficiency"], u8["output_V"][1]), abs=1e-4)
    assert five["U8.10"] > fv.u8_input(5., fv.PLANNING)
    assert d["supply"]["external_A"] >= max(five["U8.10"], fv.u8_input(d["supply"]["bus_floor_V"], fv.PLANNING))


def test_gate_model_of_u8():
    """The converter of the protection gate: its input voltage is proven by its own budget, and U6 keeps 0.125 A."""
    from rea_hardware.gates.protection import Profile
    d = json.loads(Path(ROOT / "rea/critical.json").read_text())
    guard, (case,) = Profile.model_validate(d["protection"]), d["dc_drop"]["cases"]
    u8, budgets = guard.converters["U8"], {b["name"]: b for b in case["budgets"]}
    assert all(p.chain[0] == "U6" and p.chain[1] == "U8" for p in guard.paths.values())
    assert u8.input_V <= guard.supply_V - budgets[u8.input_budget]["available_mV"] / 1000 < u8.input_V + 1e-5
    for name, path in guard.paths.items():
        assert budgets[name]["available_mV"] == pytest.approx((u8.output_V[0] - path.min_V) * 1000)
    rail = case["currents_A"]["+5V"]
    assert guard.external_A() == pytest.approx(rail["U8.10"], abs=1e-9)
    assert guard.switches["U6"].limits()["min_A"] + rail["U6.6"] == pytest.approx(.125, abs=.0005)
    assert u8.limit_A == 1. and -case["currents_A"]["+5V1"]["U8.6"] < .57
