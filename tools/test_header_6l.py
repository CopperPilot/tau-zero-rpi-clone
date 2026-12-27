"""Preserve the two physical I2C2 assignments in the fixed 40-pin header."""
from pathlib import Path

from rea_hardware import rail_islands, routing
from rescope.frame import layer

BOARD = Path(__file__).resolve().parents[1] / "hardware/tau-zero-rpi-clone.kicad_pcb"
PINS = {"I2C2_SDA_PI10": ("U1.L5", "DP40.27"), "I2C2_SCL_PI9": ("U1.D5", "DP40.28")}


def test_id_bus_geometry_and_refilled_connections():
    board = routing.load(BOARD)
    for net, pins in PINS.items():
        assert {f"{p.ref}.{p.num}" for p in board.pads if p.net == net} == set(pins)
        wires = [t for t in board.tracks if t.net == net]
        assert wires and all(t.layer in {"F.Cu", layer("In2.Cu"), "B.Cu"} and t.w >= .13 for t in wires)
        assert sum(t.length for t in wires) <= 15
        vias = [v for v in board.vias if v.net == net]
        assert len(vias) <= 2
        assert all(v.drill >= .15 and v.size >= .30 and v.size - v.drill >= .15 - 1e-9 for v in vias)
    result = rail_islands.check_refill(BOARD, list(PINS.values()))
    assert result["stable"] and len(result["connections"]) == 2
    assert all(item["connected"] for item in result["connections"])
