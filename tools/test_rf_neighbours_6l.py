"""What runs beside the 2.4 GHz path (tools/rescope/rf_neighbours.py). The first test fails until the layout keeps the path clear."""
from dataclasses import replace
from functools import lru_cache
from math import isclose, log10, pi
from pathlib import Path

import pytest
from shapely import LineString

from rea_hardware import routing

if __package__:
    from .rescope import rf_neighbours as rf
else:
    from rescope import rf_neighbours as rf

BOARD = Path(__file__).parents[1] / "hardware/tau-zero-rpi-clone.kicad_pcb"
FAR = ("HTX", "USB1", "Net-(U2-LX", "HSCL")


@lru_cache
def board():
    return routing.load(BOARD, BOARD.with_suffix(".kicad_pro"))


@lru_cache
def quiet():
    """The board without its known fast neighbours."""
    b = board()
    return replace(b, tracks=[t for t in b.tracks if not t.net.startswith(FAR)], vias=[v for v in b.vias if not v.net.startswith(FAR)],
                   pads=[p for p in b.pads if not p.net.startswith(FAR)], zones=[z for z in b.zones if not z[1].startswith(FAR)])


def beside(net, gap, layer="F.Cu", length=4.):
    """The quiet board with a 0.1 mm track along the longest piece of the path."""
    b = quiet()
    t = max((t for t in b.tracks if t.net in rf.PATH), key=lambda t: abs(t.a[0] - t.b[0]))
    y, x = t.a[1] + t.w / 2 + gap + .05, (t.a[0] + t.b[0]) / 2
    return replace(b, tracks=[*b.tracks, replace(t, net=net, layer=layer, w=.1, a=(x - length / 2, y), b=(x + length / 2, y))])


def test_the_board_keeps_the_path_clear():
    assert rf.screen(board())[1] == []


def test_the_quiet_board_passes():
    assert rf.screen(quiet())[1] == []


@pytest.mark.parametrize("net", ["HTX0_P", "USB1_DM", "Net-(U2-LX3)", "DDR_CK_P", "SDC0_CLK", "NEW_NET"])
def test_a_fast_or_unknown_net_too_near_fails(net):
    assert any(f.startswith("GAP") and net in f for f in rf.screen(beside(net, rf.room(net) - .02))[1])
    assert not any(f.startswith("GAP") for f in rf.screen(beside(net, rf.room(net) + .02))[1])


@pytest.mark.parametrize("net", ["+3V3", "PMU_SDA"])
def test_a_rail_or_slow_net_may_run_beside(net):
    assert rf.screen(beside(net, .15))[1] == []


def test_the_loss_counts_beyond_the_gap():
    findings = rf.screen(beside("HTX0_P", rf.GAP + .05))[1]
    assert len(findings) == 1 and findings[0].startswith("LOSS")


def test_another_layer_behind_ground_does_not_count():
    assert rf.screen(beside("HTX0_P", .15, layer="In2.Cu"))[1] == []


def test_missing_ground_under_the_path_fails():
    b = quiet()
    assert any(f.startswith("PLANE") for f in rf.screen(replace(b, zones=[z for z in b.zones if z[0] != "In1.Cu"]))[1])


def test_an_inner_path_is_not_judged_silently():
    b = quiet()
    inner = replace(beside("HTX0_P", .15, layer="In2.Cu"), vias=b.vias)
    inner = replace(inner, tracks=[replace(t, layer="In2.Cu") if t.net in rf.PATH else t for t in inner.tracks])
    with pytest.raises(ValueError, match="only the outer layers"):
        rf.screen(inner)


def test_random_bits_against_the_closed_form():
    """Power density of a random +/-A stream at f: 2 A^2 T sinc^2(f T), here in the middle of a lobe with ideal edges."""
    s = rf.Source("bits", 4e6, 1.)
    f = (rf.CHANNELS[0] + rf.CHANNELS[0]) / 2
    assert isclose(rf.level(s, 0.), (2 * .25 / 4e6 * .5 / (pi * f / 4e6) ** 2 * 20e6) ** .5, rel_tol=.01)


def test_clock_harmonics():
    assert rf.level(rf.Source("tone", 148.5e6, .5), 1e-10) == 0                 # 2376 and 2524.5 MHz, both outside
    assert rf.level(rf.Source("tone", 74.25e6, .5), 1e-10) > 0                  # 2450.25 MHz
    assert rf.level(rf.Source("tone", 26e6, 1.2), 5e-9) > 0


def test_pair_and_direction():
    rows = {r[0]: r for r in rf.screen(beside("HTX0_P", .6))[0]}
    pair = beside("HTX0_P", .6)
    n = replace(pair.tracks[-1], net="HTX0_N", a=(pair.tracks[-1].a[0], pair.tracks[-1].a[1] + .27), b=(pair.tracks[-1].b[0], pair.tracks[-1].b[1] + .27))
    both = {r[0]: r for r in rf.screen(replace(pair, tracks=[*pair.tracks, n]))[0]}
    assert both["HTX0_P"][4] < .7 * rows["HTX0_P"][4] and both["HTX0_N"][4] == 0
    assert isclose(both["HTX0_P"][5], rows["HTX0_P"][5])
    short = {r[0]: r for r in rf.screen(beside("HTX0_P", .6, length=1.))[0]}
    assert isclose(20 * log10(rows["HTX0_P"][4] / short["HTX0_P"][4]), 12, abs_tol=1)


def test_ground_between_needs_width_and_vias():
    b = beside("HTX0_P", .7)
    ours = b.tracks[-1]
    y = ours.a[1] - .05 - .35
    b = replace(b, vias=[v for v in b.vias if v.net != "GND"], zones=[z for z in b.zones if z[0] != "F.Cu"], tracks=[t for t in b.tracks if t.net != "GND" or t.layer != "F.Cu"])
    via = next(v for v in board().vias if v.net == "GND")
    vias = [*b.vias, *(replace(via, x=ours.a[0] + k, y=y) for k in range(5))]

    def volts(width, vias):
        strip = replace(ours, net="GND", w=width, a=(ours.a[0], y), b=(ours.b[0], y))
        return {r[0]: r for r in rf.screen(replace(b, tracks=[*b.tracks, strip], vias=vias))[0]}["HTX0_P"]
    bare, good = volts(.2, b.vias), volts(.2, vias)
    assert isclose(20 * log10(good[4] / bare[4]), -5, abs_tol=.1) and good[5] == bare[5]


def test_ground_between_gives_the_bus_nothing():
    """The 5 dB were calculated for a strip close to the path, not for a line millimetres away."""
    b = quiet()
    assert any(rf.shield(b, "F.Cu")(LineString((t.a, t.b)), p) < 1 for t in b.tracks if t.net == "WL_SDIO_CLK" and t.layer == "F.Cu" for _, p, _ in rf.samples(b, "F.Cu"))
    real, rf.SHIELD = rf.SHIELD, 1.
    try:
        want = {r[0]: r[4] for r in rf.screen(b)[0] if r[6].group == "bus"}
    finally:
        rf.SHIELD = real
    assert want and {r[0]: r[4] for r in rf.screen(b)[0] if r[6].group == "bus"} == want


def test_more_copper_never_counts_less(monkeypatch):
    """Weak copper far away may not thin out the strong part of a line: it was a mean over the whole run once, and the radio's clock came out 4 dB low."""
    def volts(reach):
        monkeypatch.setattr(rf, "SOURCES", {k: replace(s, reach=reach) if s.group == "bus" else s for k, s in rf.SOURCES.items()})
        return next(r for r in rf.screen(quiet())[0] if r[0] == "WL_SDIO_CLK")[4:6]
    near, far = volts(8.), volts(25.)
    assert all(b >= a * .9999 for a, b in zip(near, far))
    assert isclose(rf.strongest([(5., 1.), (100., .1)]), 5 + (rf.QUARTER - 5) * .1) and rf.strongest([(3., 2.)]) == 6


def test_every_fast_net_far_away_is_printed():
    rows, wide = (rf.screen(quiet(), reach=r)[0] for r in (rf.REACH, rf.BUS_REACH))
    assert {r[0] for r in rows} < {r[0] for r in wide} and any(r[2] > rf.REACH and r[6].group != "bus" for r in wide)
    assert rf.totals(wide)[0] >= rf.totals(rows)[0]


def test_over_the_target_with_every_net_is_open_not_pass(monkeypatch, capsys):
    import sys
    real = rf.screen
    monkeypatch.setattr(sys, "argv", ["rf_neighbours.py", str(BOARD)])
    monkeypatch.setattr(rf.routing, "load", lambda *_: quiet())
    want = [rf.totals(real(quiet(), reach=r)[0])[0] for r in (rf.REACH, rf.BUS_REACH)]
    monkeypatch.setattr(rf, "LOSS", sum(want) / 2)
    assert rf.main() and "OPEN:" in capsys.readouterr().out
    monkeypatch.setattr(rf, "LOSS", want[1] * 1.01)
    assert not rf.main() and capsys.readouterr().out.rstrip().endswith("PASS")


def test_usb_alone_may_come_nearer():
    assert rf.room("USB1_DM") == .2 and rf.room("USB1_VBUS_EN") == rf.room("HTX0_P") == rf.GAP


def test_the_clock_counts_in_720p60_only():
    rows, findings = rf.screen(beside("HTXC_P", .6))
    assert findings == [] and rows[0][0] != "HTXC_P"
    assert rf.totals(rf.in_format(rows, 74.25e6))[0] > rf.totals(rows)[0] + 1


def test_zones_of_the_path_count():
    """The feed patch at ANT1 is a zone. A net beside it is judged from its edge, not from the tracks below it."""
    from shapely import box
    b = quiet()
    t = next(t for t in b.tracks if t.net == rf.PATH[0])
    x, y = min(p.x for p in b.pads if p.net in rf.PATH and p.ref == "ANT1") - 2.5, 91.6
    plain = replace(b, tracks=[*b.tracks, replace(t, net="HTX0_P", w=.1, a=(x, y - .4), b=(x, y + .4))])
    zone = replace(plain, zones=[*b.zones, ("F.Cu", rf.PATH[1], box(x + .2, y - .3, x + 2.4, y + .1), *b.zones[0][3:])])
    gap = {k: next(r[2] for r in rf.screen(q)[0] if r[0] == "HTX0_P") for k, q in (("plain", plain), ("zone", zone))}
    assert isclose(gap["zone"], .15, abs_tol=.001) and gap["plain"] > .3
    assert isclose(rf.distances(zone)["HTX0_P"], .15, abs_tol=.001)


def test_the_card_and_radio_clocks_count_far_away():
    """On the board the radio's clock is 4.9 mm from the path. It was missed with REACH alone."""
    rows = {r[0]: r for r in rf.screen(quiet())[0]}
    clock = rows["WL_SDIO_CLK"]
    assert clock[2] > rf.REACH and clock[4] > 0 and clock[6].rate == 40e6 and clock[6].edges == (.8e-9, .3e-9)
    for table in rf.tables(quiet().stack, "F.Cu"):                               # beyond the table it goes on falling as at its end
        at = [table(g)[:2] for g in (1.5, 2., 2.001, 4., 8.)]
        assert all(isclose(x, y, rel_tol=.002) for x, y in zip(at[1], at[2]))
        assert all(8 < 20 * log10(x / y) < 12 for i in (1, 3) for x, y in zip(at[i], at[i + 1 + (i == 1)]))
    assert all(r[2] <= rf.REACH for r in rows.values() if r[6].group != "bus")


def test_the_fast_end_of_the_bus_is_told_apart():
    rows, _ = rf.screen(beside("SDC0_CLK", 2.))
    fast = {r[0]: r for r in rf.fast_bus(rows)}["SDC0_CLK"]
    assert isclose(20 * log10(fast[4] / {r[0]: r for r in rows}["SDC0_CLK"][4]), 20 * log10(.8 / .3), abs_tol=.1)
    assert rf.totals(rf.fast_bus(rows))[0] > rf.totals(rows)[0] > rf.totals(rows, "bus")[0]


def test_the_firmware_gives_the_same_clock():
    text = (BOARD.parents[1] / "firmware/tests/check_built_limits.py").read_text()
    assert f"PORT_HZ = {rf.BUS_HZ:.0f} " in text


def test_unknown_nets_are_named():
    rf.screen(beside("NEW_NET", 1.), unknown := {})
    assert isclose(unknown["NEW_NET"], 1., abs_tol=.02)
    assert rf.source("Net-(U8-L1)").kind == "node" and rf.source("SPI1_CLK").kind == "bits"
