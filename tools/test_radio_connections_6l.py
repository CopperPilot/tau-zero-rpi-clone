"""Radio routing is a prerequisite for sequence analysis, never a timing pass."""
from pathlib import Path

from rescope.radio_connections import inspect


def test_wake_and_supply_islands_survive_a_refill():
    path = Path(__file__).resolve().parents[1] / "hardware/tau-zero-rpi-clone.kicad_pcb"
    result = inspect(path)
    assert result["stable"] and result["passed"], [s for s in result["connections"] if not s["connected"]]
    assert len(result["connections"]) == 23
