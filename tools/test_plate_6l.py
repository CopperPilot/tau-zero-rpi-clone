"""tools/rescope/plate.py against the beam formula, and what the thickness does."""
import pytest

from rescope import plate


def test_a_strip_on_two_edges_bends_like_a_beam():
    """F L^3 / 48 B for a force along the middle line, both short edges on supports. Poisson's ratio gives the plate up to 1/(1 - nu^2)."""
    p = plate.Plate(65, 30, [(i, j) for i in (0, 65) for j in range(31)])
    q = p.solve([(32.5, j + .5, 1 / 30) for j in range(30)])
    assert abs(q[::3]).max() == pytest.approx(65**3 / 48 / (30 * (1 - plate.NU**2)), rel=.02)


def test_a_thinner_board_takes_more_strain_from_the_same_force():
    """Bare laminate: strain goes with 1 / thickness^2."""
    copper = [.035, .0152, .0152, .0152, .0152, .035]
    (t1, d1), (t2, d2) = (plate.stiffness(copper, [.0764, core, .0918, core, .0764], 0) for core in (.6, .3))
    assert (t1, t2) == (pytest.approx(1.5754), pytest.approx(.9754))
    assert t2 / d2 / (t1 / d1) == pytest.approx((t1 / t2) ** 2)
    assert plate.stiffness(copper, [.0764, .3, .0918, .3, .0764], .5)[1] > d2
