"""tools/rescope/relink_board.py changes the schematic links of a board and no other byte."""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/rescope"))
import relink_board as rb  # noqa: E402

NET = """<export><components>
<comp ref="TF1"><property name="Sheetfile" value="new.kicad_sch"/><sheetpath names="/New/" tstamps="/bbbb/"/><tstamps>1111</tstamps></comp>
<comp ref="U1"><property name="Sheetfile" value="soc.kicad_sch"/><sheetpath names="/SoC/" tstamps="/aaaa/"/><tstamps>2222 3333</tstamps></comp>
</components></export>"""


def footprint(ref, *link):
    return "\n".join(['\t(footprint "x:y"', "\t\t(at 1 2)", f'\t\t(property "Reference" "{ref}"', "\t\t\t(at 0 0)", "\t\t)", *link,
                      "\t\t(attr smd)", "\t\t(zone", '\t\t\t(placement', '\t\t\t\t(sheetname "")', "\t\t\t)", "\t\t)",
                      '\t\t(pad "1" smd rect (net "/Old/X"))', "\t)"]) + "\n"


def board(tf1, u1=('\t\t(path "/aaaa/3333")', '\t\t(sheetname "/SoC/")', '\t\t(sheetfile "soc.kicad_sch")')):
    return "(kicad_pcb\n" + footprint("TF1", *tf1) + footprint("U1", *u1) + footprint("H1") + '\t(segment (net "/Old/X"))\n)\n'


@pytest.mark.parametrize("old", [(), ('\t\t(path "/root/aaaa/1111")',), ('\t\t(sheetname "/Old/")', '\t\t(sheetfile "old.kicad_sch")')])
def test_moved_part_gets_its_new_link_and_nothing_else_changes(old):
    new, changed = rb.relink(board(old), rb.links(NET))
    assert changed == ["TF1"]
    assert new == board(('\t\t(path "/bbbb/1111")', '\t\t(sheetname "/New/")', '\t\t(sheetfile "new.kicad_sch")'))
    assert rb.relink(new, rb.links(NET)) == (new, [])


def test_missing_and_double_parts_are_refused():
    text = board(())
    for bad in (text.replace('"Reference" "TF1"', '"Reference" "TF2"'), text.replace('"Reference" "H1"', '"Reference" "U1"')):
        with pytest.raises(ValueError):
            rb.relink(bad, rb.links(NET))


def test_real_board_keeps_every_other_line():
    text = (ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb").read_text()
    refs = [r for r in re.findall(r'^\t\t\(property "Reference" "([^"]*)"', text, re.M) if not re.match(r"H\d|FID", r)]
    new, changed = rb.relink(text, {r: ([f"/s/{r}"], "/S/", "s.kicad_sch") for r in refs})
    strip = lambda t: re.sub(r"^\t\t\((?:path|sheetname|sheetfile) .*\n", "", t, flags=re.M)  # noqa: E731
    assert len(changed) == len(refs) > 200 and strip(new) == strip(text)
