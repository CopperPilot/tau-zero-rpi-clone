"""The numbers in docs/fab/electrical/STARTUP.md come from tools/rescope/startup_sim.py."""
import pytest

from rescope import startup_sim as sim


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
    assert row["five_up_ms"] == pytest.approx(8.7, abs=.2) and row["ramp_A"] == pytest.approx(.134, abs=.01)
    assert row["dip_V"] == pytest.approx(4.72, abs=.02)
    row = run(spice, "start, fastest slew, 5.355 V, capacitors +20 %")
    assert row["five_up_ms"] == pytest.approx(4.9, abs=.2) and row["ramp_A"] == pytest.approx(.31, abs=.01)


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
