"""tools/rescope/ddr_eye.py on channels whose eye is known on paper."""
from types import SimpleNamespace

import numpy as np
import pytest

from rescope import channel as ch, ddr_eye as de, ddr_timing as dt

AMP, DELAY, RISE = .4, 200e-12, 160e-12


class Bus:
    """Every net is a pure delay; the neighbour adds a constant answer of `noise` volt over one bit."""

    def __init__(self, ui, noise=0., late=0.):
        self.waves = {k: ch.Wave(ui, 16, 128) for k in ("write", "read", "command")}
        self.noise, self.late = noise, late

    def corner(self, kind, c, victims, foreign=None):
        w = self.waves[kind]
        out = {}
        for n in victims:
            d = DELAY + (self.late if "DQS" not in n else 0)
            p = AMP * w.pulse(np.exp(-2j * np.pi * w.f * d), RISE)
            out[n] = p, {"DDR_DQ9": self.noise * w.pulse(np.exp(-2j * np.pi * w.f * d), RISE)} if self.noise and "DQS" not in n else {}
        return out


def limits(noise=0.):
    """First and last time over the levels, from the straight edge between -A and A."""
    a = RISE / 2 * (.135 + de.VREF_DC + noise) / AMP
    b = de.UI - RISE / 2 * (.090 + de.VREF_DC + noise) / AMP
    return 1e12 * a, 1e12 * b


@pytest.mark.parametrize("noise,late", [(0, 0), (.05, 0), (0, 40e-12)])
def test_write_budget_on_paper(noise, late):
    bus = Bus(de.UI, noise, late)
    rows, _ = de.judge(bus, "write", dict(rise=RISE * 1e12), ["DDR_DQ0"], ("DDR_DQS0_P", "DDR_DQS0_N"), de.LEVEL["DQ"])
    a, b = limits(noise)
    off = (dt.UI - dt.v("half")) / 2
    assert rows["DDR_DQ0"]["setup"] == pytest.approx(dt.UI / 2 - a - 1e12 * late - dt.v("tDS") - off, abs=2)
    assert rows["DDR_DQ0"]["hold"] == pytest.approx(b + 1e12 * late - dt.UI / 2 - dt.v("tDH") - off, abs=2)


def test_read_budget_of_a_perfect_channel_is_the_window_of_the_memory():
    rows, _ = de.judge(Bus(de.UI), "read", dict(rise=RISE * 1e12), ["DDR_DQ0"], ("DDR_DQS0_P", "DDR_DQS0_N"), (0., 0.))
    row = rows["DDR_DQ0"]
    window = dt.v("tQH") - dt.v("jitter") - dt.v("tDQSQ")
    assert row["setup"] + row["hold"] == pytest.approx(window - 1e12 * RISE * de.VREF_DC / AMP, abs=3)


def test_roles_and_pairs():
    assert de.role("DDR_DQ11") == ("DQ", 1) and de.role("DDR_DM0") == ("DQ", 0) and de.role("DDR_DQS1") == ("DQS", 1)
    assert de.role("DDR_CK_N")[0] == "CK" and de.role("DDR_WE_N")[0] == "CA" and de.role("DDR_RST_N")[0] is None


def test_the_phase_window_takes_the_noise_off_the_middle():
    """A glitch at the edge does not reach the middle of the bit if the neighbour stays within 100 ps, and does at any phase."""
    w = ch.Wave(de.UI, 16)
    glitch = np.where(np.arange(w.n) < 4, .1, 0.)
    near, free = w.around(glitch, 100e-12), w.around(glitch, de.UI)
    assert near[w.per // 2] == 0 and near[0] == pytest.approx(.1) and free.min() == pytest.approx(.1)


def test_another_clock_moves_only_what_counts_in_clocks():
    old = dt.CLOCK_HZ, {k: v[0] for k, v in dt.SHEET.items()}
    try:
        de.set_clock(720e6)
        assert dt.v("half") == pytest.approx(.43e12 / 720e6) and dt.v("tQH") == pytest.approx(.38e12 / 720e6)
        assert dt.v("tDS") == old[1]["tDS"] and de.UI == pytest.approx(.5 / 720e6)
    finally:
        de.set_clock(old[0])
    assert {k: v[0] for k, v in dt.SHEET.items()} == pytest.approx(old[1])


class Ringing(Bus):
    """A neighbour with one glitch 250 ps into the bit. The highest point of the eye jumps over it as the skew falls."""

    def corner(self, kind, c, victims, foreign=None):
        out = super().corner(kind, c, victims, foreign)
        w = self.waves[kind]
        n = np.arange(w.n) * w.ui / w.per
        x = .3 * np.exp(-((n - DELAY - 250e-12) / 40e-12) ** 2)
        for k in out:
            if "DQS" not in k:
                out[k] = out[k][0], {"DDR_DQ9": x}
        return out


def test_less_skew_is_never_worse(monkeypatch):
    net, pair = ("DDR_DQ8", ("DDR_DQS1_P", "DDR_DQS1_N"))
    last = None
    for ps in (100., 75., 50., 25., 0.):
        monkeypatch.setattr(de, "TOGETHER_PS", ps)
        row = de.judge(Ringing(de.UI), "write", dict(rise=RISE * 1e12), [net], pair, de.LEVEL["DQ"])[0][net]
        if last:
            assert row["setup"] >= last[0] - 1e-6 and row["hold"] >= last[1] - 1e-6
        last = row["setup"], row["hold"]


def test_the_skew_of_the_memory_counts_once_in_a_read(monkeypatch):
    """tDQSQ and tQH hold it already, so TOGETHER_PS must not change a read."""
    rows = []
    for ps in (0., 100.):
        monkeypatch.setattr(de, "TOGETHER_PS", ps)
        rows.append(de.judge(Ringing(de.UI), "read", dict(rise=RISE * 1e12), ["DDR_DQ8"], ("DDR_DQS1_P", "DDR_DQS1_N"), (.05, .05))[0]["DDR_DQ8"])
    assert rows[0]["setup"] == rows[1]["setup"] and rows[0]["hold"] == rows[1]["hold"]


def test_fail_needs_every_setting_in_both_return_cases():
    def worst(*ps):
        return {"DDR_DQ1": {side: {(30., float(i)): (p, {}, {}) for i, p in enumerate(ps)} for side in ("setup", "hold")}}
    assert de.verdict({"planes": worst(5., -9.), "capacitors": worst(-999., -999.)})["setup"].startswith("NOT PROVABLE, some")
    assert de.verdict({"planes": worst(-5., -9.), "capacitors": worst(-999., -999.)})["hold"].startswith("FAIL")
    assert de.verdict({"planes": worst(5., 9.), "capacitors": worst(1., 2.)})["hold"].startswith("NOT PROVABLE, time left")
