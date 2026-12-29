"""U8 and its rail +5V1 on the schematic, and the numbers written about it."""
import json
from pathlib import Path

import pytest

from rescope import five_volt as fv
from rescope.make_critical import ROOT, STEM, Design

SCH = Design(ROOT / f"hardware/{STEM}.kicad_sch")


def on(net):
    return {p for p, n in SCH.net.items() if n == net}


def test_u8_feeds_the_three_switches_and_nothing_else():
    assert on("+5V1") == {"U8.6", "U4.B1", "U5.B1", "R50.1", "C46.1", "C47.1", "C49.1", "CU4.1", "CC7.1", "C50.1", "U9.B1", "U9.A1"}
    assert on("ACC_5V") == {"U9.B2", "C51.1", "C52.1", "J1.1", "J1.12", "J1.23", "DP40.2", "DP40.4", "C3.1", "CC4.1"}
    assert {p for p in on("+5V") if p.split(".")[0] in ("U4", "U5", "U8", "U9", "J1", "DP40", "C3")} == {"U8.10"}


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


@pytest.mark.parametrize("plug,margin", [(4.75, .001), (4.845, .051), (5., .127), (5.1, .174)])
def test_efuse_margin(plug, margin):
    assert fv.solve(plug)["margin_A"] == pytest.approx(margin, abs=.001)


def test_3v3_accessories_reach_the_efuse():
    """0.1 A from a 3.3 V pin is over 0.07 A at the input. It was left out before, and next to a full TYPEC2 it takes the whole margin at 4.845 V."""
    alone, both = fv.solve(4.845, fv.accessory_W(usb=.5)), fv.solve(4.845, fv.accessory_W(usb=.5, pins_3V3=.1))
    assert alone["margin_A"] - both["margin_A"] > .07 and both["margin_A"] < 0
    assert fv.accessory_W(pins_3V3=.1) >= .1 * 3.401 / .96  # the best typical efficiency of the SY8089


@pytest.mark.parametrize("plug", [4.845, 5., 5.1])
def test_accessory_budget(plug):
    """One budget in watts at +5V for TYPEC2, J1 and DP40. However it is divided, U6 keeps a margin and every converter its rating."""
    watts = fv.budget_W(plug)
    assert 2.5 < watts < 5 and fv.solve(plug, watts)["margin_A"] >= fv.MARGIN_A > 0
    assert fv.solve(plug, watts + .1)["margin_A"] < fv.MARGIN_A
    # U9 caps J1 and the 5 V pins of DP40 together, whatever the plug allows. What is over goes to TYPEC2 or the 3.3 V pins.
    assert fv.accessory_W(fv.ACC_A) <= watts + .02
    assert fv.acc_5V_A(plug) == pytest.approx({4.845: .517, 5.: .52, 5.1: .52}[plug], abs=.001)
    amps_3V3 = watts / fv.accessory_W(pins_3V3=1.)
    assert amps_3V3 < fv.BUCK_A - fv.BOARD_3V3_A


@pytest.mark.parametrize("plug", [4.845, 5., 5.1])
def test_u8_carries_the_whole_budget(plug):
    """TYPEC2, J1 and DP40 share the budget. All of it through U8, beside HDMI: under 1.0 A, a junction 32 K over still air at most, L3 far from saturation."""
    amps = fv.u8_load_A(fv.budget_W(plug))
    loss, peak = fv.u8_stress(amps, fv.enable()[0][1])
    assert amps <= .7 * fv.U8_LIMIT_A == .7 and 81 * loss < 32  # 81 K/W: SLVSEU9D p5
    assert 1.2 * peak < 4.5  # p18 asks for 20 %. Murata DFE201612E-R47M: 5.5 A for -30 % L, 4.5 A for +40 K
    # The output may be 1.6 % higher than nominal. The eFuse still has a margin then.
    high = fv.divider(fv.FB_V * (1 + fv.FB_ACC), fv.R50, fv.R51, fv.R_TOL, fv.FB_A, 1)
    assert fv.solve(plug, fv.budget_W(plug) * high / fv.output()[1])["margin_A"] > .01


@pytest.mark.parametrize("plug, least", [(4.845, 4.634), (5., 4.767), (5.1, 4.900)])
def test_lowest_rail_for_the_efuse(plug, least):
    """Below this voltage at U6 the board and its budget take more than the lowest limit. Each plug voltage keeps its rail above it."""
    watts = fv.budget_W(plug)
    need = fv.rail_need_V(watts)
    assert need == pytest.approx(least, abs=.001)
    assert fv.rail_input_A(need, watts) <= fv.EFUSE_MIN_A < fv.rail_input_A(need - .002, watts)
    row = fv.solve(plug, watts)
    assert .015 < row["rail_V"] - need < .06
    # The same model as solve(), but with U8 at its highest output.
    assert .01 < fv.rail_input_A(row["rail_V"], watts) - row["input_A"] < .02


@pytest.mark.parametrize("plug", [4.845, 5., 5.1])
def test_the_floor_holds_with_u8_at_its_highest_output(plug):
    """At the floor for the nominal output, a U8 that is 1.6 to 2.0 % high drew 2.313 A or more against 2.299 A."""
    high, watts = fv.high_under_load(), fv.budget_W(plug)
    assert high / fv.output()[1] == pytest.approx(1.0204, abs=.0001) and fv.output()[1] < high < fv.output()[2]

    def draws(volts, out):
        amps = 2.
        for _ in range(300):
            at_u8, at_pmic = volts - amps * fv.TO_U8_OHM, volts - amps * fv.TO_PMIC_OHM
            amps += .5 * (fv.u8_input(at_u8, fv.PLANNING, out, fv.BLEEDER_A) + (fv.BOARD_W + watts * out / fv.output()[1]) / at_pmic - amps)
        return amps

    assert draws(fv.rail_need_V(watts), high) <= fv.EFUSE_MIN_A < draws(fv.rail_need_V(watts) - .025, high)


def test_j1_and_the_header_share_one_limit():
    """1.5k as at U4: the lowest limit is over the largest load of J1 and DP40 together, the highest under its three contacts of 0.4 A."""
    from rea_hardware.gates import protection
    row = json.loads((ROOT / "rea/protection-6l.json").read_text())["switches"]["U9"]
    limit = protection.Switch.model_validate(row).limits()
    assert limit["min_A"] > fv.ACC_A == .52 and limit["max_A"] < row["ceiling_A"] == pytest.approx(3 * .4)
    # The least budget allows no more than that on J1, and beside a full TYPEC2 only the rest.
    assert fv.budget_W(4.845) / fv.accessory_W(1.) == pytest.approx(fv.ACC_A, abs=.005)
    assert 0 < fv.acc_beside_A() < .03 and fv.accessory_W(fv.PORT_A + fv.acc_beside_A()) <= fv.budget_W(4.845)


def test_budget_grows_with_the_plug_and_covers_a_full_port():
    low, mid, high = map(fv.budget_W, (4.845, 5., 5.1))
    assert fv.accessory_W(usb=.5) < low < mid < high


def test_the_documents_state_the_budget():
    text = " ".join((ROOT / "firmware/BRINGUP.md").read_text().split())
    for plug in (4.845, 5., 5.1):
        assert f"{fv.budget_W(plug):.1f} W" in text
    for amps, factor in ((dict(usb=1.), 5.7), (dict(pins_3V3=1.), 4.3)):
        assert fv.accessory_W(**amps) <= factor and f"{factor:.1f} W" in text, factor
    for plug in (5., 5.1):  # the cap of U9 stands in the table
        assert f"{fv.budget_W(plug):.1f} W | 0.52 A, **{fv.accessory_W(fv.ACC_A):.1f} W**" in text
    assert "Nothing on the board enforces" in text and "0.55 A" not in text
    readme = " ".join((ROOT / "README.md").read_text().split())
    assert f"**{fv.budget_W(4.845):.1f} W**" in readme and "4.845 V" in readme


def test_the_3v3_load_of_the_board_is_the_one_of_the_dc_model():
    case, = json.loads(Path(ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"]
    assert fv.BOARD_3V3_A == pytest.approx(-case["currents_A"]["+3V3"]["L2.2"], abs=.001)


def test_u8_has_its_capacitance_without_the_switch_capacitors():
    """TI SLVSEU9D p5: 7 uF effective at VOUT, 4 uF at VIN. CU4 and CC7 stand at the switches and do not count."""
    need = json.loads(Path(ROOT / "rea/critical.json").read_text())["mlcc"]["requirements"]
    for net, pin, least in (("+5V1", "U8.6", 7.), ("+5V", "U8.10", 4.)):
        rows = [r for r in need.values() if r["nets"][0] == net and r["anchors"][0] == pin]
        assert sum(r["minimum_uF"] for r in rows) >= least and all(r["minimum_rating_V"] >= 10 for r in rows)


def test_every_capacitor_of_u8_has_a_route_limit():
    """Its capacitance only counts near the pin. C45 and C46: waivers 19 and 20. local_power.py refuses to run without one of these rows."""
    routes = json.loads((ROOT / "rea/local-routes-6l.json").read_text())
    need = json.loads(Path(ROOT / "rea/critical.json").read_text())["mlcc"]["requirements"]
    for ref, row in need.items():
        if row["anchors"][0].startswith("U8."):
            limit = routes[f"{row['anchors'][0]}-{ref}.1"]
            assert limit["net"] == row["nets"][0] and limit["max_mm"] == {"C45": 2., "C46": 2., "C47": 3., "C48": 3., "C49": 4.5}[ref]


@pytest.mark.parametrize("name", ["U8.6-C47.1", "U8.10-C48.1", "U8.6-C49.1", "U9.B1-C50.1"])
def test_local_power_refuses_a_missing_route(name, tmp_path):
    from rescope import local_power
    (tmp_path / "rea").mkdir()
    routes = json.loads((ROOT / "rea/local-routes-6l.json").read_text())
    del routes[name]
    (tmp_path / "rea/local-routes-6l.json").write_text(json.dumps(routes))
    (tmp_path / "rea/protection-6l.json").write_text((ROOT / "rea/protection-6l.json").read_text())
    with pytest.raises(ValueError, match="Missing or changed"):
        local_power.measure(root=tmp_path)


def test_no_6v3_capacitor_on_a_5_v_net():
    """+5V reaches 5.36 V from a 5.1 V supply at +5 %."""
    five = {"+5V", "+5V1", "ACC_5V", fv_net("HDMI_5V"), fv_net("USB1_VBUS"), fv_net("TYPEC1_VBUS")}
    parts = {SCH.code[p.split(".")[0]] for p, n in SCH.net.items() if n in five and p.split(".")[0] in SCH.capacitors}
    assert not parts & {"C15525", "C335103"}, parts


def test_l3_lands_are_those_of_murata():
    """Murata J(E)TE243A-0006D-01 p5: 0.8 mm gap, 2.4 mm overall, 1.8 mm wide."""
    lands = json.loads(Path(ROOT / "rea/critical.json").read_text())["land_patterns"]["Murata DFE201612E"]["lands"]
    assert [(r["at"], r["size"]) for r in lands.values()] == [([-.8, 0], [.8, 1.8]), ([.8, 0], [.8, 1.8])]


def fv_net(end):
    return next(n for n in set(SCH.net.values()) if n.endswith("/" + end))


def test_profile_uses_these_numbers():
    d = json.loads(Path(ROOT / "rea/critical.json").read_text())
    five, = [c["currents_A"]["+5V"] for c in d["dc_drop"]["cases"]]
    u8 = d["protection"]["converters"]["U8"]
    assert u8["efficiency"] == fv.PLANNING and u8["output_V"][0] <= fv.output()[0] and u8["output_V"][1] >= fv.output()[2]
    load = fv.USB_A + fv.acc_beside_A()
    # Highest output at the lowest input: more than at 5 V, and at least what the load line takes at its floor.
    assert five["U8.10"] == pytest.approx(fv.u8_input(u8["input_V"], u8["efficiency"], u8["output_V"][1], load), rel=.002)
    assert five["U8.10"] > fv.u8_input(5., fv.PLANNING, usb=load)
    assert d["supply"]["external_A"] >= max(five["U8.10"], fv.u8_input(d["supply"]["bus_floor_V"], fv.PLANNING, usb=load) - 1e-4)


def test_gate_model_of_u8():
    """The converter of the protection gate: its input voltage is proven by its own budget, and U6 keeps 0.0896 A."""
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
    assert guard.switches["U6"].limits()["min_A"] + rail["U6.6"] == pytest.approx(.0896, abs=.0005)
    assert u8.limit_A == 1. and -case["currents_A"]["+5V1"]["U8.6"] < .59
