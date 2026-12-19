from pathlib import Path

import pytest
from channel_sections import STACKS, alternate
from rea_hardware import routing as rt
from rea_hardware.gates import GateResult, critical, line_sections


def test_measured_lines_distinguish_open_geometry_and_stack_effects():
    root = Path(__file__).resolve().parents[1]
    cfg = critical.Design.model_validate_json((root / "rea/critical.json").read_bytes())
    b = rt.load(next((root / "hardware").glob("*.kicad_pcb")))
    dims = [(0.25, 0.0152), (0.20, 0.030), (0.10, 0.030)]
    for name, (core, foil) in zip(STACKS, dims, strict=True):
        st = alternate(b.stack, name)
        assert st.gaps[1][0] == core and st.cu_t["In2.Cu"] == foil
        assert len(st.gaps) == 9 and st.gaps == st.gaps[::-1]
        if name == STACKS[1]:
            assert st.gaps[2] == (0.074, 4.10)
    assert b.stack.gaps[1][0] == 0.075
    r = GateResult("lines", "electrical", "Sections")
    line_sections.check(b, cfg.groups, cfg.line_sections, r)
    paths = r.metrics["line_sections"]["paths"]
    assert len(paths) == 60
    assert {k for k in paths if k.startswith("USB")} == {
        f"USB{i}_DP/USB{i}_DM" for i in range(4)
    }
    for path in paths.values():
        assert path["outside_mm"] <= path["modeled_mm"] + 1e-6
        for a, rest in zip(path["length_mm"], path["unmodeled_mm"], strict=True):
            assert path["modeled_mm"] + rest == pytest.approx(a, abs=1e-6)
    assert paths["RF_LINE"]["target_ohm"] == 50
    assert paths["DDR_DQS1_P/DDR_DQS1_N"]["target_ohm"] == 100
    assert paths["USB1_DP/USB1_DM"]["target_ohm"] == 90
    assert paths["USB2_DP/USB2_DM"]["modeled_mm"] > 10


def test_layer_sweep_cannot_reuse_a_screened_return():
    from layer_sweep import study

    root = Path(__file__).resolve().parents[1]
    cfg = critical.Design.model_validate_json((root / "rea/critical.json").read_bytes())
    stats = study(next((root / "hardware").glob("*.kicad_pcb")), cfg)
    assert stats["total"] == 720
    assert (
        0
        < stats["no_worse_distance_and_overlap"]
        <= stats["old_ground_unscreened"]
        < 720
    )
    for item in ("best_guarded", "old"):
        assert stats[item]["screened_old_GND_mm"] == 0
    assert stats["best_guarded"]["errors"] <= stats["old"]["errors"]
    assert (
        stats["best_guarded"]["close_broadside_mm"]
        <= stats["old"]["close_broadside_mm"]
    )
    assert len(stats["calculator"]) == 10
    assert stats["calculator"][1]["reference"] == ["In1.Cu", "In4.Cu"]
    assert stats["calculator"][6]["reference"] == ["In1.Cu", "In3.Cu"]
    assert max(abs(e["difference_percent"]) for e in stats["calculator"]) < 6
