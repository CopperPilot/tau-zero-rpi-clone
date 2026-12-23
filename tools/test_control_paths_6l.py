"""Refill and pad-specific routing checks for the resistor moves."""
from pathlib import Path

from rea_hardware.gates import run_gates
from rescope.control_paths import inspect

ROOT = Path(__file__).resolve().parents[1]


def test_controls_survive_refill_and_have_explicit_copper_paths():
    report = inspect()
    assert len(report["refill"]["connections"]) == 78
    assert len(report["routes"]) == 45
    assert {"U1.B17-RS9.2", "U1.B17-TP1.1", "RS9.1-U2.12", "RS7.1-RP7.1", "U2.13-RS1.2",
            "U1.A16-RS1.1", "RS1.1-CS3.1"} <= report["routes"].keys()
    assert report["passed"], report


def test_moved_resistors_keep_clear_of_plated_lands():
    refs = set("RC1 RC3 R4 R6 RS7 RP5 RP7 R23 RD5 RH13 R42".split())
    check, = run_gates(ROOT, only=["board.tht_smd"], offline=True)["results"]
    assert check["status"] in {"PASS", "WARN"}
    m = check["metrics"]["tht_smd"]
    assert m["min_mm"] >= 2.03 and m["review_mm"] >= 3.05
    close = [r for r in m["rows"] if r["band"] == "below_min"
             and r["smd"].split(".")[0] in refs]
    assert not close, close
