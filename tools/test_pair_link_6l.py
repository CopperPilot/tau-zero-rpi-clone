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


def test_record_holds_the_front_of_an_excursion_at_the_connector():
    """20 pF at the connector of a matched line: the reflection is an edge of 500 ps behind a low pass of tau = 20 pF * 22.5 ohm, so it starts at -250 ps."""
    t, z = pl.tdr(fake(z=45., farad=20e-12), 45., lambda f: 1 / 45. + 0j * f, 400.)
    tau, edge = 20e-12 * 22.5 * 1e12, 500.
    x = t + edge / 2
    rho = -tau / edge * np.where(x < 0, 0, np.where(x < edge, 1 - np.exp(-np.maximum(x, 0) / tau), np.exp(-np.maximum(x - edge, 0) / tau) * (1 - np.exp(-edge / tau))))
    low = 90 * (1 + rho) / (1 - rho) < 70
    assert t[0] == pytest.approx(-500, abs=3) and t[low][0] < -100
    assert pl.outside(t, z, longest=1e4)["longest_ps"] == pytest.approx(low.sum() * (t[1] - t[0]), abs=8)


@pytest.mark.parametrize("shape", pl.SHAPES)
def test_each_edge_of_the_tdr_takes_400_ps_from_10_to_90_percent(shape):
    """Seen on a matched line that ends in 90 instead of 45 ohm: the small step has the shape of the edge, and its middle stands at the end of the line."""
    t, z = pl.tdr(fake(z=45., s=1e-9), 45., lambda f: 1 / 90. + 0j * f, 400., shape=shape)
    rho = (z - 90) / (z + 90) / (1 / 3)
    at = [np.interp(x, rho[t < 3000], t[t < 3000]) for x in (.1, .5, .9)]
    assert at[2] - at[0] == pytest.approx(400, abs=3) and at[1] == pytest.approx(2000, abs=3)


@pytest.mark.parametrize("shape, level", [("linear", 0.), ("boxcars", .0146), ("gaussian", .0273)])
def test_foot_of_each_edge_300_ps_before_its_middle(shape, level):
    """0 for a ramp of 500 ps; (1 - 300 / 361.8)^2 / 2 is .0146 for two boxcars of 361.8 ps; Phi(-300 / 156.1) is .0273 for a Gaussian."""
    t, z = pl.tdr(fake(z=45., s=1e-9), 45., lambda f: 1 / 90. + 0j * f, 400., shape=shape)
    assert np.interp(1700, t, (z - 90) / (z + 90) * 3) == pytest.approx(level, abs=.002)


def test_an_excursion_is_judged_by_the_worst_edge():
    at = fake(z=45., farad=20e-12)
    r = pl.screens(at, 45., lambda f: 1 / 45. + 0j * f, 400.)
    one = {k: pl.outside(*pl.tdr(at, 45., lambda f: 1 / 45. + 0j * f, 400., shape=k))["longest_ps"] for k in pl.SHAPES}
    assert r["by_shape"] == one and r["longest_ps"] == max(one.values()) and len(set(one.values())) == 3


def test_an_excursion_cut_off_by_the_record_is_an_error():
    t = np.arange(-500, 8000, 10.)
    for low in (t < -300, t > 7900):
        with pytest.raises(ValueError, match="cuts"):
            pl.outside(t, np.where(low, 60., 90.))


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


def test_opening_in_the_plane_goes_from_the_near_to_the_next_plane():
    row, h, cu, core = ((-.15, .15, 1., 0.),), .0764, .0152, .3
    near, far = lands.charge(row, h, .035, 3.91)[0], lands.charge(row, h + cu + core, .035, 3.91)[0]
    c = [lands.charge(row, h, .035, 3.91, 8, (-w, w, cu, core, 3.91))[0] for w in (.01, .15, .25, 1.9)]
    assert c[0] == pytest.approx(near, rel=.04) and c[3] == pytest.approx(far, rel=.04) and c[0] > c[1] > c[2] > c[3]


def test_mask_tells_how_far_a_bad_eye_is_under_it():
    w = ch.Wave(1e-9, 16, 128)
    p = w.pulse(np.exp(-2j * np.pi * w.f * 2e-10), 2e-10)
    assert pl.mask(w, .25 * p, 400., [(.25, .75, 200.)], 600.)[0] == pytest.approx(-100, abs=4)


def test_usb_cure_gives_the_figures_of_pair_link_for_the_board_as_it_is(monkeypatch):
    from pathlib import Path
    from rescope import usb_cure
    s = usb_cure.Study(Path(__file__).parents[1] / "hardware/tau-zero-rpi-clone.kicad_pcb")
    monkeypatch.setattr(pl, "USB_PORTS", {"USB0": (pl.USB_PORTS["USB0"][0], "ED11", {"A": pl.USB_PORTS["USB0"][2]["A"]})})
    direct = pl.usb(s.board, s.fields)["USB0 A"]
    ps, _, eye = s.case("USB0", "A")
    assert ps == pytest.approx(direct["tdr"][10.]["by_shape"], abs=3)
    assert eye == pytest.approx(min(v[0] for v in direct["send"].values()), abs=.5)


def test_opening_under_a_land_is_read_from_the_fill():
    from types import SimpleNamespace as N
    from shapely import Point, box
    land = box(-.15, -.5, .15, .5)
    plane = box(-5, -5, 5, 5)
    assert lands.opening_under(land, plane) is None
    hole = box(-.6, -.3, .6, .7)
    assert lands.opening_under(land, plane - hole.buffer(-.05).buffer(.05)) == pytest.approx((-.6, -.3, .6, .7), abs=.002)
    assert lands.opening_under(land, plane - Point(.2, 0).buffer(.3)) is None      # a hole round a via counts as plane, the cautious side
    assert lands.opening_under(land, plane - box(1, 1, 2, 2)) is None
    with pytest.raises(ValueError, match="no plane"):
        lands.opening_under(land, box(3, 3, 4, 4))


@pytest.fixture(scope="module")
def study():
    from pathlib import Path
    from rescope import usb_cure
    return usb_cure.Study(Path(__file__).parents[1] / "hardware/tau-zero-rpi-clone.kicad_pcb")


def test_finished_impedance_is_that_of_the_coupled_pair_on_in2(study):
    f = np.array([1e9])
    for ohm in (81., 90., 99.):
        p = study.pair("USB0", "A", ohm=ohm)(f)
        assert [study.coupled(c) for c in p.chains] == pytest.approx([ohm, ohm], rel=.005)
    c, d = (study.pair("USB0", "A", line_c=k)(f).chains[0] for k in (1., 1.1))
    assert study.coupled(c) / study.coupled(d) == pytest.approx(1.1 ** .5, rel=.001)


def test_lower_impedance_and_more_contact_last_longer(study):
    ps = [max(study.case("USB0", "A", eye=False, **k)[0].values()) for k in ({"ohm": 99.}, {"ohm": 90.}, {"ohm": 81.})]
    assert ps == sorted(ps) and ps[0] < ps[2]
    assert max(study.case("USB0", "A", eye=False, contact=1e-12)[0].values()) > max(study.case("USB0", "A", eye=False)[0].values())
