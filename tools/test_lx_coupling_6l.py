"""tools/rescope/lx_coupling.py against results that are known without it: a wave form, lines in air, and a published formula."""
from math import log, log10, pi, sqrt
from types import SimpleNamespace
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
from rescope import lx_coupling as lx  # noqa: E402


def stack(h=.0764, dk=3.9, t=.035):
    return SimpleNamespace(gaps=[(h, dk)], cu_t={"F.Cu": t})


@pytest.mark.parametrize("rise", lx.RISES)
def test_no_harmonic_is_above_the_envelope(rise):
    """Harmonics of a drawn trapezoid of 5.36 V at 3 MHz, for many duty cycles, between 2.4 and 2.5 GHz."""
    n = np.arange(800, 834)
    top = np.zeros(len(n))
    for duty in np.linspace(.1003, .8991, 400):
        # corners of the wave: up from 0, down from duty. Exact integral of its straight pieces: the jumps of the slope
        at = np.array([0, rise * lx.FS, duty, duty + rise * lx.FS])
        slope = np.array([1, -1, -1, 1]) * lx.SWING / (rise * lx.FS)
        top = np.maximum(top, 2 * np.abs((slope[:, None] * np.exp(-2j * pi * at[:, None] * n)).sum(0)) / (2 * pi * n) ** 2)
    envelope = np.array([lx.harmonic(k * lx.FS, rise) for k in n])
    assert (top <= envelope * 1.0001).all()
    # an edge that lasts whole periods of the harmonic cancels itself: 2 ns do that at 2.5 GHz, so the envelope is the safe side there
    assert top == pytest.approx(envelope * np.abs(np.sin(pi * n * lx.FS * rise)), rel=.01, abs=1e-3 * envelope[0])


def test_the_impedance_of_a_wide_node_is_that_of_a_microstrip():
    """Hammerstad's formula for wide lines without mask, 0.5 % by its author, thickness left out here. The node is 1.0 mm wide and far from the feed."""
    h, dk, w = .0764, 3.9, 1.
    u = w / h
    eff = (dk + 1) / 2 + (dk - 1) / 2 / sqrt(1 + 12 / u)
    want = 120 * pi / sqrt(eff) / (u + 1.393 + .667 * log(u + 1.444))
    ohm = lx.section(stack(h, dk, .005), 2., other=w, mask_dk=1.)[3]
    assert ohm == pytest.approx(want, rel=.03)


@pytest.mark.parametrize("gap", [.15, .35, 1.])
def test_a_matched_node_in_air_couples_backwards_only(gap):
    """In one material Cm x ohm of the feed = Lm / ohm of the node: the electric and the magnetic part cancel towards the far end."""
    cm, lm, c, node = lx.section(stack(dk=1.), gap, mask_dk=1.)
    feed = 1 / (lx.C0 * 1e3 * c)                          # sqrt(L / C) in air, up to (Cm / C)^2
    assert cm * feed == pytest.approx(lm / node, rel=.02)


def test_the_impedance_of_the_node_counts():
    """The current of a matched node is its voltage over its impedance, so half the impedance doubles the magnetic part."""
    rows = [(2., .3)]
    one, two = (lx.parts(rows, lambda gap: (1e-15, 1e-12, 1e-13, ohm)) for ohm in (10., 5.))
    assert one == pytest.approx((2e-15, 2e-13)) and two == pytest.approx((2e-15, 4e-13))


def test_low_and_high_case():
    def per_mm(gap):
        return 1e-15, 5e-14, 1e-13, 10.                   # Lm / node = 5e-15 = Cm x 5 ohm: mostly electric
    w = 2 * pi * lx.BAND
    low, high, cm = lx.couplings([[(1., .3)], [(1., .3)]], per_mm, lx.BAND)
    assert cm == pytest.approx(2e-15)
    assert low == pytest.approx(w * 25 * 1e-15)           # two equal nodes as power, and the mean of sin^2
    assert high == pytest.approx(w * (2e-15 * 25 + 5e-15 + .5 * (2e-15 * 25 - 5e-15)))
    assert low < high


def test_noise_and_loss():
    assert lx.floor(5) == pytest.approx(-174 + 73.01 + 5, abs=.01)
    assert lx.loss(lx.floor(5), 5) == pytest.approx(10 * log10(2))
    assert lx.loss(lx.floor(5) - 6, 5) == pytest.approx(.97, abs=.01)      # the 6 dB of ITU-R M.1739
    # one volt of peak at every line: V^2 / 2 / 50 ohm, 20 / 3 lines in a channel
    assert lx.noise_dBm(1 / lx.harmonic(lx.BAND, 1e-9), 1e-9) == pytest.approx(10 * log10(1 / 100 * 20 / 3 * 1e3))
