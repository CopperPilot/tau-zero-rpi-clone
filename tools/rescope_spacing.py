"""Run the six-layer spacing screen without carrying over obsolete HDI bodies."""
import json
from pathlib import Path

from rea_hardware import kicad, smd_spacing

ROOT = Path(__file__).resolve().parents[1]


def screen():
    pcb = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
    bodies = json.loads((ROOT / "rea/critical.json").read_text())["bodies"]
    # Reuse only known 0201 packages, including when designators changed.
    # Do not load old RAM, radio, or other HDI dimensions by reference.
    known = {}
    for body in bodies.values():
        if body.get("spacing_class") != "0201":
            continue
        if body["size_mm"] != [0.6, 0.3]:
            raise ValueError(body["lcsc"])
        if body["source"].startswith("Yageo RC0201"):
            known[body["lcsc"]] = "lcsc:R_Yageo_RC0201"
        elif body["source"].startswith("Murata GRM033"):
            known[body["lcsc"]] = "lcsc:C_Murata_GRM033_KE14"
    matches = {}
    for fp in kicad.load_board(pcb).footprints:
        codes = {fp.fields.get(k, "").strip().upper() for k in ("LCSC", "LCSC Part", "LCSC Part #")} - {""}
        if not fp.dnp and len(codes) == 1 and known.get(next(iter(codes))) == fp.lib_id:
            matches[fp.ref] = next(iter(codes))
    report = smd_spacing.screen(pcb, sizes={ref: (.6, .3) for ref in matches},
                                classes={ref: "0201" for ref in matches})
    return dict(verified_code_and_pattern=matches, checked=report["checked"],
                unclassified=report["unclassified"], pairs=report["pairs"])


if __name__ == "__main__":
    print(json.dumps(screen(), indent=2, sort_keys=True))
