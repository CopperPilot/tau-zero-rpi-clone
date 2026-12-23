"""Frozen six-layer assignments. Keep reference geometry in the drawing register."""
import json
from pathlib import Path

from rea_hardware import sexpr
from rea_hardware.gates import GateResult, lands

ROOT = Path(__file__).resolve().parents[1]


def audit():
    drawings = json.loads((ROOT / "rea/critical.json").read_text())["land_patterns"]
    placements = json.loads((ROOT / "rea/lands-6l.json").read_text())
    specs = {}
    for name, assignment in placements.items():
        drawing = drawings[name]
        if set(assignment) != {"parts", "bottom_refs"}:
            raise ValueError(f"Unexpected drawing override for {name}")
        if not set(assignment["parts"].values()) <= set(drawing["parts"].values()):
            raise ValueError(f"Unverified supplier code for {name}")
        specs[name] = lands.Drawing.model_validate(drawing | assignment)
    result = GateResult("lands", "electrical", "Six-layer land patterns")
    board = sexpr.load(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    lands.check(board, specs, result)
    return result, specs


def test_6l_registered_lands():
    result, specs = audit()
    assert result.status == "PASS", result.findings
    assert sum(len(s.parts) for s in specs.values()) >= 125
    assert sum(len(s.bottom_refs) for s in specs.values()) >= 75
    assert "Y3" in specs["SCTF 1CKM"].bottom_refs
    assert "R33" in specs["Yageo RC0201"].bottom_refs
    assert specs["SCTF 1CKM"].lands["1"].at == (-0.7, 0.5)
