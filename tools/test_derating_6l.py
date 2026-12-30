"""tools/rescope/derating.py: every fitted capacitor and resistor is judged, and a missing figure is a failure."""
import pytest

from rescope import derating as d

SCH = d.ROOT / "hardware/tau-zero-rpi-clone.kicad_sch"


@pytest.fixture(scope="module")
def fitted():
    return d.parts(SCH)


def test_every_part_has_a_figure(fitted):
    caps, res = d.capacitors(fitted), d.resistors(fitted)
    seen = [r for row in caps for r in row[0]] + [row[0] for row in res]
    assert len(seen) == len(set(seen)) and set(seen) == {r for r in fitted if r[0] in "CR"} - {"CW29"}
    assert all(row[5] is not None and row[6] is not None for row in caps) and all(row[4] is not None for row in res)


def test_the_tantalum_on_5_V_is_the_only_part_over_its_rating(fitted):
    assert [row[0] for row in d.capacitors(fitted) if not row[-1]] == ([["CP26"]] if fitted["CP26"][0] == "C696794" else [])      # KEMET T490 p7: 5.0 V recommended at most, +5V up to 5.36 V
    assert all(row[-1] for row in d.resistors(fitted))


def test_unknown_net_code_and_overload_fail():
    row, = d.capacitors({"C1": ("C15525", "CL05A106MQ5NUNC", "10uF", ["GND", "no such net"])})
    assert not row[-1]
    row, = d.capacitors({"C1": ("C15525", "CL05A106MQ5NUNC", "10uF", ["GND", "+5V"])})
    assert row[-1] and row[5:7] == (5.36, 6.3)
    row, = d.capacitors({"C1": ("C1", None, "10uF", ["GND", "+5V"])})
    assert not row[-1]
    row, = d.resistors({"R1": ("C1", "RC0201FR", "100R", ["GND", "+5V"])})
    assert row[4] == pytest.approx(.2873, abs=1e-4) and not row[-1]
    row, = d.resistors({"R1": ("C1", "RC0201FR", "1k", ["GND", "+5V"])})
    assert row[-1] and row[6] == pytest.approx(125 - 55 * 28.73 / 50, abs=.01)
