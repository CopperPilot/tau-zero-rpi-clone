"""tools/rescope/channel.py against transmission lines with a known solution."""
from math import pi
from types import SimpleNamespace

import numpy as np
import pytest

from rescope import channel as ch

Z0, V = 50., 1.5e11      # ohm, mm/s


class Ideal:
    """Coupled lines with a chosen coupling k in both C and L (no far end noise) or in one of them."""

    def __init__(self, kc=.05, kl=.05):
        self.c, self.l = 1 / (Z0 * V), Z0 / V
        self.kc, self.kl = kc, kl

    def alone(self, layer, w):
        return self.c, self.l

    def mutual(self, layer, w, gap):
        return self.kc * self.c, self.kl * self.l


def track(net, y, x0=0., x1=40.):
    return SimpleNamespace(net=net, layer="F.Cu", w=.1, a=(x0, y), b=(x1, y), length=abs(x1 - x0))


def pad(net, ref, x, y):
    return SimpleNamespace(net=net, ref=ref, num="1", x=x, y=y, w=.02, h=.02, rot=0, shape="circle", on=lambda layer: layer == "F.Cu", geom=lambda: ch.sh.Point(x, y).buffer(.01))


def board(*tracks):
    stack = SimpleNamespace(copper=["F.Cu", "B.Cu"], cu_t={"F.Cu": .035, "B.Cu": .035}, gaps=[(.1, 4.)])
    pads = [p for t in tracks for p in (pad(t.net, "U" + t.net, *t.a), pad(t.net, "D" + t.net, *t.b))]
    return SimpleNamespace(stack=stack, tracks=list(tracks), vias=[], pads=pads, span=lambda v: stack.copper)


@pytest.fixture(autouse=True)
def lossless(monkeypatch):
    monkeypatch.setattr(ch, "RHO", 1e-12)
    monkeypatch.setattr(ch, "DF", 0.)


def chains(kc, kl, f):
    b, fields = board(track("A", 0.), track("B", .3)), Ideal(kc, kl)
    return [ch.Chain(ch.Line(b, n, f"U{n}.1", f"D{n}.1"), fields, f) for n in "AB"], fields


def test_matched_line_delays_and_halves():
    f = np.linspace(1e7, 5e9, 50)
    (a, _), _ = chains(0, 0, f)
    v, _ = a.drive(Z0, 0, 1 / Z0)
    assert np.allclose(v[-1], .5 * np.exp(-2j * pi * f * 40 / V), atol=2e-3)


def test_open_line_rings_like_the_bounce_diagram():
    # 25 ohm into an open 50 ohm line: 4/3 of the source at first, then 1 - (1/3)^2 ... of it after each round trip
    wave = ch.Wave(8e-9, 8, 512)
    (a, _), _ = chains(0, 0, wave.f)
    p = wave.pulse(a.drive(25., 0, 0)[0][-1], 5e-11)
    td = 40 / V
    at = lambda t: p[int(round(t / (wave.ui / wave.per)))]  # noqa: E731
    assert at(2 * td) == pytest.approx(4 / 3, abs=.02)
    assert at(4 * td) == pytest.approx(4 / 3 - 4 / 9, abs=.02)


def test_backward_and_forward_noise():
    # weak coupling, all ends matched: near end (kc + kl) / 4 of the line voltage, far end (kc - kl) / 2 x delay / rise
    wave = ch.Wave(8e-9, 4, 1024)
    for kc, kl in ((.05, .05), (.08, .02)):
        (a, b), fields = chains(kc, kl, wave.f)
        driven = b.drive(Z0, 0, 1 / Z0)
        far = wave.pulse(ch.crosstalk(a, b, fields, a.listen(Z0, 0, 1 / Z0), driven), 1e-10)
        assert np.abs(far).max() == pytest.approx(.5 * abs(kc - kl) / 2 * (40 / V) / 1e-10, rel=.08, abs=1e-3)
        # near end: the victim is listened to at its other end, so the neighbour runs against it
        turned = board(track("A", 0., 40., 0.), track("B", .3))
        v = ch.Chain(ch.Line(turned, "A", "UA.1", "DA.1"), fields, wave.f)
        near = wave.pulse(ch.crosstalk(v, b, fields, v.listen(Z0, 0, 1 / Z0), driven), 1e-10)
        assert np.abs(near).max() == pytest.approx(.5 * (kc + kl) / 4, rel=.05)


def test_against_exact_even_and_odd_modes():
    # symmetric pair, 34 ohm and 60 ohm ends: exact = (even - odd) / 2, coupling of 8 and 12 %
    f = np.linspace(1e8, 3e9, 40)
    kc, kl = .08, .12
    (a, b), fields = chains(kc, kl, f)
    got = ch.crosstalk(a, b, fields, a.listen(34., 0, 1 / 60), b.drive(34., 0, 1 / 60))

    def mode(sign):
        w, c, l = 2 * pi * f, fields.c * (1 - sign * kc), fields.l * (1 + sign * kl)
        g, z = 1j * w * np.sqrt(l * c) * 40, np.sqrt(l / c)
        A, B, C = np.cosh(g), z * np.sinh(g), np.sinh(g) / z
        return 1 / (A + B / 60 + 34 * (C + A / 60))
    exact = (mode(1) - mode(-1)) / 2
    assert np.abs(got - exact).max() < .12 * np.abs(exact).max()


def test_unequal_places_beside_each_other_only():
    b = board(track("A", 0.), track("B", .3, 10., 20.))
    rows = ch.beside(ch.Line(b, "A", "UA.1", "DA.1"), ch.Line(b, "B", "UB.1", "DB.1"))
    assert sum(1 for _ in rows) * ch.STEP_MM == pytest.approx(10, abs=.5)
    assert all(g == pytest.approx(.2, abs=1e-6) and c == 1 for _, _, g, c in rows)


def test_worst_pattern_is_found():
    wave = ch.Wave(1e-9, 4, 4)
    p = np.array([0, .1, 1, .2] + [0, 0, .3, 0] + [0, 0, -.1, 0] + [0] * 4)
    t, e = ch.eye(wave, p, .05)
    assert e[2] == pytest.approx(1 - .3 - .1 - .05)


def test_stub_is_seen_and_open_line_refused():
    t = track("A", 0.)
    b = board(t)
    b.tracks.append(SimpleNamespace(net="A", layer="F.Cu", w=.1, a=(20., 0.), b=(20., 3.), length=3.))
    assert ch.Line(b, "A", "UA.1", "DA.1").hang[0][1] == pytest.approx(3.)
    b.tracks[:] = [track("A", 0., 0., 10.), track("A", 0., 11., 40.)]
    b.pads = [pad("A", "UA", 0, 0), pad("A", "DA", 40, 0)]
    with pytest.raises(ValueError, match="not joined"):
        ch.Line(b, "A", "UA.1", "DA.1")


def test_barrels_share_the_return():
    """One GND rod: mu0/pi ln(s/r). Two on both sides: the closed form of three rods in a row. Ring of many: a coaxial line."""
    from math import cos, log, pi, sin
    k = 4e-7 * pi * 1e-3 / (2 * pi)
    r, s = .075, .8
    assert ch.barrels([(0, 0, r)], [(s, 0, r)])[0, 0] == pytest.approx(2 * k * log(s / r))
    assert ch.barrels([(0, 0, r)], [(s, 0, r), (-s, 0, r)])[0, 0] == pytest.approx(k * (log(s / r) + .5 * log(s / 2 / r)))
    ring = [(s * cos(2 * pi * i / 24), s * sin(2 * pi * i / 24), r) for i in range(24)]
    n = 24
    coax = k * log(s / r) + k * log(s / (n * r)) / n
    assert ch.barrels([(0, 0, r)], ring)[0, 0] == pytest.approx(coax, rel=1e-6)
    m = ch.barrels([(0, 0, r), (1.6, 0, r)], [(s, 0, r)])
    assert m[0, 1] == pytest.approx(k * log(s * s / (1.6 * r)))


def cavity(signal, posts, high, f, dk, extra):
    """Second method: every barrel between two planes sends an exact cylindrical wave, every post shorts them over its own inductance."""
    from scipy.special import hankel2
    a, n, w = np.array(signal + posts, float), len(signal), 2 * pi * f
    r = np.hypot(a[:, None, 0] - a[None, :, 0], a[:, None, 1] - a[None, :, 1])
    np.fill_diagonal(r, a[:, 2])
    z = w * 4e-10 * pi * high / 4 * hankel2(0, w * dk ** .5 / 2.99792458e11 * r)
    return z[:n, :n] - z[:n, n:] @ np.linalg.solve(z[n:, n:] + np.diag(1j * w * np.asarray(extra)), z[n:, :n])


@pytest.mark.parametrize("extra", [0., 1.2e-9])
def test_barrels_against_waves_between_the_planes(extra):
    """Spacings of the DDR field: signals 0.65 mm apart, returns 1 to 3 mm away, 1.54 mm high. Within 3 % at 1 GHz with GND vias, 12 % with capacitors."""
    signal = [(.65 * i, .65 * j, .075) for i in range(3) for j in range(2)]
    posts = [(1.3 + s * cx, .3 + t * cy, .075) for s, t in ((1, 1), (1, -1), (-1, 1), (-1, -1)) for cx, cy in ((2.2, .6), (.9, 1.5), (2.8, 2.6))]
    high, f = 1.54, 1e9
    waves = cavity(signal, posts, high, f, 4.6, [extra] * len(posts)).imag / (2 * pi * f)
    lines = ch.barrels(signal, posts, extra=[extra / high] * len(posts)) * high
    assert lines == pytest.approx(waves, rel=.12 if extra else .03)


def test_two_barrels_couple_through_their_mutual_inductance():
    """Matched lines with one via each and no coupling between the tracks: the far end hears j w M I / 2 with I = V / (2 Z0)."""
    b = board(*(SimpleNamespace(net=n, layer=layer, w=.1, a=(x, y), b=(x + 20., y), length=20.) for n, y in (("A", 0.), ("B", .6)) for layer, x in (("F.Cu", 0.), ("B.Cu", 20.))))
    b.stack.gaps = [(1.5, 4.)]
    b.vias = [SimpleNamespace(net=n, x=x, y=y, size=.35, drill=.15) for n, x, y in (("A", 20., 0.), ("B", 20., .6), ("GND", 21., .3))]
    b.pads = [pad(n, "U" + n, 0., y) for n, y in (("A", 0.), ("B", .6))]
    for n, y in (("A", 0.), ("B", .6)):
        p = pad(n, "D" + n, 40., y)
        p.on = lambda layer: layer == "B.Cu"
        b.pads.append(p)
    f, fields = np.array([1e8, 5e8]), Ideal(0, 0)
    a, o = (ch.Chain(ch.Line(b, n, f"U{n}.1", f"D{n}.1"), fields, f, 0.) for n in "AB")
    m = float(ch.barrels([(20., 0., .075), (20., .6, .075)], [(21., .3, .075)])[0, 1]) * 1.535
    got = np.abs(ch.crosstalk(a, o, fields, a.listen(Z0, 0, 1 / Z0), o.drive(Z0, 0, 1 / Z0)))
    assert m > 1e-10 and got == pytest.approx(2 * pi * f * m / (2 * Z0) / 2, rel=.02)


def test_chords_of_an_arc_become_steps_and_the_line_stays_the_same():
    f, fields = np.linspace(1e8, 5e9, 20), Ideal(0, 0)
    whole, cut = track("A", 0.), [track("A", 0., x / 50, (x + 1) / 50) for x in range(2000)]
    b1, b2 = board(whole), board(*cut)
    b2.pads = b1.pads
    one, two = (ch.Line(b, "A", "UA.1", "DA.1") for b in (b1, b2))
    assert len(two.steps) < 700 and two.mm == pytest.approx(one.mm)
    a, b = (ch.Chain(x, fields, f).drive(30., 0, 1e-3)[0][-1] for x in (one, two))
    assert np.allclose(a, b, atol=2e-3)


def test_barrels_with_their_reaction_are_the_even_and_odd_mode():
    """Two equal lines with one barrel each, M = L / 2: driving one line is half the even (L + M) and half the odd mode (L - M), exactly."""
    f, fields = np.array([5e8, 2e9]), Ideal(0, 0)
    m = .5e-9
    b = board(track("A", 0.), track("B", .6))
    line = {n: ch.Line(b, n, f"U{n}.1", f"D{n}.1") for n in "AB"}

    def build(n, henry):
        c = ch.Chain(line[n], fields, f)
        c.parts.insert(len(c.parts) // 2, ("series", 2j * pi * f * henry, None))
        c.via_at = [(len(c.parts) // 2 - 1, None, 1., None, None)]
        return c
    ends = 30., 1e-3 + 0j * f, 1 / 60. + 0j * f
    even, odd = (build("A", 1e-9 + s * m).drive(*ends)[0][-1] for s in (1, -1))
    both = {n: build(n, 1e-9) for n in "AB"}
    for c in both.values():                          # via_at holds the shunt before the barrel, the barrel is the part after it
        k = next(i for i, p in enumerate(c.parts) if p[0] == "series")
        c.via_at = [(k - 1, None, 1., None, None)]
    out = ch.barrel_answers(both, {n: c.drive(*ends) for n, c in both.items()}, {n: c.listen(*ends) for n, c in both.items()}, np.array([[0, m], [m, 0]]))
    own = both["A"].drive(*ends)[0][-1]
    assert own + out["A", "A"] == pytest.approx((even + odd) / 2, rel=1e-9)
    assert out["A", "B"] == pytest.approx((even - odd) / 2, rel=1e-9)


def test_the_opening_is_the_one_at_the_strobe():
    """Two humps, the higher one away from the strobe: the time counts from the strobe. No voltage at the strobe is no eye."""
    t = np.arange(100.)
    e = np.where((t > 10) & (t < 30), .3, 0) + np.where((t > 40) & (t < 80), .2, 0)
    first, last = ch.opening(t, e, .135, .09, 60.)
    assert 40 <= first <= 41 and 79 <= last <= 80
    assert ch.opening(t, e, .135, .09, 35.) is None


def test_the_way_down_from_a_capacitor_is_two_rods_with_opposite_currents():
    v, q = SimpleNamespace(x=0., y=0., drill=.2), SimpleNamespace(x=.8, y=0., drill=.2)
    m = -ch.MU0 / (2 * pi) * np.log(np.array([[.1, .8], [.8, .1]]))      # H/mm, partial, logarithm of mm: the unit falls out of the loop
    loop = m[0, 0] + m[1, 1] - 2 * m[0, 1]
    assert ch.Returns.descent(v, q, 1.3) == pytest.approx(1.3 * loop, rel=1e-9)
    assert ch.Returns.descent(v, q, 0.) == 0
