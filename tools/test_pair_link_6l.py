"""tools/rescope/pair_link.py against links whose answer is known on paper."""
import numpy as np
import pytest

from rescope import channel as ch, lands, pair_link as pl


class Line50:
    """abcd of a lossless line of z ohm and delay s, capacitor farad at the near (SoC) end."""

    def __init__(self, f, z=50., s=0., farad=0.):
        g, y = 2j * np.pi * f * s, 2j * np.pi * f * farad
        a, b, c, d = np.cosh(g), z * np.sinh(g), np.sinh(g) / z, np.cosh(g)
        self.m = a, b, c + y * a, d + y * b

    def abcd(self):
        return self.m


def fake(**k):
    def at(f):
        p = pl.Pair.__new__(pl.Pair)
        p.f, p.chains = f, [Line50(f, **k)] * 2
        return p
    return at


def test_capacitor_in_a_matched_line_has_the_known_return_loss():
    f = np.array([1e9])
    s11, s21 = pl.smatrix(Line50(f, farad=1e-12), 50.)
    x = 2 * np.pi * 1e9 * 1e-12 * 50 / 2
    assert abs(s11[0]) == pytest.approx(x / np.hypot(1, x)) and abs(s21[0]) == pytest.approx(1 / np.hypot(1, x))


def test_tdr_shows_the_impedance_of_the_line_and_then_the_end():
    t, z = pl.tdr(fake(z=60., s=1e-9), 50., lambda f: 1 / 50. + 0j * f, 100.)
    assert z[np.argmin(abs(t - 1200))] == pytest.approx(120, rel=.01) and z[-1] == pytest.approx(100, rel=.01)


def test_windows_of_the_usb_through_impedance():
    t = np.arange(0, 4000, 10.)
    z = np.where((t > 1000) & (t <= 1500), 60., 90.)
    ok = pl.outside(t, z)
    assert ok["longest_ps"] == 500 and ok["ok"] and not pl.outside(t, np.where((t > 1000) & (t <= 2000), 60., 90.))["ok"]


def test_signal_at_the_ball_of_a_matched_line_is_the_signal_at_the_connector():
    f = np.array([1e8, 1e9])
    assert np.abs(pl.receive(Line50(f, z=45., s=1e-10), 45., 1 / 45.)) == pytest.approx([1, 1])


def test_mask_of_a_clean_trapezoid():
    w = ch.Wave(1e-9, 16, 128)
    p = w.pulse(np.exp(-2j * np.pi * w.f * 2e-10), 2e-10)
    high, top = pl.mask(w, p, 400., [(.25, .75, 200.)], 600.)
    assert high == pytest.approx(200, abs=4) and top == pytest.approx(600, rel=.02)


def test_land_alone_is_a_microstrip():
    """Hammerstad's formulas for a thin strip, width 2 h, Dk 4.45."""
    h, dk, u = .1, 4.45, 2.
    c, l = lands.charge(((-u * h / 2, u * h / 2, 1., 0.),), h, .001, dk, 16)
    eff = (dk + 1) / 2 + (dk - 1) / 2 / np.sqrt(1 + 12 / u)
    z = 120 * np.pi / np.sqrt(eff) / (u + 1.393 + .667 * np.log(u + 1.444))
    assert np.sqrt(l / c) == pytest.approx(z, rel=.05) and (3e8 ** 2 * l * c * 1e6) == pytest.approx(eff, rel=.05)


def test_neighbour_of_opposite_sign_and_a_contact_add_capacitance():
    own = -.1, .1, 1., 0.
    alone, same, opposite = (lands.charge((own, *r), .1, .035, 4.45)[0] for r in ((), ((.3, .5, 1., 0.),), ((.3, .5, -1., 0.),)))
    assert same < alone < opposite < lands.charge(((-.1, .1, 1., .15), (.3, .5, -1., .15)), .1, .035, 4.45)[0]
