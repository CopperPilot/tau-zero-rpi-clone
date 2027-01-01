"""Audit the fitted power, memory, radio and USB parts against independent source tables and drawings."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path

from rea_hardware import kicad, routing, sexpr, smd_spacing
from rea_hardware.gates import GateResult, lands, package_keepout, pin_table

ROOT = Path(__file__).resolve().parents[2]
SHUNTS = ("ED2", "ED3", "ED4", "ED13", "ED14")
PMIC_INDUCTORS = ("LP1", "LP2", "LP3")
CLAMPS = ("ED7", "ED9", "ED10", "ED15", "ED17")
USB_CLAMPS = ("ED11", "ED12", "ED28", "ED29")
STEM = "tau-zero-rpi-clone"


def audit(root=ROOT, tables=ROOT / "rea/parts-6l.json"):
    register = json.loads(tables.read_text())
    specs = {ref: pin_table.Table.model_validate(row) for ref, row in register["pin_tables"].items()}
    drawings = {name: lands.Drawing.model_validate(row) for name, row in register["land_patterns"].items()}
    legacy = json.loads((root / "rea/critical.json").read_text())["land_patterns"]
    placements = json.loads((root / "rea/lands-6l.json").read_text())
    for name, digest in register["shared_land_patterns"].items():
        drawing, assignment = legacy[name], placements[name]
        if (drawing["sha256"] != digest or name in drawings
                or set(assignment) != {"parts", "bottom_refs"}
                or assignment["parts"] != drawing["parts"]):
            raise ValueError(f"Changed shared drawing {name}")
        drawings[name] = lands.Drawing.model_validate({**drawing, **assignment})
    expected = {"TF1": 14, "D1": 2, "D2": 2, "D17": 2, "CP26": 2, "U3": 5, "L2": 2, "U4": 6, "U5": 6, "U9": 6, "U8": 10, "U10": 7, "L3": 2, "U7": 12, "UD1": 96, "UW1": 47, **dict.fromkeys(USB_CLAMPS, 2), "ED30": 2, "TYPEC1": 16, "TYPEC2": 16, **dict.fromkeys(SHUNTS, 2), **dict.fromkeys(PMIC_INDUCTORS, 2), **dict.fromkeys(CLAMPS, 10)}
    if {ref: len(t.pins) for ref, t in specs.items()} != expected:
        raise ValueError("Require microSD socket, both LEDs, CEC diode, polarized bulk capacitor, regulator, five power inductors, switches, boost converter, AVCC regulator, controller, Samsung, AMPAK, five single USB-C clamps, five TECH PUBLIC arrays, five Nexperia protectors and both HRO ports")
    registered = {ref: (code, set(d.lands)) for d in drawings.values() for ref, code in d.parts.items()}
    if sum(len(d.parts) for d in drawings.values()) != len(registered):
        raise ValueError("Duplicate drawing assignment")
    if registered != {ref: (s.lcsc, set(s.pins)) for ref, s in specs.items()}:
        raise ValueError("Reference drawings must cover the same parts and pins")
    for ref, spec in specs.items():
        drawing = next(d for d in drawings.values() if ref in d.parts)
        if spec.plated_pins != drawing.plated_drills_mm.keys() or spec.locating_holes != len(drawing.locating_holes):
            raise ValueError(f"Drilled features differ for {ref}")
    project = root / "hardware" / STEM
    pcb = sexpr.load(project.with_suffix(".kicad_pcb"))
    result = GateResult("parts-6l", "electrical", "Fitted parts, pins, lands and mounting restrictions")
    pin_table.check(pcb, project.with_suffix(".kicad_sch"), specs, result)
    lands.check(pcb, drawings, result)
    exclusions = {k: package_keepout.Drawing.model_validate(v) for k, v in register["package_keepouts"].items()}
    socket = exclusions["TF1"]
    required_regions = {"side_start", "side_middle", "long", "cross", "end"}
    if (socket.sha256 != specs["TF1"].sha256 or socket.regions.keys() != required_regions
            or socket.grid.keys() != specs["TF1"].pins.keys()):
        raise ValueError("Missing Hirose contacts or exclusions, or inconsistent drawing")
    path = project.with_suffix(".kicad_pcb")
    package_keepout.check(routing.load(path), pcb, kicad.load_board(path).footprints, exclusions, result)
    # The module has a project-local footprint. Preserve the earlier QFN comparison
    # and use the manufacturer's nominal outline, never an inference from its name.
    # Bound the CJ SOD-323 body at its maximum. Use the SOT spacing row as a
    # two-terminal leaded package proxy until supplier-specific DFM is available.
    sizes = {"D17": (1.8, 1.4), "U7": (1.6, 1.6), "UW1": (12, 12)}
    classes = {"D17": "SOT", "U7": "QFN", "UW1": "QFN"}
    # Nexperia PESD5V0R1BSF p7, maximum body, long axis as the footprint. TI DPY0002A p34, maximum body
    sizes.update(dict.fromkeys(USB_CLAMPS, (.325, .625)) | {"ED30": (1.1, .7)})
    classes.update(dict.fromkeys(USB_CLAMPS, "0201") | {"ED30": "0402"})
    # Nexperia SOD882. A custom name must never remove these devices from spacing checks.
    sizes.update(dict.fromkeys(SHUNTS, (1.0, .6)))
    classes.update(dict.fromkeys(SHUNTS, "0402"))
    # Cybermax C5122469 maximum body. Use the 1206 clearance row as a
    # conservative chip proxy. The case is 1008, absent from this table.
    sizes.update(dict.fromkeys(PMIC_INDUCTORS, (2.7, 2.2)))
    classes.update(dict.fromkeys(PMIC_INDUCTORS, "1206"))
    # TECH PUBLIC C907837. Maximum body dimensions from page 5.
    sizes.update(dict.fromkeys(CLAMPS, (2.60, 1.10)))
    classes.update(dict.fromkeys(CLAMPS, "QFN"))
    result.metrics["spacing_screen"] = smd_spacing.screen(
        project.with_suffix(".kicad_pcb"), sizes=sizes, classes=classes)
    for ref in classes:
        if ref in result.metrics["spacing_screen"]["unclassified"]:
            result.error("Missing part in assembly spacing screen", ref)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args()
    report = audit(args.root.resolve())
    print(json.dumps(asdict(report), indent=2))
    raise SystemExit(0 if report.status == "PASS" else 1)
