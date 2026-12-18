import json
from pathlib import Path

from rea_hardware import routing as rt
from rea_hardware.gates import GateResult, reference

ROOT = Path(__file__).resolve().parents[1]


def test_no_local_pour_encroachment():
    cfg = json.loads((ROOT / "rea/critical.json").read_text())
    profile = reference.Profile.model_validate(cfg["filled_reference"])
    assert (
        profile.local_pours.coplanar_widths >= 3
        and profile.local_pours.adjacent_mm >= 0.10
    )
    nets = {n for group in cfg["groups"] for n in group["nets"]}
    result = GateResult("ref", "electrical", "Ground and local power")
    board = rt.load(next((ROOT / "hardware").glob("*.kicad_pcb")))
    reference.check(board, profile, nets, result)
    assert result.status == "PASS", result.findings
    pours = result.metrics["filled_reference"]["local_pours"]
    assert {v["net"].split("/")[-1] for v in pours} >= {
        "+5V",
        "+3V3",
        "USB1_VBUS",
        "TYPEC1_VBUS",
    }
    assert all(v["area_mm2"] > 0 and not v["violations"] for v in pours)
