"""tools/rescope/antenna_link.py against matches known on paper."""
from math import pi, sqrt

import numpy as np
import pytest

from rescope import antenna_link as al

ONE = (1, 0, 0, 1)


def test_free_space_loss():
    assert al.path_loss(10, 2.44e9) == pytest.approx(60.2, abs=.05)


def test_two_part_match_of_200_ohm(monkeypatch):
    """L match from 200 to 50 ohm: Q = sqrt(3), series 86.6 ohm of L, 115.5 ohm of C beside the load."""
    monkeypatch.setattr(al, "Q_L", 1e9), monkeypatch.setattr(al, "Q_C", 1e9)
    f = np.array([2.44e9])
    w = 2 * pi * f[0]
    nh, pf = 50 * sqrt(3) / w * 1e9, 1e12 / (w * 200 / sqrt(3))
    g, power = al.seen(np.array([200 + 0j]), ONE, ONE, (None, ("L", nh), ("C", pf)), f)
    assert g[0] < 1e-6 and power[0] == pytest.approx(1, abs=1e-6)


def test_bare_mismatch_of_6_dB_costs_1_26_dB():
    f = np.array([2.44e9])
    g, power = al.seen(np.array([150 + 0j]), ONE, ONE, (None, None, None), f)
    assert g[0] == pytest.approx(.5) and 10 * np.log10(power[0]) == pytest.approx(-1.25, abs=.01)


def test_the_bare_antenna_gives_the_sheet_value_back_behind_the_maker_parts(monkeypatch):
    """bare() and seen() are inverse: with the maker's parts, without loss and feed, the 7.2 dB of the sheet come back at every phase."""
    monkeypatch.setattr(al, "Q_L", 1e9), monkeypatch.setattr(al, "Q_C", 1e9)
    for phase in np.arange(0, 2 * pi, .5):
        g, _ = al.seen(al.bare(al.GAMMA, phase, al.BAND), ONE, ONE, al.MAKER, al.BAND)
        assert -20 * np.log10(g) == pytest.approx(7.2, abs=1e-6)


def test_the_fitted_parts_are_those_of_the_calculation():
    """CW28 empty, R10 series capacitor, CW29 shunt coil at the antenna. No DC path from the radio to GND."""
    from pathlib import Path

    from rescope import antenna_match
    from rescope.make_critical import Design

    values = Design(Path(al.__file__).resolve().parents[2] / "hardware/tau-zero-rpi-clone.kicad_sch")
    assert al.FITTED == antenna_match.FITTED == (None, ("C", 5.1), ("L", 2.2))
    assert (values.value["CW28"], values.value["R10"], values.value["CW29"]) == ("DNP", "5.1pF", "2.2nH")
    assert "CW28" not in values.code and values.code["CW29"] == "C1329438" and values.code["R10"] == "C541189"
    assert [values.net[p] for p in ("CW29.1", "CW29.2", "R10.1", "R10.2")] == ["/Wi-Fi BT AP6212/ANT_FEED", "GND", "/Wi-Fi BT AP6212/RF_LINE", "/Wi-Fi BT AP6212/ANT_FEED"]
