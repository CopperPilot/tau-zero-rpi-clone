"""Audit the fitted memory and radio against independent source tables and drawings."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from rea_hardware import sexpr, smd_spacing
from rea_hardware.gates import GateResult, lands, pin_table

ROOT = Path(__file__).resolve().parents[2]
STEM = "tau-zero-rpi-clone"


def audit(root=ROOT, tables=ROOT / "rea/parts-6l.json"):
    register = json.loads(tables.read_text())
    specs = {ref: pin_table.Table.model_validate(row) for ref, row in register["pin_tables"].items()}
    drawings = {name: lands.Drawing.model_validate(row) for name, row in register["land_patterns"].items()}
    if {ref: len(t.pins) for ref, t in specs.items()} != {"UD1": 96, "UW1": 47}:
        raise ValueError("Require the 96-ball Samsung and all 47 AMPAK contacts")
    registered = {ref: (code, set(d.lands)) for d in drawings.values() for ref, code in d.parts.items()}
    if registered != {ref: (s.lcsc, set(s.pins)) for ref, s in specs.items()}:
        raise ValueError("Reference drawings must cover the same parts and pins")
    project = root / "hardware" / STEM
    pcb = sexpr.load(project.with_suffix(".kicad_pcb"))
    result = GateResult("parts-6l", "electrical", "Fitted memory and radio")
    pin_table.check(pcb, project.with_suffix(".kicad_sch"), specs, result)
    lands.check(pcb, drawings, result)
    # The module has a project-local footprint. Preserve the earlier QFN comparison
    # and use the manufacturer's nominal outline, never an inference from its name.
    result.metrics["spacing_screen"] = smd_spacing.screen(
        project.with_suffix(".kicad_pcb"), sizes={"UW1": (12, 12)}, classes={"UW1": "QFN"})
    if "UW1" in result.metrics["spacing_screen"]["unclassified"]:
        result.error("Missing radio in assembly spacing screen", "UW1")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    report = audit(args.root.resolve())
    print(json.dumps(asdict(report), indent=2))
    raise SystemExit(0 if report.status == "PASS" else 1)
