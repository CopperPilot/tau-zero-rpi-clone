"""J1 at 0.52 A on copper. A thin track to J1 must fail, and so must a thin +5V1."""
import functools
import json

import pytest
from rea_hardware import routing
from rea_hardware.gates import dc_drop

from rescope import five_volt as fv, j1_case
from rescope.make_critical import ROOT


@functools.lru_cache
def profile():
    return j1_case.current_profile()


def test_the_loads_are_the_largest_of_j1_and_the_rest_of_the_budget():
    case = profile().cases[0]
    amps = case.currents_A
    assert case.role == "required" and case.copper_C == 85
    assert sum(amps["J1_5V"][p] for p in ("J1.1", "J1.12", "J1.23")) == pytest.approx(fv.J1_A) == amps["+5V1"]["U9.B1"]
    # 0.52 A is the whole budget, so TYPEC2 has only its bleeder.
    assert amps["+5V1"]["U4.B1"] == pytest.approx(fv.usb_beside_j1_A() + fv.BLEEDER_A) == .0055
    assert -amps["+5V1"]["U8.6"] == pytest.approx(fv.J1_A + fv.BLEEDER_A + fv.HDMI_A, abs=.001) and amps["GND"]["J1.2"] == pytest.approx(-fv.J1_A)
    assert all(abs(sum(rail.values())) < 1e-9 for rail in amps.values())
    rows = {b.name: b for b in case.budgets}
    for pin in ("J1.1", "J1.12", "J1.23"):
        row = rows["5 V " + pin]
        assert row.available_mV == pytest.approx(193.166, abs=.001) and row.fixed_mV == pytest.approx(28.08)
        assert row.path == {"+5V1": ("R50.1", "U9.B1"), "J1_5V": ("U9.B2", pin), "GND": ("J1.2", "R51.2")}
    assert {"HDMI 55 mA", "USB host 500 mA", "U8 start", "5 V DP40.2"} <= rows.keys()


def test_the_whole_budget_on_the_header():
    case = profile().cases[1]
    amps = case.currents_A
    assert case.role == "required" and all(abs(sum(rail.values())) < 1e-9 for rail in amps.values())
    assert fv.accessory_W(pins_5V=fv.DP40_A) == pytest.approx(fv.budget_W(4.845)) and "J1_5V" not in amps
    assert amps["+5V"]["DP40.2"] + amps["+5V"]["DP40.4"] == pytest.approx(fv.DP40_A) == -sum(a for p, a in amps["GND"].items() if p.startswith("DP40."))
    assert -amps["+5V"]["U6.6"] < fv.EFUSE_MIN_A
    row = {b.name: b for b in case.budgets}["5 V DP40.2"]
    # What is left for the copper between the plug and the pins, both ways.
    assert 40 < row.available_mV - row.fixed_mV < 60


def test_the_case_of_the_pipeline_keeps_its_values():
    case, = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"]
    assert case["name"] == "Simultaneous load" and case["currents_A"]["J1_5V"]["U9.B2"] == pytest.approx(-.0165)


STACK = (ROOT / f"hardware/{j1_case.BOARD.name}").read_text()


def strips(tmp_path, width, last=None):
    """A board with one straight track per net along the contacts of J1's rows, 10 mm apart. ``width`` {net: mm}, 5 mm where not given.
    ``last`` {net: mm} is the width of the last 10 mm alone: from U8.6 to U9.B1 on +5V1."""
    cfg = profile()
    names = ("5 V J1.1", "5 V J1.12", "5 V J1.23")
    case = cfg.cases[0].model_copy(update=dict(budgets=[b for b in cfg.cases[0].budgets if b.name in names],
                                               currents_A={n: cfg.cases[0].currents_A[n] for n in ("+5V1", "J1_5V", "GND")}))
    cfg = dc_drop.Profile(rails={n: cfg.rails[n].model_copy(update=dict(equipotential=[])) for n in case.currents_A}, cases=[case.model_dump()])
    setup = STACK[STACK.index("\t(general"):STACK.index("\t(footprint")]
    out = ['(kicad_pcb (version 20260206) (generator "test")\n' + setup]
    for k, (net, amps) in enumerate(case.currents_A.items()):
        ends = {p for b in case.budgets for p in b.path[net]}
        for i, pin in enumerate(sorted(set(amps) | ends)):
            ref, number = pin.split(".")
            out.append(f'(footprint "t" (layer "F.Cu") (at {10 * i} {10 * k}) (property "Reference" "{ref}" (at 0 0) (layer "F.SilkS"))'
                       f' (pad "{number}" smd rect (at 0 0) (size 0.05 0.05) (layers "F.Cu") (net "{net}")))')
        wide = width.get(net, 5)
        for a, b, mm in ((0, 10 * i - 10, wide), (10 * i - 10, 10 * i, (last or {}).get(net, wide))):
            out.append(f'(segment (start {a} {10 * k}) (end {b} {10 * k}) (width {mm}) (layer "F.Cu") (net "{net}"))')
    path = tmp_path / "strips.kicad_pcb"
    path.write_text("\n".join(out) + "\n)\n")
    strips.cfg = cfg
    return j1_case.check(routing.load(path), cfg)


def test_wide_copper_passes(tmp_path):
    result = strips(tmp_path, {})
    rows = result.metrics["dc_drop"][j1_case.NAME]["budgets"]
    assert result.ok, result.findings
    assert len(rows) == 3 and all(80 < r["margin_mV"] < 165 for r in rows.values()), rows


def test_half_an_ohm_in_the_branch_of_u9_fails(tmp_path):
    """The case of critical.json has 17 mA there and passes it, with J1 at 4.64 V. The round end of the wide track covers 2.5 of the 10 mm."""
    mm = 1.7241e-5 * (1 + .00393 * 65) * 7.5 / (routing.load(j1_case.BOARD).stack.cu_t["F.Cu"] * .5)
    result = strips(tmp_path, {}, {"+5V1": mm})
    rows = result.metrics["dc_drop"][j1_case.NAME]["budgets"]
    assert not result.ok and all(230 < r["path_mV"]["+5V1"] < 300 and r["margin_mV"] < -80 for r in rows.values()), rows


def test_an_unmeasured_row_fails(tmp_path):
    """A return this thin makes the solver give up. No result is not a pass."""
    result = strips(tmp_path, {"GND": .5})
    assert any("unstable" in f.message for f in result.findings) and not result.metrics["dc_drop"][j1_case.NAME]["budgets"]
    assert j1_case.verdict(result, profile()) == 1
    # Neither is a row that is missing without a finding.
    result = strips(tmp_path, {})
    cfg = strips.cfg
    assert j1_case.verdict(result, cfg) == 0
    del result.metrics["dc_drop"][j1_case.NAME]["budgets"]["5 V J1.12"]
    assert result.ok and j1_case.verdict(result, cfg) == 1


@pytest.mark.parametrize("net, mm", [("J1_5V", .02), ("+5V1", .015)])
def test_a_thin_track_fails(net, mm, tmp_path):
    result = strips(tmp_path, {net: mm})
    assert not result.ok and any("5 V J1" in f.where and "margin" in f.message for f in result.findings), result.findings
