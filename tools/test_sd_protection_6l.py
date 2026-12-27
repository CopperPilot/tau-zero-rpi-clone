"""Both ends of the card data nets and their two-plane return must be present."""
import json
from pathlib import Path

import pytest

from rescope.frame import layer
from rescope.sd_protection import measure

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def test_sd_protection_leads_and_return():
    result = measure(BOARD)
    assert result.status == "PASS", result.findings
    cfg = result.metrics["profile"]
    assert cfg["ground_net"] == "GND" and set(cfg["planes"]) == {layer("In1.Cu"), layer("In3.Cu")}
    assert cfg["max_contact_transitions"] == 1
    assert cfg["max_contact_mm"] <= 8 and cfg["max_return_mm"] <= .25
    for row in result.metrics["clamps"].values():
        assert row["return_mm"] == 0
        assert len(row["contact_transitions"]) == 1
        assert row["load_mm"] > row["contact_mm"]


def test_sd_protection_requires_exact_assignment(tmp_path):
    cfg = json.loads((ROOT / "rea/clamps-sd-6l.json").read_text())
    cfg["branches"]["SDC0_D1"]["load"] = "U1.J3"
    (tmp_path / "rea").mkdir()
    (tmp_path / "rea/clamps-sd-6l.json").write_text(json.dumps(cfg))
    with pytest.raises(ValueError):
        measure(BOARD, tmp_path)


def test_sd_board_flight_includes_both_clock_legs_and_all_card_data():
    """Project regression limits only. These omit the card, drivers and series R delay."""
    from rea_hardware import route_paths

    ref = ("U1.K1", "RS4.2", "RS4.1", "TF1.5")
    group = [ref, ("U1.K3", "TF1.3"), ("U1.J3", "TF1.7"), ("U1.J2", "TF1.8"),
             ("U1.L3", "TF1.1"), ("U1.L2", "TF1.2")]
    timing = route_paths.measure(BOARD, group, reference_path=ref, max_skew_ps=120., max_mm={ref: 35.})
    assert timing["passed"], timing
    assert timing["paths"][0]["transitions"] <= 2
    assert timing["relative_flight"]["span_ps"] <= 136.
