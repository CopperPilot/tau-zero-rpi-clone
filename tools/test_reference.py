from pathlib import Path
import json

from rea_hardware import routing as rt
from rea_hardware.gates import GateResult, reference

ROOT = Path(__file__).resolve().parents[1]


def test_actual_clock_reference_away_from_vias():
    cfg = json.loads((ROOT / "rea/critical.json").read_text())
    profile = reference.Profile.model_validate(cfg["filled_reference"])
    assert profile.net == "GND"
    assert profile.via_exit_mm <= .30
    assert profile.max_gap_mm <= .50
    assert profile.layers["In6.Cu"] == "In8.Cu"
    nets = {net for group in cfg["groups"] for net in group["nets"]}
    result = GateResult("reference", "electrical", "Check saved return coverage")
    board = rt.load(next((ROOT / "hardware").glob("*.kicad_pcb")))
    reference.check(board, profile, nets, result)
    actual = result.metrics["filled_reference"]["nets"]
    assert result.status == "PASS", result.findings
    for name in ("HTXC_N", "HTXC_P"):
        assert actual[name]["away_from_vias_mm"] == 0
        assert actual[name]["uncovered_mm"] <= .60
