"""Confirm the HDMI pull-up branch, side, anode and cathode after refill."""
from pathlib import Path

from rea_hardware import rail_islands, routing
from rea_hardware.gates import ddr, local_power

BOARD = Path(__file__).resolve().parents[1] / "hardware/tau-zero-rpi-clone.kicad_pcb"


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
    # Local layout regression budgets, including the traversed part of the barrel.
    for (a, b), limit in zip(pairs[:-1], (1.6, 5.5, 22, 22), strict=True):
        link = local_power.Link(pads=(a, b), net=pins[a], max_mm=limit, basis="CEC layout")
        assert local_power.length(pcb, copper, link) <= limit, link
