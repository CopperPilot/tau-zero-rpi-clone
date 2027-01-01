"""The numbers in docs/fab/electrical/STARTUP.md come from tools/rescope/startup_sim.py."""
import itertools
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
        assert sim.droop(spice, "1 m cable", lag)[0] > 1.3 and sim.droop(spice, "plugged in directly", lag)[0] > 2.2
        for at_port in (False, True):
            assert sim.droop(spice, "1 m cable", lag, bulk_uF=120, at_port=at_port)[0] <= .33
            assert sim.droop(spice, "plugged in directly", lag, bulk_uF=120, at_port=at_port)[0] > .8


def test_the_hot_plug_dip_is_not_worse_than_the_owner_accepted(spice):
    """Owner decision 3 of 29 Dec: accepted at the size written in TABLES.md section 8 row 6. The 8.2 uF of the model are three CL10A226MP8NUNE (CHANGES.md)."""
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    row = re.search(r"^\| 6 \|.*$", text, re.M)[0]
    volt, us = (float(re.search(rf"at most \*\*([\d.]+) {unit}\*\*", row)[1]) for unit in ("V", "us"))
    assert (volt, us) == sim.ACCEPTED_DROOP == (2.8, 30.)
    got = {(cable, *k): sim.droop(spice, cable, wind=k[0], low=k[1], **sim.CONTROL[k[2]], **sim.SPREAD[k[3]])
           for cable in sim.CABLE for k in itertools.product((1., 2.), (0., 1.), sim.CONTROL, range(0, len(sim.SPREAD), 2))}
    assert max(d for d, *_ in got.values()) < 2.5
    assert not sim.hot_plug_faults(got)     # red since 1 Jan 2027: a second dip, 47 us, with an assumed bound that nobody can rule out. The owner has to answer
    schematic = Design(ROOT / f"hardware/{STEM}.kicad_sch")
    assert {(schematic.code[c], schematic.net[f"{c}.1"]) for c in ("C46", "C47", "C49")} == {("C86295", "+5V1")}


@pytest.mark.parametrize("row, fails", [((2.8, 30.), False), ((2.81, 20.), True), ((2., 30.1), True), ((float("nan"), 1.), True)])
def test_a_worse_dip_fails(row, fails):
    assert bool(sim.hot_plug_faults({"x": row})) is fails


def test_the_script_ends_with_an_error_when_the_dip_is_worse(spice, monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["startup_sim.py"])
    monkeypatch.setattr(sim, "Spice", lambda library=None: spice)     # one ngspice per process: a second one leaves the library with the callbacks of a dead object
    monkeypatch.setattr(sim, "CASES", {})
    monkeypatch.setattr(sim, "SPREAD", sim.SPREAD[:1] + sim.SPREAD[6:7])
    monkeypatch.setattr(sim, "WIND", (1.,))
    monkeypatch.setattr(sim, "UNWIND", (0.,))
    monkeypatch.setattr(sim, "sweep", lambda s: [START | dict(corner=dict(caps=c)) for c in ("nominal", "low")])
    sim.main()
    monkeypatch.setattr(sim, "ACCEPTED_DROOP", (2.3, 30.))
    with pytest.raises(SystemExit, match="plugged in directly.*Accepted are 2.3 V"):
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


START_FLOOR_V = 3.94    # docs/WAIVERS.md row 38, was 4.5


def test_a_start_does_not_depend_on_the_assumed_numbers(corners):
    """STARTUP.md, row "Start, 3840 corners"."""
    assert len(corners) == 3840 and min(r["dip"] for r in corners) >= START_FLOOR_V == sim.HOLD_V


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


def test_overshoot_after_hot_plug(spice):
    worst = dict(lag=2e-6, c=sim.FIVE1, volt=5.2, top=3.5, ron=.028)
    free, wound = (sim.droop(spice, "plugged in directly", wind=w, **worst) for w in (1., 2.))
    early, late = (sim.droop(spice, "plugged in directly", cutoff=(5.5, d), **worst) for d in (1e-7, 1e-6))
    assert sim.RECOMMENDED < free[2] < sim.ABSOLUTE < wound[2] and free[3] > 0
    assert free[0] == early[0] and 5.5 <= early[2] < late[2] < free[2]


def test_the_integral_part_stops_at_the_current_limit(spice):
    """It ran up without a bound until 1 Jan 2027, and +5V1 rang for more than 100 us."""
    got, unbounded = (sim.droop(spice, "plugged in directly", 4e-6, c=sim.FIVE1, volt=5.2, top=2.1, ron=.028, **k) for k in ({}, dict(wind=1e9)))
    assert got[1] < 30 and got[2] < sim.ABSOLUTE
    assert unbounded[2] > 6.3 and unbounded[3] > 100


def test_the_control_follows_the_steps_of_ti(spice):
    """TPS63802 p25, figures 10-24 and 10-25: 0.1 to 1 A and back at 3.3 V out. Dip 0.19 to 0.20 V, back in about 25 to 30 us, no rebound."""
    at = dict(c=sim.TUNED, volt=3.3, top=3.5, level=.02, **sim.CONTROL["as TI's step"])
    dip, back, peak, *_ = sim.droop(spice, "1 m cable", load="step", **at)
    assert dip == pytest.approx(.2, abs=.03) and 20 < back < 40 and peak < 3.31
    under, _, rise, *_ = sim.droop(spice, "1 m cable", load="release", **at)
    assert rise - 3.3 == pytest.approx(.2, abs=.03) and under < .03


@pytest.mark.parametrize("worst", [(1.5, 0.), (1., 1.)])     # the second: fails if -1 is dropped or 0 alone decides
def test_row_6_is_judged_by_the_worst_bound_of_the_integral_part(spice, monkeypatch, worst):
    monkeypatch.setattr("sys.argv", ["startup_sim.py"])
    monkeypatch.setattr(sim, "Spice", lambda library=None: spice)     # one ngspice per process: a second one leaves the library with the callbacks of a dead object
    monkeypatch.setattr(sim, "CASES", {})
    monkeypatch.setattr(sim, "SPREAD", sim.SPREAD[6:7])
    monkeypatch.setattr(sim, "sweep", lambda s: [START | dict(corner=dict(caps=c)) for c in ("nominal", "low")])
    monkeypatch.setattr(sim, "droop", lambda *a, wind=1., low=0., **k: (2., 31. if (wind, low) == worst else 20., 5.5, 1., 9.))
    with pytest.raises(SystemExit, match="31.0 us over 330 mV"):
        sim.main()


def test_a_second_dip_counts(spice):
    """Without a near bound downwards U8 comes back late after the overshoot, and +5V1 falls again. The time is the sum of both dips."""
    at = dict(lag=4e-6, c=sim.FIVE1, volt=4.95, top=2.1, ron=.028, wind=1.5)
    one, two = (sim.droop(spice, "plugged in directly", low=low, **at) for low in (0., 1.))
    assert one[0] == two[0] and one[1] < 30 < two[1]
    assert one[4] == one[1] and two[4] == one[4] and two[1] > 1.5 * two[4]      # a sum of two dips, neither over 30 us


def test_the_bounds_that_row_6_is_judged_by():
    assert sim.WIND == (1., 1.5, 2.) and sim.UNWIND == (0., .25, .5, 1.) and len(sim.CONTROL) == 4
