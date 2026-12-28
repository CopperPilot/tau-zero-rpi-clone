"""Drawing comparisons must cover every fitted occurrence and retain pin 1."""

from pathlib import Path
import json

from rea_hardware import routing as rt, sexpr as sx
from rea_hardware.gates import GateResult, lands, hdi


def test_pattern_coverage():
    root = Path(__file__).resolve().parents[1]
    cfg = json.loads((root / "rea/critical.json").read_text())
    drawings = {k: lands.Drawing.model_validate(v) for k, v in cfg["land_patterns"].items()}
    refs = {ref for drawing in drawings.values() for ref in drawing.parts}
    assert len(refs) >= 150 and {"ANT1", "L2", "R33", "R47", "R48", "RE2", "U3", "U4", "U5", "U7", "UD1", "UW1", "Y3"} <= refs
    assert drawings["Chilisin HEI252012A"].lands["1"].size == (0.8, 2.3)
    assert drawings["Silergy SY8089AAC"].lands["1"].at == (-0.95, 1.2)
    result = GateResult("lands", "electrical", "Declared land patterns")
    lands.check(sx.load(next((root / "hardware").glob("*.kicad_pcb"))), drawings, result)
    assert result.status == "PASS", result.findings
    numbered = [a["numbered_pads"] for d in result.metrics["land_patterns"].values() for a in d["parts"].values()]
    assert len(numbered) == len(refs) and sum(numbered) >= 2 * len(refs)
    # The connectors and the tantalum capacitor have no body entry. rescope/parts.py screens the spacing of D1 and D2.
    assert refs - set(cfg["bodies"]) == {"CP26", "D1", "D2", "TF1", "TYPEC1", "TYPEC2"}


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
    assert not unreviewed(spacing["pairs"])


def unreviewed(pairs):
    """Pairs under the JLCPCB table that rea/assembly-pairs.json does not list, or lists with a larger minimum."""
    root = Path(__file__).resolve().parents[1]
    groups = json.loads((root / "rea/assembly-pairs.json").read_text())["groups"]
    listed = {tuple(sorted(pair)): g["minimum_mm"] for g in groups for pair in g["pairs"]}
    assert len(listed) == sum(len(g["pairs"]) for g in groups) and all(g["reason"] and g["minimum_mm"] >= .25 for g in groups)
    return [(*p["refs"], p["gap_mm"], p["recommended_mm"]) for p in pairs if p["gap_mm"] < listed.get(tuple(p["refs"]), 9)]


def test_only_reviewed_pairs_may_be_under_the_table():
    row = dict(refs=["LP2", "U2"], gap_mm=.3, recommended_mm=1.0)
    assert not unreviewed([row])
    assert unreviewed([row | {"gap_mm": .24}]) and unreviewed([row | {"refs": ["R44", "U4"]}])
    cluster = dict(refs=["U1", "UD1"], gap_mm=1.985, recommended_mm=2.0)
    assert not unreviewed([cluster]) and unreviewed([cluster | {"gap_mm": 1.97}])


def test_listed_pairs_quote_the_row_of_their_own_packages():
    """0.25 mm, chip 1206 to a smaller chip, used to stand as JLCPCB's figure for chips beside a QFN or BGA."""
    from rea_hardware import smd_spacing
    from rea_hardware.gates import critical

    root = Path(__file__).resolve().parents[1]
    cfg = critical.Design.model_validate_json((root / "rea/critical.json").read_text())
    sides, _ = smd_spacing.body_shapes(next((root / "hardware").glob("*.kicad_pcb")), sizes={k: v.size_mm for k, v in cfg.bodies.items()},
                                       classes={k: v.spacing_class for k, v in cfg.bodies.items() if v.spacing_class}, problems=[])
    package = {ref: kind for parts in sides.values() for ref, kind, _ in parts}
    groups = json.loads((root / "rea/assembly-pairs.json").read_text())["groups"]
    for g in groups:
        for a, b in g["pairs"]:
            assert g["jlcpcb_recommends_mm"] == smd_spacing._minimum(package[a], package[b]) > g["minimum_mm"], (a, b)
    # Independent review, 28 Dec 2026: only these. Every other pair moves apart.
    assert {tuple(p): g["minimum_mm"] for g in groups for p in g["pairs"]} == {
        **dict.fromkeys([("LP2", "U2"), ("LP3", "U2"), ("LW1", "UW1"), ("CW22", "UW1"), ("CW25", "UW1"), ("CW20", "UW1"), ("RW20", "UW1")], .25),
        ("U1", "UD1"): 1.98}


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
