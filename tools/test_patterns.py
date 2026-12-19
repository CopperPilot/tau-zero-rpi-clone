"""Drawing comparisons must cover every fitted occurrence and retain pin 1."""

from pathlib import Path
import json

from rea_hardware import routing as rt, sexpr as sx
from rea_hardware.gates import GateResult, lands, hdi


def test_pattern_coverage():
    root = Path(__file__).resolve().parents[1]
    cfg = json.loads((root / "rea/critical.json").read_text())
    drawings = {
        k: lands.Drawing.model_validate(v) for k, v in cfg["land_patterns"].items()
    }
    refs = {ref for drawing in drawings.values() for ref in drawing.parts}
    assert len(refs) >= 81 and {"ANT1", "CW2", "CW3", "CW6", "L3", "U3", "Y3", "L2", "RC5", "R33", "R47", "R48"} <= refs
    assert drawings["Chilisin HEI252012A"].lands["1"].size == (0.8, 2.3)
    assert drawings["Silergy SY8089AAC"].lands["1"].at == (-0.95, 1.2)
    pcb = next((root / "hardware").glob("*.kicad_pcb"))
    result = GateResult("lands", "electrical", "Declared land patterns")
    lands.check(sx.load(pcb), drawings, result)
    assert result.status == "PASS", result.findings
    assert (
        sum(
            a["numbered_pads"]
            for d in result.metrics["land_patterns"].values()
            for a in d["parts"].values()
        )
        >= 147
    )
    assert refs <= set(cfg["bodies"])
    r = GateResult("hdi", "electrical", "Via review")
    hdi.screen(rt.load(pcb), hdi.Profile.model_validate(cfg["jlc_hdi"]), r)
    crosses = r.metrics["drill_edge_crossings"]
    assert len(crosses) <= 31
    assert not {x["pad"].split(".")[0] for x in crosses} & refs


def test_classified_assembly_coverage():
    from rea_hardware import smd_spacing
    from rea_hardware.gates import critical

    root = Path(__file__).resolve().parents[1]
    cfg = critical.Design.model_validate_json((root / "rea/critical.json").read_text())
    spacing = smd_spacing.screen(
        next((root / "hardware").glob("*.kicad_pcb")),
        sizes={k: v.size_mm for k, v in cfg.bodies.items()},
        classes={k: v.spacing_class for k, v in cfg.bodies.items() if v.spacing_class},
    )
    assert len(set(spacing["evaluated_refs"])) == spacing["checked"] >= 162
    assert set(cfg.land_patterns["Yageo RC0201"].parts) <= set(spacing["evaluated_refs"])
    assert "U3" in spacing["evaluated_refs"]
    assert len(spacing["pairs"]) <= 39


def test_typec_retention_slots_and_mask_spacing():
    root = Path(__file__).resolve().parents[1]
    board = rt.load(next((root / "hardware").glob("*.kicad_pcb")))
    r = GateResult("hdi", "electrical", "Shell retention")
    hdi._slot_rings(board, r)
    slots = {
        p["pad"]: p
        for p in r.metrics["plated_slot_rings"]
        if p["pad"].startswith("TYPEC")
    }
    assert len(slots) == 8
    assert all(s["minimum_mm"] >= 0.15 for s in slots.values())
    assert all(s["side_mm"] >= 0.20 for s in slots.values())
    by_ref = {f"{p.ref}.{p.num}": p for p in board.pads if p.num}
    for ref in ("TYPEC1", "TYPEC2"):
        for i in range(1, 5):
            pad = by_ref[f"{ref}.{i}"]
            assert pad.drill == 0.65 and pad.slot_axis == "y"
            assert pad.slot_length == (1.7 if i in (1, 4) else 1.4)
    for shell, divider in [("TYPEC1.4", "R47.1"), ("TYPEC2.1", "R48.2")]:
        assert by_ref[shell].geom().distance(by_ref[divider].geom()) > 0.15


def test_rf_window_and_full_feed():
    from rea_hardware.gates import rf_path

    root = Path(__file__).resolve().parents[1]
    cfg = json.loads((root / "rea/critical.json").read_text())
    spec = rf_path.Profile.model_validate(cfg["rf_path"])
    assert spec.window_mm == (145.5, 90, 150.5, 93)
    assert spec.width_mm == 0.108
    assert spec.endpoints == ("R10.2", "FL1.3")
    assert cfg["land_patterns"]["Johanson 2450AT07"]["sha256"] == spec.sha256
    board = rt.load(next((root / "hardware").glob("*.kicad_pcb")))
    r = GateResult("rf", "electrical", "RF copper")
    rf_path.check(board, sx.load(board.path), spec, r)
    assert r.status == "PASS", r.findings
    row = r.metrics["rf_path"]
    assert len(row["aperture"]) == 10 and row["edge_margin_mm"] >= 0.01049
    assert row["uncovered_mm2"] == 0 and row["max_bend_deg"] <= 45.001
