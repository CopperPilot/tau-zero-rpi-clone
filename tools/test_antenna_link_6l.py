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
