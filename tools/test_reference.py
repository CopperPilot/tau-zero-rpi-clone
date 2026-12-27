"""Ground under the HDMI, USB, Wi-Fi and RF lines. test_process_6l.py has the memory lines, before and after a refill."""
import json

import pytest
from rea_hardware import routing
from rea_hardware.gates import GateResult, reference
from rescope.frame import layer
from rescope.make_critical import ROOT, STEM


@pytest.fixture(scope="module")
def measured():
    cfg = json.loads((ROOT / "rea/critical.json").read_text())
    profile = reference.Profile.model_validate(cfg["filled_reference"])
    nets = {n for g in cfg["groups"] if not g["name"].startswith("DDR_") for n in g["nets"]}
    result = GateResult("reference", "electrical", "Check saved return coverage")
    reference.check(routing.load(ROOT / f"hardware/{STEM}.kicad_pcb"), profile, nets, result)
    return profile, nets, result


def test_reference_planes_of_this_board(measured):
    profile, nets, result = measured
    assert profile.net == "GND" and profile.via_exit_mm <= .30 and profile.max_gap_mm <= .50
    # The outer layers face the plane next to them, the inner signal layer the ground plane behind the thin prepreg.
    assert profile.layers["F.Cu"] == "In1.Cu" and profile.layers["B.Cu"] == "In4.Cu"
    assert profile.layers[layer("In2.Cu")] == layer("In3.Cu")
    rows = result.metrics["filled_reference"]["nets"]
    assert nets <= rows.keys() and len(nets) == 16
    assert {"WL_SDIO_CLK", "/Wi-Fi BT AP6212/WL_LPO", "/Wi-Fi BT AP6212/RF_LINE"} <= rows.keys()


def test_actual_clock_reference_away_from_vias(measured):
    _, _, result = measured
    actual = result.metrics["filled_reference"]["nets"]
    assert result.status == "PASS", result.findings
    for name in ("HTXC_N", "HTXC_P"):
        assert actual[name]["away_from_vias_mm"] == 0
        assert actual[name]["uncovered_mm"] <= .60
