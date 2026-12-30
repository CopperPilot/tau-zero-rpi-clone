"""Local dimensional regression only. No supplier stencil approval implied."""
import hashlib
from pathlib import Path
import re

from rea_hardware import sexpr
from rea_hardware.gates import GateResult, lands

ROOT = Path(__file__).resolve().parents[1]


def audit():
    source = ROOT / "docs/rescope/lands-v295/c170153.json"
    codes = dict.fromkeys("CD2 CD3 CD4 CD5 CP15 CW27".split(), "C170153")      # CP15: 1 uF beside the SoC, B.Cu, land and paste of CD2
    # CP12, CS9, CS10, CS11 and CS14 left it on 30 Dec for Murata's land, C_0201_0603Metric_C335103.
    codes |= {"CS8": "C161457"}

    def pair(x, w, h):
        return {pin: dict(at=(sign * x, 0), size=(w, h), shape="roundrect", corner_ratio=.25)
                for pin, sign in (("1", -1), ("2", 1))}

    spec = lands.Drawing(
        source=str(source.relative_to(ROOT)),
        sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        basis="engineering choice",
        parts=codes,
        bottom_refs="any",
        lands=pair(.320, .460, .400),
        separate_paste=pair(.345, .318, .360),
        offset_paste_pins={"1", "2"},
    )
    # CS19 is the same part on the land of the 100 nF beside it, with its paste on the whole land: test_the_land_under_cs19_fits_the_1_uf_part
    land = ROOT / "hardware/lcsc.pretty/C_Murata_GRM033_KE14.kicad_mod"
    narrow = lands.Drawing(
        source=str(land.relative_to(ROOT)),
        sha256=hashlib.sha256(land.read_bytes()).hexdigest(),
        basis="engineering choice",
        parts={"CS19": "C170153"},
        bottom_refs="any",
        lands={pin: dict(at=(x, 0), size=(.300, .350), shape="rect") for pin, x in (("1", -.27), ("2", .27))},
    )
    board = sexpr.load(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    result = GateResult("lands", "electrical", "C170153 stencil regression")
    lands.check(board, {"C170153": spec, "CS19": narrow}, result)
    return result


def test_6l_c170153_offset_paste():
    result = audit()
    assert result.status == "PASS", result.findings
    rows = result.metrics["land_patterns"]["C170153"]["parts"]
    assert len(rows) == 7
    for row in rows.values():
        margins = row["offset_paste_inset_mm"]
        assert set(margins) == {"1", "2"}
        assert min(margins.values()) >= .020 - 1e-9


def test_the_land_under_cs19_fits_the_1_uf_part():
    """C170153, 0.6 x 0.3 +/-0.05 mm, on the land of C85923. Samsung's sheet recommends a land width b of 2/3 W < b < W, 0.2 to 0.3 mm for this body.
    Ours is Murata's row for that body, 0.35 mm wide (GRM035R60J475ME15-01A p26, table 2): wider than Samsung recommends, as is our other land of C170153 with 0.40 mm."""
    text = (ROOT / "hardware/lcsc.pretty/C_Murata_GRM033_KE14.kicad_mod").read_text()
    (x0, w, h), (x1, *same) = sorted(tuple(map(float, m)) for m in re.findall(r'\(pad "[12]" smd rect \(at (\S+) 0\) \(size (\S+) (\S+)\)', text))
    assert same == [w, h] and .20 <= x1 - x0 - w <= .25 and .25 <= w <= .35 and .30 <= h <= .40
    sch = (ROOT / "hardware/soc_core_clock_flash.kicad_sch").read_text()
    # The H616 guide p9 and p18 asks for 100 nF at VCC-IO, VCC-PC, VCC-PLL and VCC-USB: only CS19, at VCC_EPHY, may be larger
    for ref, part in {"CS13": ("100nF", "C85923"), "CS16": ("100nF", "C85923"), "CS17": ("100nF", "C85923"), "CS18": ("100nF", "C85923"), "CS19": ("1uF", "C170153")}.items():
        fields = dict(re.findall(r'\(property "(\w+)" "([^"]*)"', next(line for line in sch.split("(symbol (lib_id") if f'"Reference" "{ref}"' in line)))
        assert (fields["Value"], fields["LCSC"], fields["Footprint"]) == (*part, "lcsc:C_Murata_GRM033_KE14"), ref
