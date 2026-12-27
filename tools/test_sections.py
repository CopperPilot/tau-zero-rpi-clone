"""Uniform-line screen: every routed length is either modelled or reported as not modelled."""
import json

import pytest
from rea_hardware import routing
from rea_hardware.gates import GateResult, critical, line_sections
from rescope.make_critical import ROOT, STEM


def test_measured_lines_distinguish_open_geometry_and_stack_effects():
    cfg = critical.Design.model_validate(json.loads((ROOT / "rea/critical.json").read_text()))
    board = routing.load(ROOT / f"hardware/{STEM}.kicad_pcb")
    # JLC06161H-1080A: 1080 prepreg outside, 3313 between the second and third inner layer.
    assert [gap for gap, _ in board.stack.gaps] == pytest.approx([.0764, .6, .0918, .6, .0764])
    result = GateResult("lines", "electrical", "Sections")
    line_sections.check(board, cfg.groups, cfg.line_sections, result)
    paths = result.metrics["line_sections"]["paths"]
    # 1 clock, 2 strobes, 25 address and control, 18 data and mask, 4 HDMI, 4 USB, 1 antenna feed.
    assert len(paths) == 55
    assert {k for k in paths if k.startswith("USB")} == {f"USB{i}_DP/USB{i}_DM" for i in range(4)}
    for path in paths.values():
        assert path["outside_mm"] <= path["modeled_mm"] + 1e-6
        for length, rest in zip(path["length_mm"], path["unmodeled_mm"], strict=True):
            assert path["modeled_mm"] + rest == pytest.approx(length, abs=1e-6)
    want = {"/Wi-Fi BT AP6212/RF_LINE": 50, "DDR_A0": 50, "DDR_DQS1_P/DDR_DQS1_N": 100, "HTXC_P/HTXC_N": 100, "USB1_DP/USB1_DM": 90}
    assert {k: paths[k]["target_ohm"] for k in want} == want
    assert paths["USB2_DP/USB2_DM"]["modeled_mm"] > 6
