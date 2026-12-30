"""tools/rescope/pdn.py against cases with a known solution."""
from math import exp, log, pi, sqrt
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import shapely as sh

from rea_hardware.gates import dc_drop
from rescope import pdn

STACK = SimpleNamespace(copper=["F.Cu", "In1.Cu", "B.Cu"], cu_t={"F.Cu": .035, "In1.Cu": .015, "B.Cu": .035}, gaps=[(.1, 4.), (.4, 4.)])


def rail(monkeypatch, copper, contacts, layer="F.Cu", tracks=()):
    """A Rail over a full GND plane on In1.Cu, 0.1 mm under F.Cu, with one sheet of copper and point contacts."""
    mesh = dc_drop.Mesh()
    mesh.sheet(layer, copper, STACK.cu_t[layer], contacts, .3)
    monkeypatch.setattr(dc_drop, "extract", lambda *a, **k: mesh)
    monkeypatch.setattr(pdn, "filled_planes", lambda root, net: {layer: copper})
    via = SimpleNamespace(net="GND", x=50., y=50., drill=.2)
    board = SimpleNamespace(stack=STACK, tracks=list(tracks), pads=[], vias=[via])
    return pdn.Rail(board, "V", None, {"In1.Cu": sh.box(-60, -60, 60, 60)}, .3)


def test_inductance_and_resistance_of_a_strip(monkeypatch):
    # 10 squares between two full-width contacts: mu0 h x 10 and Rs x 10
    r = rail(monkeypatch, sh.box(0, 0, 22, 2), {"a": sh.box(0, 0, 1, 2), "b": sh.box(21, 0, 22, 2)})
    f = 1e6
    _, u = r.solve(f, [(r.node("b"), 1e-9)], [], r.node("a"))
    z = u[r.node("a")]
    assert z.imag / (2 * pi * f) == pytest.approx(4e-10 * pi * .1 * 10, rel=.01)
    assert z.real == pytest.approx(10 * dc_drop._rho(60) / .035, rel=.01)


def test_spreading_between_two_contacts(monkeypatch):
    # wide plane pair, contacts of radius a at distance D: mu0 h / pi x acosh(D / 2a)
    a, d = .5, 3.
    r = rail(monkeypatch, sh.box(-12, -12, 12, 12), {"a": sh.Point(-d / 2, 0).buffer(a), "b": sh.Point(d / 2, 0).buffer(a)})
    f = 1e8
    _, u = r.solve(f, [(r.node("b"), 1e-9)], [], r.node("a"))
    want = 4e-10 * pi * .1 / pi * np.arccosh(d / 2 / a)
    assert u[r.node("a")].imag / (2 * pi * f) == pytest.approx(want, rel=.06)


def test_strip_share_against_the_impedance_of_air_lines():
    # w/h = 1 in air is 126.5 ohm (Hammerstad and Jensen): L = Z / c
    for u, ohm in ((1., 126.5), (2., 89.9), (.5, 167.)):
        assert pdn.MU0 / u * pdn.strip_share(u, 1.) == pytest.approx(ohm / 2.998e11, rel=.015)


@pytest.mark.parametrize("rise", (10e-9, 1e-6))
def test_droop_of_a_series_rlc(rise):
    # R + L under a ramp: L / rise + R at its end. The tail of a slow R || C stays below
    f = np.geomspace(1e3, 1e9, 121)
    L, R = 1e-9, .02
    assert pdn.droop(f, R + 2j * pi * f * L, rise) == pytest.approx(L / rise + R, rel=.12)


def test_droop_of_a_regulator_model():
    # Rp || Le || C with Rp = sqrt(Le / C) = 1 / (wC): step response 2 / sqrt3 x Rp x exp(-w t / 2) x sin(sqrt3 / 2 w t)
    f, C, cross = np.geomspace(1e3, 1e9, 241), 20e-6, 1e5
    zr = pdn.regulator(f, cross, C, 1e-9)
    z = 1 / (1 / zr + 2j * pi * f * C)
    t = np.linspace(0, 1e-5, 4000) * 2 * pi * cross
    want = max(2 / sqrt(3) * np.exp(-t / 2) * np.sin(sqrt(3) / 2 * t)) / (2 * pi * cross * C)
    assert pdn.droop(f, z, 1e-8) == pytest.approx(want, rel=.03)
    assert want == pytest.approx(.546 / (2 * pi * cross * C), rel=.01)


def test_regulator_acts_at_its_sense_point():
    # 1 A flows from the regulator over 10 mOhm to the sense point, 5 mOhm further to the load: only the 5 count
    v, u = np.array([0., 0., .005 + 1e9]), np.array([.01 + 1e9, 1e9, 1e9])   # leak of 1 nS to ground stands for the open network
    v = np.array([1e9, 1e9, 1e9 + .005])
    assert pdn.regulated(v, u, 1, 0.)[2] == pytest.approx(.005, abs=1e-6)


def test_part_has_the_maker_values():
    p = pdn.Part("CL05A106MQ5NUNC", 0., False)
    assert p.C == pytest.approx(6.94e-6, rel=.01)
    assert abs(p.z(np.array([2.81e6]))[0]) == pytest.approx(4.5e-3, rel=.8)   # maker: 4.5 mOhm at resonance
    assert pdn.Part("CL05A106MQ5NUNC", .95, True).C < .65 * p.C


def test_the_impedance_of_one_ball_is_that_of_its_own_strip(monkeypatch):
    """Two balls on one strip: the far one adds the inductance of the strip between them."""
    r = rail(monkeypatch, sh.box(0, 0, 22, 2), {k: sh.box(x, 0, x + 1, 2) for k, x in (("src", 0), ("U1.A1", 11), ("U1.A2", 21))})
    monkeypatch.setattr(pdn, "Rail", lambda *a: r)
    cfg = dict(net="V", volt=3.3, source="src", sense="src")
    monkeypatch.setattr(pdn, "RAILS", {"+3V3 radio": cfg, "VCC_IO": cfg})
    monkeypatch.setattr(pdn, "PARTS", {})
    monkeypatch.setattr(pdn, "regulator", lambda *a: 1e-9)
    z = pdn.balls(SimpleNamespace(pads=[]), None, {}, {}, freq=(1e7,))
    want = 2 * pi * 1e7 * 4e-10 * pi * .1 * 4.5 * 1e3   # 9 mm of 2 mm width: the first ball bridges its own millimetre
    assert z["U1.A2"][0] - z["U1.A1"][0] == pytest.approx(want, rel=.05)


def test_vcc_pg_fails_without_its_capacitor_or_with_too_much_impedance(monkeypatch):
    """Waiver drafts B16a and B16b stand only while this holds. 62.5 mV of ripple one way (guide p9) at 12 mA are 5208 mOhm."""
    pad = lambda ref, num, x, net="+3V3": SimpleNamespace(ref=ref, num=num, x=x, y=0., net=net)
    good = [pad("U1", "D7", 0.), pad("C12", "1", .33), pad("C12", "2", .9, "GND")]
    at = {}
    monkeypatch.setattr(pdn, "balls", lambda b, r, g, m, freq, names: at.update(f=[*at.get("f", []), *freq]) or {"U1.D7": [at["z"](f) for f in freq]})

    def wrong(pads=good, mpn="GRM033C71C104KE14D", z=lambda f: 539.):
        at["z"] = z
        return pdn.vcc_pg(SimpleNamespace(pads=pads), None, {}, {"C12": mpn})[3]

    assert pdn.PG_MOHM == pytest.approx(5208, abs=1) and not wrong()
    assert min(at["f"]) == pytest.approx(1e6) and max(at["f"]) == pytest.approx(2e7)
    assert "is 6000 mOhm at 6." in wrong(z=lambda f: 6000. if abs(f / 6.7e6 - 1) < .03 else 500. if abs(f / 6.7e6 - 1) > .12 else 5000.)[0]   # a sharp peak between two coarse points
    assert not wrong(z=lambda f: 5200.) and "|Z| of U1.D7" in wrong(z=lambda f: 5300. if f > 1.9e7 else 100.)[0] and wrong(z=lambda f: np.nan)
    assert "3.10 mm" in wrong([good[0], pad("C12", "1", 3.1)])[0] and not wrong([good[0], pad("C12", "1", 2.9)])
    assert len(wrong([good[0]])) == 2 and len(wrong([good[0], pad("C12", "1", .33, "+1V8")])) == 2       # gone, or on another net: no value and no place
    assert "at least 100 nF" in wrong(mpn="another")[0]
    assert "U1.D7 is on" in wrong([pad("U1", "D7", 0., "+1V8"), pad("C12", "1", .33, "+1V8")])[0]


def test_every_capacitor_of_the_rails_has_a_curve():
    assert {c for c, *_ in pdn.PARTS.values()} <= pdn.CURVES.keys()


def test_the_x6s_part_has_its_own_curve_and_temperature():
    """GRM035C80J225ME01D on VDD_CPU and VDD_SYS: X6S allows 22 % over temperature, X5R 15 %."""
    typical, worst = (pdn.Part("GRM035C80J225ME01D", .95, w) for w in (False, True))
    assert typical.C == pytest.approx(1.56e-6, rel=.01) and typical.size == (.6, .3)          # 2.2 uF: small signal and 0.95 V
    assert worst.C == pytest.approx(typical.C * .8 * .78 * .95)
    assert abs(typical.z(np.array([1e8]))[0]) == pytest.approx(82.9e-3, rel=.03)                # maker: 82.9 mOhm at 100 MHz
    x5r = [pdn.Part("CL05A106MQ5NUNC", .95, w).C for w in (False, True)]
    assert x5r[1] == pytest.approx(x5r[0] * .8 * .85 * .95)


@pytest.mark.parametrize("mpn, volt, typical, tolerance, mohm", [       # uF left at small signal, maker's |Z| at 100 MHz
    ("GRT033C81A105ME13D", 3.3, .467, .8, 106.5), ("GRM033C80J224ME90D", 1.8, .144, .8, 136.9), ("MSASL063BC6474KFNB33", 1.8, .380, .9, 103.2)])
def test_the_other_x6s_parts(mpn, volt, typical, tolerance, mohm):
    small, worst = (pdn.Part(mpn, volt, w) for w in (False, True))
    assert small.C == pytest.approx(typical * 1e-6, rel=.01) and small.size == (.6, .3)
    assert worst.C == pytest.approx(small.C * tolerance * .78 * .95)
    assert abs(pdn.Part(mpn, 0., False).z(np.array([1e8]))[0]) == pytest.approx(mohm * 1e-3, rel=.03)
