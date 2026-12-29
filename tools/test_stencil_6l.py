"""Local dimensional regression only. No supplier stencil approval implied."""
import hashlib
from pathlib import Path

from rea_hardware import sexpr
from rea_hardware.gates import GateResult, lands

ROOT = Path(__file__).resolve().parents[1]


def audit():
    source = ROOT / "docs/rescope/lands-v295/c170153.json"
    codes = dict.fromkeys("CD2 CD3 CD4 CD5 CP12 CP15 CS7 CS11 CS12 CS14 CW27".split(), "C170153")
    # The analogue decouplers moved from the Murata land to this library land with their new values.
    codes |= {"CS8": "C76932", "CS9": "C326573", "CS10": "C326573"}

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
    board = sexpr.load(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    result = GateResult("lands", "electrical", "C170153 stencil regression")
    lands.check(board, {"C170153": spec}, result)
    return result


def test_6l_c170153_offset_paste():
    result = audit()
    assert result.status == "PASS", result.findings
    rows = result.metrics["land_patterns"]["C170153"]["parts"]
    assert len(rows) == 14  # 13 and CS7, 1 uF since 29 Dec
    for row in rows.values():
        margins = row["offset_paste_inset_mm"]
        assert set(margins) == {"1", "2"}
        assert min(margins.values()) >= .020 - 1e-9
