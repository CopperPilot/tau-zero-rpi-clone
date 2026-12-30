"""The numbers in docs/fab/electrical/STARTUP.md come from tools/rescope/startup_sim.py."""
import re

import pytest

from rescope import startup_sim as sim
from rescope.make_critical import ROOT, STEM, Design


@pytest.fixture(scope="module")
def spice():
    try:
        return sim.Spice()
    except OSError:
        pytest.skip("no libngspice on this machine")


def run(spice, name):
    return sim.solve(spice, name)


def test_start(spice):
    row = run(spice, "start, nominal")
    assert row["five_up_ms"] == pytest.approx(8.7, abs=.2) and row["ramp_A"] == pytest.approx(.139, abs=.01)
    assert row["dip_V"] == pytest.approx(4.72, abs=.02)
    row = run(spice, "start, fastest slew, 5.355 V, capacitors +20 %")
    assert row["five_up_ms"] == pytest.approx(4.9, abs=.2) and row["ramp_A"] == pytest.approx(.319, abs=.01)


def test_full_load_agrees_with_the_dc_budget(spice):
    from rescope import load_floors
    row = run(spice, "start, then every load to its peak at 20 ms, 4.845 V, lowest limit")
    assert row["five_end_V"] == pytest.approx(load_floors.full_load()["rail_V"], abs=.015) and row["dip_V"] > 4.6


def test_short_on_j1(spice):
    assert run(spice, "short on J1, board idle")["eight_back_ms"] < .1
    assert run(spice, "short on J1, board at its peak, 5.1 V, nominal limits")["eight_back_ms"] == "never"


@pytest.mark.parametrize("base, holds, falls", [(dict(volt=5.1), .7, .8), (dict(sim.LOW, u9_limit=.99), .3, .4)])
def test_load_at_which_the_short_takes_the_board_down(spice, base, holds, falls):
    def low(x):
        d = spice.run(sim.deck(**dict(base, peak=sim.part(x), short_ms=30, c=sim.BIASED, end_ms=34)), ("time", "five"))
        return min(v for t, v in zip(d["time"], d["five"]) if t > .03)
    assert low(holds) > 3.6 > 3.5 > low(falls)


def test_usb_hot_plug(spice):
    """TABLES.md section 2c."""
    step = sim.droop(spice, "1 m cable", 2e-6, load="step")[0]
    assert step == pytest.approx(.2, abs=.03)     # the plot of TI, TPS63802 p25
    for lag in (2e-6, 4e-6):
        assert sim.droop(spice, "1 m cable", lag)[0] > 1.6 and sim.droop(spice, "plugged in directly", lag)[0] > 2.6
        for at_port in (False, True):
            assert sim.droop(spice, "1 m cable", lag, bulk_uF=120, at_port=at_port)[0] <= .33
            assert sim.droop(spice, "plugged in directly", lag, bulk_uF=120, at_port=at_port)[0] > .9


def test_the_hot_plug_dip_is_not_worse_than_the_owner_accepted(spice):
    """Owner decision 3 of 29 Dec: accepted at the size written in TABLES.md section 8 row 6. The 8.2 uF of the model are three CL10A226MP8NUNE (CHANGES.md)."""
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    row = re.search(r"^\| 6 \|.*$", text, re.M)[0]
    volt, us = (float(re.search(rf"at most \*\*([\d.]+) {unit}\*\*", row)[1]) for unit in ("V", "us"))
    assert (volt, us) == sim.ACCEPTED_DROOP == (2.8, 30.)
    got = {(cable, lag): sim.droop(spice, cable, lag) for cable in sim.CABLE for lag in sim.LAGS}
    assert not sim.hot_plug_faults(got) and max(d for d, _ in got.values()) > 2.7 and max(t for _, t in got.values()) > 29     # the limit is the size, not more
    schematic = Design(ROOT / f"hardware/{STEM}.kicad_sch")
    assert {(schematic.code[c], schematic.net[f"{c}.1"]) for c in ("C46", "C47", "C49")} == {("C86295", "+5V1")}


@pytest.mark.parametrize("row, fails", [((2.8, 30.), False), ((2.81, 20.), True), ((2., 30.1), True), ((float("nan"), 1.), True)])
def test_a_worse_dip_fails(row, fails):
    assert bool(sim.hot_plug_faults({"x": row})) is fails


def test_the_script_ends_with_an_error_when_the_dip_is_worse(spice, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["startup_sim.py"])
    monkeypatch.setattr(sim, "CASES", {})
    monkeypatch.setattr(sim, "sweep", lambda s: [(dict(), 4.5, 4.7, 5.)])
    sim.main()
    monkeypatch.setattr(sim, "ACCEPTED_DROOP", (2.7, 30.))
    with pytest.raises(SystemExit, match="plugged in directly.*Accepted are 2.7 V"):
        sim.main()


def test_a_bulk_capacitor_behind_u4_resets_a_board_at_its_peak(spice):
    low = {k: run(spice, k)["five_min_V"] for k in sim.CASES if k.startswith("device attached")}
    assert len(low) == 4
    for name, volt in low.items():
        assert (volt < 3.5) == ("180 uF" in name and "100%" in name), (name, volt)


def test_a_start_does_not_depend_on_the_assumed_numbers(spice):
    """STARTUP.md, row "48 corners"."""
    rows = sim.sweep(spice)
    assert len(rows) == 48 and min(r[1] for r in rows) > 4.5 > sim.HOLD_V and min(r[3] for r in rows) > 5.0


def test_u8_may_start_again_on_the_ramp_and_always_ends_up(spice):
    """TABLES.md 2f. Before +5V has passed 93 % of the plug voltage U8 can stop at 3.5 V and start again. BRINGUP 11.18 allows three starts."""
    rows = sim.first_starts(spice)
    assert len(rows) == 64 and min(r[1] for r in rows) == 1 and 2 <= max(r[1] for r in rows) <= 3
    assert 3.4 < min(r[2] for r in rows) < 3.5 and min(r[3] for r in rows) > 5.0


@pytest.mark.parametrize("percent, holds", [(77, True), (75, False)])
def test_the_efficiency_that_full_load_needs(spice, percent, holds):
    peak = dict(sim.PEAK, core=sim.PEAK["core"] * 80 / percent, three=sim.PEAK["three"] * 80 / percent)
    d = spice.run(sim.deck(**dict(sim.LOW, peak=peak)), ("time", "five"))
    assert (d["five"][-1] > 4.634) == holds


def test_an_inductor_before_u4_needs_a_diode():
    """TABLES.md section 2c, the option of 29 Dec. TI SLVSFJ2B p5: 6 V at VIN."""
    from rescope.choke_option import CABLE, solve
    for cable in (*CABLE, None):
        kw = dict(cable=cable, load_A=0 if cable else .5, dt=1e-9)
        assert solve(**kw)["vin_V"] > 6.5 and solve(**kw, diode=True)["vin_V"] < 5.7
    worst = solve("plugged in directly", 29, sat_A=2.2, henry=8e-6, diode=True, dt=1e-9)
    assert .33 < worst["dip_V"] < .4 and solve("plugged in directly", 29, lag=2e-6, diode=True, dt=1e-9)["dip_V"] < .33


def test_the_start_with_the_larger_c54(spice):
    """78 uF on VDD_SYS and 52 uF on VDD_CPU. Even a rise in 0.05 ms, a time nobody publishes, stays far from the 3.94 V that U8 needs."""
    assert sim.NOMINAL["core"] == pytest.approx(130e-6)
    d = spice.run(sim.deck(**dict(sim.LOW, pmic_ms=6, rail_ms=.05)), ("time", "five"))
    up = next(t for t, v in zip(d["time"], d["five"]) if v > .93 * 4.845)
    assert min(v for t, v in zip(d["time"], d["five"]) if t > up) > 4.4
