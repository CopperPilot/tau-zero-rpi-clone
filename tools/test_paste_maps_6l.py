"""U2 and U61 have paste windows, so their supplier pad maps are judged by rescope/paste_maps.py and not by the pipeline."""
import json
from pathlib import Path

import pytest

from rescope import parts, paste_maps

PCB = parts.ROOT / "hardware" / (parts.STEM + ".kicad_pcb")
ITEMS = json.loads((parts.ROOT / "rea" / paste_maps.RECORD).read_text())


def angles(tmp_path, items, pcb=PCB):
    (tmp_path / "rea").mkdir(exist_ok=True)
    (tmp_path / "rea" / paste_maps.RECORD).write_text(json.dumps(items))
    return paste_maps.angles(tmp_path, pcb)


def test_both_parts_lie_as_the_supplier_draws_them():
    assert paste_maps.angles(parts.ROOT, PCB).keys() == {"U2", "U61"}
    main = json.loads((parts.ROOT / "rea" / f"{parts.STEM}.jlc-pads.json").read_text())
    assert not main.keys() & ITEMS.keys()


@pytest.mark.parametrize("code", ITEMS)
def test_a_wrong_record_is_refused(tmp_path, code):
    pads = ITEMS[code]["pads"]
    turned = {k: [-y, x] for k, (x, y) in pads.items()}
    swapped = {**pads, "1": pads["2"], "2": pads["1"]}
    for change in ({"pads": turned}, {"pads": swapped}, {"pads": {k: v for k, v in pads.items() if k != "1"}}, {"pads": {**pads, "99": [9., 9.]}},
                   {"lcsc": "C1"}, {"refs": [*ITEMS[code]["refs"], "U99"]}, {"footprint": "lcsc:other"}):
        with pytest.raises(ValueError):
            angles(tmp_path, {code: {**ITEMS[code], **change}})


def test_only_paste_windows_are_left_out(tmp_path):
    """An unnumbered pad with copper is a land that the supplier's footprint does not have."""
    text = PCB.read_text()
    start = text.index('(footprint "lcsc:WSON-8_L6.0-W5.0-P1.27-BL-EP"')
    at = next(text.index(f'(layers "{s}.Paste")', start) for s in "FB" if f'(layers "{s}.Paste")' in text[start:start + 40000])
    board = tmp_path / "b.kicad_pcb"
    board.write_text(text[:at] + '(layers "B.Cu")' + text[at + len('(layers "F.Paste")'):])
    with pytest.raises(ValueError, match="U61"):
        angles(tmp_path, ITEMS, board)
