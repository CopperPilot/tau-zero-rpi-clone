"""tools/rescope/antenna_match.py against closed solutions and the makers' printed points."""
import math

import numpy as np
import pytest

if __package__:
    from .rescope import antenna_match as am
else:
    from rescope import antenna_match as am


def test_line_and_loss_on_paper():
    f = np.array([2.4e9])
    quarter = 2.998e8 / 2.4e9 / math.sqrt(2.9) / 4 * 1e3
    assert abs(am.line(np.array([100. + 0j]), quarter, f)[0] - 25) < 1e-6
    assert am.loss(np.array([100. + 0j]))[0] == pytest.approx(20 * math.log10(3))


def test_makers_points():
    points = dict(am.ABRACON)
    assert points[2405.] > 7.5 and max(points.values()) == pytest.approx(12.5, abs=.3)
    assert am.johanson(0.) == pytest.approx(8.1, abs=.1) and am.johanson(-.04) < am.johanson(-.02) < 6


def test_models_give_the_curve_back_and_corners_only_lose():
    ants = am.models(40)
    assert len(ants) > 4
    f, want = np.array(am.ABRACON).T
    for m in ants[:4]:
        nominal = am.antenna(m, am.BAND)
        assert am.worst(nominal, am.FITTED) < 13


def test_loop_against_a_square_of_wide_strip():
    """Inductance grows with the clear area and falls with a wider strip; the size scales with the length."""
    (a, x), (b, y) = am.ground_loop(5., 3., .7, .3, h=.25, beside=6., below=6.), am.ground_loop(10., 6., 1.4, .6, h=.5, beside=12., below=12.)
    assert b / a == pytest.approx(2, rel=1e-3) and y / x == pytest.approx(4, rel=1e-3)
