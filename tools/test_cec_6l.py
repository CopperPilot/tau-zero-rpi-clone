"""Confirm the HDMI pull-up branch, side, anode and cathode after refill."""
import math
from pathlib import Path
from types import SimpleNamespace

from rea_hardware import rail_islands, routing
from rea_hardware.gates import ddr, local_power

BOARD = Path(__file__).resolve().parents[1] / "hardware/tau-zero-rpi-clone.kicad_pcb"


# 200 pF for the whole device (HDMI 1.3a, CEC line capacitance), less D17 (B5819WS, at most 120 pF at 4 V, sheet p1), one line of ED7 (at most
# 0.8), U1 (5) and the contact of HDMI1 (2, assumed). That holds at 100 kHz, D17 behind its 27 kOhm; at a slow edge all of D17 counts.
# Copper at upper values for this stackup, 0.2 pF/mm of track and 0.5 pF a via, on both sides of RH6.
LINE_PF = 200. - 120. - .8 - 5. - 2.


def line_pf(copper, nets):
    return sum(.2 * math.dist(t.a, t.b) for t in copper.tracks if t.net in nets) + sum(.5 for v in copper.vias if v.net in nets)


def test_a_long_line_has_too_much_capacitance():
    def board(mm):
        return SimpleNamespace(tracks=[SimpleNamespace(net="a", a=(0, 0), b=(mm, 0)), SimpleNamespace(net="other", a=(0, 0), b=(999, 0))],
                               vias=[SimpleNamespace(net="b")] * 4)
    assert line_pf(board(350), {"a", "b"}) < LINE_PF < line_pf(board(352), {"a", "b"})


def test_cec_bias_and_connector_legs():
    pairs = [("D17.2", "RH7.1"), ("HDMI1.14", "D17.1"), ("HDMI1.14", "ED7.4"),
             ("HDMI1.14", "RH6.2"), ("RH7.2", "U2.12")]
    out = rail_islands.check_refill(BOARD, required=pairs)
    assert out["stable"] and len(out["connections"]) == len(pairs)
    assert all(c["connected"] for c in out["connections"]), out["connections"]
    pcb, copper = ddr.load(BOARD), routing.load(BOARD)
    pins = {f"{p.ref}.{p.num}": p.net for p in copper.pads}
    assert pins["RH7.2"] == "+3V3_VCC_IO"
    assert pins["D17.2"] == pins["RH7.1"] == "Net-(D17-A)"
    assert pins["D17.1"] == pins["HDMI1.14"] and pins["D17.1"].endswith("/HDMI_CEC")
    # Local layout regression budgets, including the traversed part of the barrel. D17 has no length: it is the diode of the pull-up,
    # not a clamp, so only its place in the net and the capacitance of the line count.
    for (a, b), limit in ((pairs[0], 1.6), (pairs[2], 22), (pairs[3], 22)):
        link = local_power.Link(pads=(a, b), net=pins[a], max_mm=limit, basis="CEC layout")
        assert local_power.length(pcb, copper, link) <= limit, link
    nets = {pins["U1.G17"], pins["HDMI1.14"]}
    assert len(nets) == 2 and pins["RH6.2"] in nets and pins["RH6.1"] in nets
    assert 0 < line_pf(copper, nets) <= LINE_PF
