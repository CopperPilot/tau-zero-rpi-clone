"""+5V against the lowest eFuse limit at each of the three plug voltages. One of them alone would let too much copper pass."""
import functools
import json

import pytest
from rea_hardware import routing
from rea_hardware.gates import dc_drop

from rescope import five_volt as fv, limits, rail_case
from test_j1_case_6l import layout


@functools.lru_cache
def profile():
    return rail_case.current_profile()


def test_every_plug_voltage_has_its_budget_and_floor():
    rows = rail_case.allowances()
    assert {p: (r["budget_W"], r["floor_V"]) for p, r in rows.items()} == {4.845: (2.9, 4.636), 5.: (3.2, 4.769), 5.1: (3.5, 4.902)}
    # With U8 at its nominal output and +3V3 at 3.318 V these were 95.6 and 117.21 mV.
    assert (rows[5.1]["U8_mV"], rows[5.1]["PMIC_mV"]) == (59.6, 81.21)
    # Copper from the plug to U8 and to the PMIC, both ways: what is left after the contacts of the plug and U6.
    assert min(rows, key=lambda p: rows[p]["U8_mV"]) == min(rows, key=lambda p: rows[p]["PMIC_mV"]) == 5.1
    for plug, r in rows.items():
        spent = fv.EFUSE_MIN_A * (fv.CONTACT_OHM + fv.EFUSE_OHM)
        assert r["U8_mV"] == pytest.approx(1000 * (plug - r["floor_V"] - spent + fv.EFUSE_MIN_A * fv.TO_U8_OHM), abs=.01)
        assert r["U8_mohm"] == pytest.approx(r["U8_mV"] / fv.EFUSE_MIN_A, abs=.01)


def test_the_cases_carry_the_lowest_efuse_limit():
    """At the floor the board takes the limit. Less copper than allowed means a higher voltage and so less current."""
    cases = profile().cases
    assert [c.name for c in cases] == [f"{p} V, budget on {pins} pins" for p in ("4.845", "5.0", "5.1") for pins in ("5 V", "3.3 V")]
    for case in cases:
        amps = case.currents_A
        assert case.role == "required" and case.copper_C == 85 and all(abs(sum(rail.values())) < 1e-9 for rail in amps.values())
        assert -amps["+5V"]["U6.6"] == amps["GND"]["TYPEC1.A1B12"] == pytest.approx(fv.EFUSE_MIN_A, abs=.002)
        assert {next(iter(set(b.path["+5V"]) - {"U6.6"})) for b in case.budgets} == {"U8.10", "U2.2", "U2.17", "U2.20", "U3.4", "U10.6"}
        assert all(b.path["GND"][1] == "TYPEC1.A1B12" for b in case.budgets)
    full, buck = (c.currents_A["+5V"] for c in cases[-2:])
    assert full["U8.10"] > buck["U8.10"] + .6 and buck["U3.4"] > full["U3.4"] + .6


def simple():
    """The cases on a test board: ground carries only what comes back from U2, U3, U8 and U10, and the plug is one contact."""
    cases = []
    for case in profile().cases:
        five = case.currents_A["+5V"]
        back = {cold: -sum(a for p, a in five.items() if p.startswith(ref)) for ref, cold in (("U2.", "U2.21"), ("U3.", "U3.2"), ("U8.", "U8.8"), ("U10.", "U10.3"))}
        cases.append(case.model_copy(update=dict(currents_A={**case.currents_A, "GND": {**back, "TYPEC1.A1B12": -five["U6.6"]}})).model_dump())
    rails = {n: r.model_copy(update=dict(equipotential=[])) for n, r in profile().rails.items()}
    return dc_drop.Profile(rails=rails, cases=cases)


def solved(tmp_path, width):
    """Copper drop of the U8 row in every case with these widths, and the verdict. The case with the most on U8 decides."""
    cfg = simple()
    path = layout(tmp_path, cfg.cases[-2], {"+5V": width})
    result = rail_case.check(routing.load(path), cfg)
    rows = result.metrics["dc_drop"]
    return {n: r["budgets"].get("U8.10") for n, r in rows.items()}, result, rail_case.verdict(result, cfg)


def test_copper_that_passes_at_4v845_and_fails_at_5v1_fails(tmp_path):
    """The planted resistance is between the two allowances."""
    allowed = {p: r["U8_mV"] for p, r in rail_case.allowances().items()}
    want = (allowed[4.845] + allowed[5.1]) / 2
    name = "5.1 V, budget on 5 V pins"
    wide = 2.
    for _ in range(4):
        rows, result, code = solved(tmp_path, wide)
        part = rows[name]["path_mV"]
        wide *= part["+5V"] / (want - (sum(part.values()) - part["+5V"]))
    rows, result, code = solved(tmp_path, wide)
    assert rows["4.845 V, budget on 5 V pins"]["margin_mV"] > 0 > rows[name]["margin_mV"], rows
    assert not result.ok and code == 1 and any(f.where.startswith(name) for f in result.findings)


def test_wide_copper_passes_and_a_missing_case_does_not(tmp_path):
    rows, result, code = solved(tmp_path, 5)
    assert code == 0, result.findings
    del result.metrics["dc_drop"][profile().cases[-1].name]
    assert rail_case.verdict(result, profile()) == 1


def test_it_is_part_of_the_release_gate_and_of_the_limits():
    from check_design import AUDITS
    assert ["rescope/rail_case.py"] in AUDITS
    now = limits.current()
    for plug, r in rail_case.allowances().items():
        for key, sense in (("budget_W", "min"), ("floor_V", "min"), ("U8_mV", "max"), ("U8_mohm", "max"), ("PMIC_mV", "max"), ("PMIC_mohm", "max")):
            assert now[f"rail_case.{plug} V.{key}"] == dict(value=r[key], sense=sense)
    old = json.loads(limits.BASELINE.read_text())
    now["rail_case.5.1 V.U8_mV"] = dict(value=now["rail_case.5.1 V.U8_mV"]["value"] + 1, sense="max")
    assert [r[0] for r in limits.failures(old, now)] == ["rail_case.5.1 V.U8_mV"]
