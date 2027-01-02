"""The numbers in docs/fab/electrical/STARTUP.md come from tools/rescope/startup_sim.py."""
import re

import pytest

from rescope import startup_sim as sim, waiver_rows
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
    monkeypatch.setattr(sim, "sweep", lambda s, **k: [START | dict(corner=dict(caps=c)) for c in ("nominal", "low")])
    sim.main()
    monkeypatch.setattr(sim, "ACCEPTED_DROOP", (2.7, 30.))
    with pytest.raises(SystemExit, match="plugged in directly.*Accepted are 2.7 V"):
        sim.main()


def test_a_bulk_capacitor_behind_u4_resets_a_board_at_its_peak(spice):
    low = {k: run(spice, k)["five_min_V"] for k in sim.CASES if k.startswith("device attached")}
    assert len(low) == 4
    for name, volt in low.items():
        assert (volt < 3.5) == ("180 uF" in name and "100%" in name), (name, volt)


START = dict(corner=dict(caps="low"), dip=4.1, first_dip=3.5, starts=3, five=4.7, eight=5.04)


@pytest.fixture(scope="module")
def corners(spice):
    return sim.sweep(spice)


def start_floor(text):
    """(lowest +5V allowed at start, why): 3.94 V only while row 38 of docs/WAIVERS.md is accepted, else the old 4.5 V."""
    if "38" in {number for number, _, _ in waiver_rows.rows(text)}:
        return 3.94, "row 38 of docs/WAIVERS.md is accepted"
    return 4.5, "row 38 of docs/WAIVERS.md is not accepted, so the old limit holds"


@pytest.mark.parametrize("state, floor", [("38 ACCEPTED", 3.94), ("38 SUSPENDED", 4.5), ("38", 4.5), ("39 ACCEPTED", 4.5)])
def test_only_an_accepted_row_lowers_the_floor(state, floor):
    line = f"| {state} | Lowest +5V at start | 4.5 V | 3.94 V | source | 4.00 V | risk |"
    assert start_floor(f"# Title\n| # | Limit | Old | New | Source | Measured | Risk |\n|---|---|---|---|---|---|---|\n{line}\n")[0] == floor


def test_a_start_does_not_depend_on_the_assumed_numbers(corners):
    """STARTUP.md, row "Start, 3840 corners"."""
    floor, why = start_floor((ROOT / "docs/WAIVERS.md").read_text())
    low = min(r["dip"] for r in corners)
    assert len(corners) == 3840 and sim.HOLD_V == 3.94
    assert low >= floor, f"{low:.2f} V, {floor} V wanted: {why}"


def test_the_copper_of_the_board_does_not_lower_the_start(spice):
    """STARTUP.md: +5V as two nodes, 35 mOhm between U6 and U8, judged at U8. The corners with the lowest +5V of each set."""
    worst = dict(pmic_ms=(.4, .5, .7, .75), u8_max=(1.7, 2.1, 2.2), load=("half of the peak",), u8=((4.32, 3.94), (4.32, 3.70)))
    rows = sim.sweep(spice, copper=True, **worst)
    assert len(rows) == 48 and not sim.start_faults(rows) and min(r["dip"] for r in rows) == pytest.approx(4.055, abs=.01)
    flat = sim.sweep(spice, **worst)
    assert min(r["dip"] for r in flat) == pytest.approx(4.00, abs=.01)


@pytest.mark.parametrize("extra, load, holds", [(dict(volt=5.1, short_ms=30), .6, True), (dict(volt=5.1, short_ms=30), .7, False),
                                                (dict(sim.LOW, u9_limit=.99, short_ms=30), .3, True), (dict(sim.LOW, u9_limit=.99, short_ms=30), .4, False),
                                                (dict(sim.LOW, extra=sim.attach(port_uF=180)), .5, True), (dict(sim.LOW, extra=sim.attach(port_uF=180)), .6, False)])
def test_loads_at_which_the_board_falls_with_its_copper(spice, extra, load, holds):
    """STARTUP.md, short on J1. TABLES.md 2c, 150 uF at TYPEC2 (not fitted), 0.061 A on +5V1 before the device."""
    peak = dict(sim.part(load), **({"u8_load": .061} if "extra" in extra else {}))
    d = spice.run(sim.with_copper(sim.deck(**extra, peak=peak, c=sim.BIASED)), ("time", "fb"))
    assert (min(v for t, v in zip(d["time"], d["fb"]) if t > .03) > 3.6) == holds


def test_a_deck_without_the_lines_that_the_copper_splits_is_refused():
    with pytest.raises(ValueError, match="the deck has changed"):
        sim.with_copper(sim.deck().replace("Rbulk", "Rother"))


def test_every_start_comes_up_and_is_the_one_in_the_tables(corners):
    assert not sim.start_faults(corners) and min(r["eight"] for r in corners) > 5.0
    low, first = min(r["dip"] for r in corners), min(r["first_dip"] for r in corners)
    assert (f"{low:.2f}", f"{first:.2f}") == ("4.00", "3.41") and {r["starts"] for r in corners} == {1, 2, 3, 4, 5, 6}
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 2f."):text.index("## 3. USB-C")]
    assert f"**{low:.2f} V**" in text and f"{first:.2f} V" in text


@pytest.mark.parametrize("change, bad", [({}, False), (dict(dip=3.94), False), (dict(dip=3.93), True), (dict(dip=None), True), (dict(dip=float("nan")), True), (dict(eight=4.), True)])
def test_a_start_that_fails_is_a_fault(change, bad):
    assert bool(sim.start_faults([START | change])) is bad


def test_a_set_of_capacitors_can_be_added_and_the_corners_narrowed(spice):
    one = dict(pmic_ms=(.4,), u8_max=(2.2,), load=("half of the peak",), u8=((4.32, 3.70),))
    (low,), (aged,) = sim.sweep(spice, caps=("low",), **one), sim.sweep(spice, caps=("aged",), cap_sets={"aged": dict(sim.LOW_CAPS, bulk=60e-6)}, **one)
    assert low["corner"]["caps"] == "low" and aged["corner"]["caps"] == "aged" and low["dip"] != aged["dip"]


def test_u8_that_has_stopped_needs_its_start_voltage_again(spice):
    """Until 30 Dec the model let U8 go on as soon as +5V was over the stop voltage."""
    low = f"Vx x 0 pwl(0 0 10m 0 10.01m 1)\nBx five 0 I=v(x)*3"         # 3 A more than U6 gives pulls +5V down until U8 stops
    d = spice.run(sim.deck(**dict(sim.LOW, extra=low, u8_stop=3.94, u8_start=4.32, end_ms=14)), ("time", "five", "la"))
    off = next(i for i, (t, x) in enumerate(zip(d["time"], d["la"])) if t > .0101 and x < .1)
    assert all(x < .5 for v, x in zip(d["five"][off:], d["la"][off:]) if v < 4.3)
    begins = [v for v, a, b in zip(d["five"], d["la"], d["la"][1:]) if a <= .5 < b]
    assert begins and min(begins) > 4.3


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
    """81 uF on VDD_SYS and 54 uF on VDD_CPU. Even a rise in 0.05 ms, a time nobody publishes, stays far from the 3.94 V that U8 needs."""
    assert sim.NOMINAL["core"] == pytest.approx(136e-6)
    d = spice.run(sim.deck(**dict(sim.LOW, pmic_ms=6, rail_ms=.05)), ("time", "five"))
    up = next(t for t, v in zip(d["time"], d["five"]) if v > .93 * 4.845)
    assert min(v for t, v in zip(d["time"], d["five"]) if t > up) > 4.4
