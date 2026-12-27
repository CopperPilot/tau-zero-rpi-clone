"""Frozen six-layer assignments. Keep reference geometry in the drawing register."""
import json
from pathlib import Path

import pytest
from rea_hardware import sexpr
from rea_hardware.gates import GateResult, lands

ROOT = Path(__file__).resolve().parents[1]


def audit():
    drawings = json.loads((ROOT / "rea/critical.json").read_text())["land_patterns"]
    placements = json.loads((ROOT / "rea/lands-6l.json").read_text())
    specs = {}
    for name, assignment in placements.items():
        drawing = drawings[name]
        if set(assignment) != {"parts", "bottom_refs"}:
            raise ValueError(f"Unexpected drawing override for {name}")
        if not set(assignment["parts"].values()) <= set(drawing["parts"].values()):
            raise ValueError(f"Unverified supplier code for {name}")
        specs[name] = lands.Drawing.model_validate(drawing | assignment)
    result = GateResult("lands", "electrical", "Six-layer land patterns")
    board = sexpr.load(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    lands.check(board, specs, result)
    return result, specs


def test_6l_registered_lands():
    result, specs = audit()
    assert result.status == "PASS", result.findings
    assert sum(len(s.parts) for s in specs.values()) >= 127
    assert all(s.bottom_refs == "any" for s in specs.values())  # judged on the face each part is fitted to
    assert specs["Epson TG-3541CE"].parts == {"Y3": "C1987384"}
    assert "R33" in specs["Yageo RC0201"].parts
    assert specs["Epson TG-3541CE"].lands["1"].at == (-1.55, 1.0)


# Pad centres of the EasyEDA package OSC-SMD_10P-L3.2-W2.5-BL-1 (C1987384), sha256 41615207604d49f9725dd9ab947955bced62b41f
# 079224ca90325ffd33227375, mm, Y down. JLC turns the part relative to these.
EASYEDA_Y3 = {str(n): (x, y) for y, row in ((1.13, (1, 2, 3, 4, 5)), (-1.13, (10, 9, 8, 7, 6)))
              for n, x in zip(row, (-1.4, -.7, 0, .7, 1.4), strict=True)}


def quarter_turns(centres, drawing):
    """Turns of the supplier package that put every pad centre inside the land with the same number."""
    def inside(p, land):
        return all(abs(d) < s / 2 for d, s in zip((p.real - land.at[0], p.imag - land.at[1]), land.size, strict=True))
    return [90 * k for k in range(4)
            if all(inside(complex(*xy) * (-1j) ** k, drawing.lands[n]) for n, xy in centres.items())]


def check_library(name, drawing, tmp_path, footprint=None):
    """The library footprint alone on an empty board against the maker's drawing."""
    ref, code = next(iter(drawing.parts.items()))
    text = (ROOT / f"hardware/lcsc.pretty/{footprint or name}.kicad_mod").read_text()
    assert text.count('"REF**"') == 1
    board = tmp_path / "one.kicad_pcb"
    board.write_text('(kicad_pcb (version 20260206) (generator "test") ' + text.replace(
        '"REF**"', f'"{ref}"').replace("(attr smd)", f'(attr smd) (at 0 0) (property "LCSC" "{code}")') + ")")
    result = GateResult("lands", "electrical", name)
    lands.check(sexpr.load(board), {name: drawing}, result)
    return result


def test_lands_of_the_oscillator_and_the_input_limit_resistor(tmp_path):
    """Y3 and RE2 used the EasyEDA lands. No Y3 land can fit both EasyEDA (within 25 um) and Epson, so Epson's is used."""
    rows = json.loads((ROOT / "rea/critical.json").read_text())["land_patterns"]
    epson = lands.Drawing.model_validate(rows["Epson TG-3541CE"])
    yageo = lands.Drawing.model_validate(rows["Yageo RC0201"] | {"parts": {"RE2": rows["Yageo RC0201"]["parts"]["RE2"]}})
    assert (epson.basis, yageo.basis) == ("recommendation",) * 2
    for drawing, name, old in ((epson, "OSC_Epson_TG-3541CE", None), (yageo, "R_Yageo_RC0201", "R_0201_EasyEDA")):
        assert not check_library(name, drawing, tmp_path).findings
        assert old is None or check_library(name, drawing, tmp_path, old).findings
    supplier = json.loads((ROOT / "rea/tau-zero-rpi-clone.jlc-pads.json").read_text())
    assert not {"C1987384", "C851667"} & supplier.keys()
    # The placement angle needs no correction: the packages agree at zero degrees and at no other quarter turn.
    assert quarter_turns(EASYEDA_Y3, epson) == [0]
    turned = {str((int(n) + 4) % 10 + 1): xy for n, xy in EASYEDA_Y3.items()}
    assert quarter_turns(turned, epson) == [180]


@pytest.mark.parametrize("sheet,ref,footprint", [
    ("wifi_ap6212", "Y3", "lcsc:OSC_Epson_TG-3541CE"), ("usbc_leds_wifi", "RE2", "lcsc:R_Yageo_RC0201")])
def test_schematic_asks_for_the_maker_land(sheet, ref, footprint):
    root = sexpr.load(ROOT / f"hardware/{sheet}.kicad_sch")
    found = [{sexpr.value(p): sexpr.value(p, 2) for p in sexpr.children(s, "property")} for s in sexpr.children(root, "symbol")]
    assert [p["Footprint"] for p in found if p.get("Reference") == ref] == [footprint]
