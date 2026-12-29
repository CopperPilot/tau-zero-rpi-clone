"""The current model of critical.json and the parts behind it. board.critical judges the voltage margins on the copper."""
import json
from pathlib import Path

import pytest
from rea_hardware import kicad, routing
from rea_hardware.gates import GateResult, critical, mlcc, protection
from rescope import five_volt
from rescope.make_critical import ROOT, STEM

PCB = Path(ROOT) / f"hardware/{STEM}.kicad_pcb"
CFG = critical.Design.model_validate(json.loads((ROOT / "rea/critical.json").read_text()))


def test_physical_current_path():
    """One case with every load on at 85 C. The input current of each rail equals its loads."""
    case, = [c for c in CFG.dc_drop.cases if c.role == "required"]
    assert case.name == "Simultaneous load" and case.copper_C == 85
    amps = case.currents_A
    assert len(CFG.dc_drop.rails) == len(amps) == 14
    assert all(abs(sum(rail.values())) < 1e-9 for rail in amps.values())
    five = amps["+5V"]
    boost = amps["+5V1"]
    assert boost["U4.B1"] == .5055 and boost["U5.B1"] >= .0605 and five["U8.10"] > -boost["U8.6"] and amps["GND"]["R49.2"] == -.0055
    assert -five["U6.6"] >= 1.896  # the ten-layer board took 1.896 A
    budgets = {b.name: b for b in case.budgets}
    # One budget per supply ball, and one per load that names its own limit.
    balls = {f"{p.ref}.{p.num}" for p in routing.load(PCB).pads if p.ref == "UD1" and p.net == "+1V35_VCC_DRAM"}
    assert {name.split()[1] for name in budgets if name.startswith("DRAM ")} == {b for b in balls if b not in ("UD1.M8",)}
    # The balls of the SoC on the same rail have the same least voltage, H p35: 1.283 V. 1.36 V less 3 % (X p11) leaves 36 mV.
    soc = {f"{p.ref}.{p.num}" for p in routing.load(PCB).pads if p.ref == "U1" and p.net == "+1V35_VCC_DRAM"}
    rows = {name.split()[1]: b for name, b in budgets.items() if name.startswith("VCC_DRAM ")}
    assert rows.keys() == soc == {f"U1.L{n}" for n in range(9, 14)}
    for pin, row in rows.items():
        assert row.available_mV == budgets["DRAM UD1.B2"].available_mV == 33 < (1.36 * .97 - 1.283) * 1000
        assert row.path["+1V35_VCC_DRAM"] == ("U2.4", pin) and row.path["GND"] == ("U1.J12", "U2.9")
    rail = amps["+1V35_VCC_DRAM"]
    assert sum(rail[p] for p in soc) == pytest.approx(.69) and sum(a for p, a in rail.items() if p.startswith("UD1.")) == pytest.approx(.31)
    assert len(budgets) >= 54
    host, hdmi = budgets["USB host 500 mA"], budgets["HDMI 55 mA"]
    # From the lowest output of U8 to the 4.75 V of the port.
    assert 190 < host.available_mV < 195 and host.fixed_mV == pytest.approx(.5055 * 54)
    assert all({"+5V1", "GND"} < b.path.keys() for b in (host, hdmi)) and "+5V" in budgets["U8 start"].path


def test_switch_limits_and_capacitors():
    """The switch limits, the capacitors at the switches and the bias loss, on the fitted parts."""
    board, feet = routing.load(PCB), kicad.load_board(PCB).footprints
    result = GateResult("supply", "electrical", "Switches and capacitors")
    result.metrics["dc_drop"] = {}
    protection.check(board, feet, CFG.protection, CFG.dc_drop, result, CFG.supply)
    devices = result.metrics["protection"]["devices"]
    assert set(devices) == {"U4", "U5", "U6", "U9"}
    assert 2.29 < devices["U6"]["min_A"] < 2.30 and 2.96 < devices["U6"]["max_A"] < 2.97 < CFG.supply.source_A
    assert devices["U4"]["min_A"] > .5055 + .039 and devices["U5"]["max_A"] < .5
    assert .52 < devices["U9"]["min_A"] < devices["U9"]["max_A"] < 1.2
    assert devices["U5"]["local"]["U5.B1"]["nominal_uF"] == 10
    caps = GateResult("mlcc", "electrical", "Fitted bias screen")
    mlcc.check(board, feet, CFG.mlcc, caps)
    assert caps.status == "PASS", caps.findings
    scenarios = caps.metrics["mlcc"]["CC7"]["conditions"]
    assert scenarios["bounded"]["effective_uF"] > 1 > scenarios["stress"]["effective_uF"]


def test_shared_supply_timing_uses_fitted_divider():
    """+3V3 from the fitted R40 and R41, over tolerance and temperature, inside the limits of every load."""
    u3 = CFG.feedback["U3"]
    fields = {f.ref: f.fields for f in kicad.load_board(PCB).footprints}
    for ref, row, value in (("R40", u3.upper, 45300), ("R41", u3.lower, 10000)):
        assert (row.ohm, row.lcsc) == (value, fields[ref]["LCSC"]) and row.outside.startswith(ref + ".")
    assert .6 * (1 + 45300 / 10000) == pytest.approx(3.318)
    assert {"Radio VBAT", "Radio IO", "PG", "flash", "enable", "SD", "LPO"} == set(u3.loads)
    no_drop = dict.fromkeys((f"{p.ref}.{p.num}" for p in routing.load(PCB).pads), 0.)
    for load in u3.loads.values():
        out = critical.divider.interval(u3, load, no_drop, no_drop)
        assert (out["min_V"], out["max_V"]) == pytest.approx((3.236, 3.401), abs=.001)  # with bias current and 60 K
        assert load.limits_V[0] < out["min_V"] < out["max_V"] < load.limits_V[1]
        assert out["max_V"] <= five_volt.BUCK_V + .0005 and out["min_V"] < five_volt.BUCK_NOMINAL_V < out["max_V"]  # the 5 V budget counts the same +3V3
    # The least copper to the radio: at most 6.1 mV from U3 to UW1.9 and back, or its reserve is gone and board.critical fails
    radio = u3.loads["Radio VBAT"]
    low = critical.divider.interval(u3, radio, no_drop, no_drop)["min_V"]
    assert radio.reserve_mV == 30 and 1000 * (low - radio.limits_V[0]) - radio.reserve_mV == pytest.approx(6.1, abs=.1)
