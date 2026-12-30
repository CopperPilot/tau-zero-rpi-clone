"""Coupling of two lines over ground, lx_coupling.section, against a second way that shares no code with it: charges on the outline of the copper, images in ground and
dielectric as exact series, no box round the lines. The box of section() was 15 h + 1 mm until 30 Dec 2026: coupling too strong by a quarter at 2 mm, lost beyond 5 mm."""
from dataclasses import dataclass, field
from functools import lru_cache
from math import isclose, log, pi, sqrt

import numpy as np
import pytest

if __package__:
    from .rescope import lx_coupling as lx
else:
    from rescope import lx_coupling as lx

H, T, DK, WIDE = .0764, .035, 3.91, .122


@dataclass
class Stack:
    gaps: list = field(default_factory=lambda: [(H, DK)])
    cu_t: dict = field(default_factory=lambda: {"F.Cu": T})


def charges(dk, strips, n=40):
    """Capacitance matrix, F/m, of copper from H to H + T over ground. strips: (x0, x1) in mm."""
    def cut(p, q, m):                                # finer towards the corners
        return (p + q) / 2 - (q - p) / 2 * np.cos(np.linspace(0, np.pi, m + 1))
    a, b, who = [], [], []
    for i, (left, right) in enumerate(strips):
        x, y = cut(left, right, max(n, int(n * sqrt((right - left) / .1)))), cut(0, T, n // 2)
        for side in (np.c_[x, 0 * x], np.c_[x, 0 * x + T], np.c_[0 * y + left, y], np.c_[0 * y + right, y]):
            a, b, who = [*a, *side[:-1]], [*b, *side[1:]], who + [i] * (len(side) - 1)
    a, b, who = np.array(a), np.array(b), np.array(who)
    size = np.hypot(*(b - a).T)
    way, mid = (b - a) / size[:, None], (a + b) / 2

    def ln(up, image=False):
        """Mean of ln(distance) over every piece, or over its mirror image in the face of the dielectric moved down by `up`."""
        flip = np.array([1., -1.]) if image else np.array([1., 1.])
        w, d = way * flip, mid[:, None, :] + [0, up] - (a * flip)[None]
        along, off = (d * w).sum(2), np.abs(d[..., 0] * w[:, 1] - d[..., 1] * w[:, 0])

        def f(u):
            return u * np.log(np.maximum(np.hypot(u, off), 1e-300)) - u + off * np.arctan2(u, off)
        return (f(along) - f(along - size)) / size
    rho = (dk - 1) / (dk + 1)
    v = -ln(0.) + rho * ln(0., True)
    for k in range(1, 200):
        share = (-rho) ** (k - 1) * (1 - rho ** 2)
        if abs(share) < 1e-12:
            break
        v += share * ln(2 * k * H, True)
    q = np.linalg.solve(v / (2 * pi * lx.EPS0), np.array([who == i for i in range(len(strips))], float).T)
    return np.array([q[who == i].sum(0) for i in range(len(strips))])


@lru_cache
def second(gap, other):
    """(C, M) per mm."""
    strips = ((0., WIDE), (WIDE + gap, WIDE + gap + other))
    return -charges(DK, strips)[0, 1] * 1e-3, np.linalg.inv(charges(1., strips))[0, 1] / 299792458. ** 2 * 1e-3


def test_the_second_way_agrees_with_the_textbook():
    """Two thin wires at the height y over ground: M = mu0 / 4 pi ln(1 + 4 y^2 / d^2). A thick line lies between its lower and its upper face."""
    d = 5 + WIDE / 2 + .05
    low, high = (1e-10 * log(1 + 4 * y * y / d ** 2) for y in (H, H + T))
    assert low < second(5., .1)[1] < high
    assert isclose(second(5., .1)[0] / second(10., .1)[0], (d + 5) ** 2 / d ** 2, rel_tol=.03)          # falls with the square of the distance


@pytest.mark.parametrize("other", (.1, 1.))
@pytest.mark.parametrize("gap", (.1, .5, 1., 2., 5., 12., 25.))
def test_section_agrees_with_the_second_way(gap, other):
    """Copper with its thickness in both, no mask in both."""
    for ours, theirs in zip(lx.section(Stack(), gap, other, mask_dk=1.), second(gap, other)):
        assert 0 < ours / theirs - 1 < .045


@pytest.mark.parametrize("other", (.1, 1.))
@pytest.mark.parametrize("gap", (.1, .5, 1., 2., 5., 12., 25.))
def test_the_box_has_settled(gap, other):
    one, two = (np.array(lx.section(Stack(), gap, other, box=k * (20 + 10 * gap))[:2]) for k in (1, 2))
    assert (one == np.array(lx.section(Stack(), gap, other)[:2])).all() and (abs(one / two - 1) < .01).all()


def test_the_mask_adds_a_little_to_the_electric_part_only():
    for gap in (.5, 5., 25.):
        (c, m, *_), (bare, same, *_) = lx.section(Stack(), gap, .1), lx.section(Stack(), gap, .1, mask_dk=1.)
        assert 1.1 < c / bare < 1.25 and isclose(m, same, rel_tol=1e-6)
