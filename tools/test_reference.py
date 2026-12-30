"""Ground under the HDMI, USB, Wi-Fi and RF lines. test_process_6l.py has the memory lines, before and after a refill."""
import json
import math

import pytest
from rea_hardware import routing
from rea_hardware.gates import GateResult, reference
from rescope import limits
from rescope.frame import layer
from rescope.make_critical import ROOT, STEM

CLOCK_ROW = "reference.HTXC.uncovered_mm"      # draft B34 in docs/fab/COMMON_ROWS.md: the two lines of the HDMI clock alone


def exits(board, net):
    """(vias of the line, exits: the layers on which its track leaves each of them)"""
    vias = [v for v in board.vias if v.net == net]
    return len(vias), sum(len({t.layer for t in board.tracks if t.net == net and any(math.dist(end, (v.x, v.y)) <= v.size / 2 for end in (t.a, t.b))}) for v in vias)


def clock_faults(uncovered_mm, away_mm, vias, leaving, waived):
    """What is wrong with one line of the HDMI clock. Without the row: 0.60 mm without GND in all. With it: up to 1.50 mm, at no more than two vias
    and five exits. In both cases nothing farther than 0.30 mm (via_exit_mm) from the centre of an own via."""
    row = waived.get(CLOCK_ROW)
    limit = .60 if row is None else min(row, 1.50)
    return ([f"{away_mm} mm away from its vias"] if away_mm else []) + ([f"{uncovered_mm} mm without GND, limit {limit}"] if uncovered_mm > limit else []) + (
        [f"{vias} vias and {leaving} exits, the row is for two and five"] if row is not None and (vias > 2 or leaving > 5) else [])


def test_only_the_row_widens_the_clock_and_only_as_far_as_it_says():
    row = {CLOCK_ROW: 1.5}
    assert clock_faults(1.437, 0, 2, 5, {}) and clock_faults(.61, 0, 1, 2, {}) and not clock_faults(.60, 0, 2, 5, {})
    assert not clock_faults(1.437, 0, 2, 5, row) and not clock_faults(1.50, 0, 2, 5, row)
    assert clock_faults(1.501, 0, 2, 5, row) and clock_faults(1.6, 0, 2, 5, {CLOCK_ROW: 9.})
    assert clock_faults(1.437, .01, 2, 5, row) and clock_faults(1.437, 0, 3, 5, row) and clock_faults(1.437, 0, 2, 6, row)


@pytest.fixture(scope="module")
def measured():
    cfg = json.loads((ROOT / "rea/critical.json").read_text())
    profile = reference.Profile.model_validate(cfg["filled_reference"])
    nets = {n for g in cfg["groups"] if not g["name"].startswith("DDR_") for n in g["nets"]}
    result = GateResult("reference", "electrical", "Check saved return coverage")
    board = routing.load(ROOT / f"hardware/{STEM}.kicad_pcb")
    reference.check(board, profile, nets, result)
    return profile, nets, result, board


def test_reference_planes_of_this_board(measured):
    profile, nets, result, _ = measured
    assert profile.net == "GND" and profile.via_exit_mm <= .30 and profile.max_gap_mm <= .50
    # The outer layers face the plane next to them, the inner signal layer the ground plane behind the thin prepreg.
    assert profile.layers["F.Cu"] == "In1.Cu" and profile.layers["B.Cu"] == "In4.Cu"
    assert profile.layers[layer("In2.Cu")] == layer("In3.Cu")
    rows = result.metrics["filled_reference"]["nets"]
    assert nets <= rows.keys() and len(nets) == 16
    assert {"WL_SDIO_CLK", "/Wi-Fi BT AP6212/WL_LPO", "/Wi-Fi BT AP6212/RF_LINE"} <= rows.keys()


def test_actual_clock_reference_away_from_vias(measured):
    _, _, result, board = measured
    waived = limits.waived()
    actual = result.metrics["filled_reference"]["nets"]
    assert result.status == "PASS", result.findings
    for name in ("HTXC_N", "HTXC_P"):
        assert not clock_faults(actual[name]["uncovered_mm"], actual[name]["away_from_vias_mm"], *exits(board, name), waived), name
