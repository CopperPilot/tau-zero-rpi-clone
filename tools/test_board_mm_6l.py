"""Every file says 1.0 mm (owner decision 3 of 30 Dec). Planted files, so a wrong one is known to be found."""
import json
import zipfile

import pytest

from rescope import board_mm, set_stackup
from test_stackup_6l import STACK

COPPER = "".join(f'(layer "{n}" (type "copper") (thickness {t})) ' for n, t in (("F.Cu", .035), *((f"In{i}.Cu", .0152) for i in range(1, 5)), ("B.Cu", .035)))
OLD = STACK.replace("(stackup ", '(stackup (layer "F.Mask" (type "Top Solder Mask") (thickness 0.01)) ' + COPPER)
TABLE = """IMPEDANCE CONTROL TABLE
Stackup: JLC06101H-1080B, 6 layers. Tolerance +/-10 % (+/-5 ohm up to 50 ohm). All sizes in mm.

Stack in the board file, top to bottom (copper / dielectric thickness, Dk):
  L1 (F.Cu) 0.035 / 0.0764, 3.91
  L2 (In1.Cu) 0.0152 / 0.3, 4.6
  L3 (In2.Cu) 0.0152 / 0.0918, 4.1
  L4 (In3.Cu) 0.0152 / 0.3, 4.6
  L5 (In4.Cu) 0.0152 / 0.0764, 3.91
  L6 (B.Cu) 0.035
"""


def failed(tmp_path, board=None, job=1.0, table=TABLE, quote=("1.0mm", "JLC06101H-1080B")):
    pcb, archive, page = tmp_path / "b.kicad_pcb", tmp_path / "g.zip", tmp_path / "quote.json"
    pcb.write_text(board or set_stackup.thin(OLD))
    with zipfile.ZipFile(archive, "w") as z:
        if job is not None:
            z.writestr("b-job.gbrjob", json.dumps({"GeneralSpecs": {"BoardThickness": job}}))
        if table is not None:
            z.writestr("impedance-table.txt", table)
    page.write_text(json.dumps({"options": dict(zip(("PCB Thickness", "Layer Stackup"), quote))}))
    return [name for name, ok, _ in board_mm.rows(pcb, archive, [page]) if not ok]


def test_a_1_mm_board_passes_everywhere(tmp_path):
    assert failed(tmp_path) == []


@pytest.mark.parametrize("change,names", [
    (dict(board=OLD), ["Board file, thickness", "Board file, sum of the stack without mask"]),
    (dict(board=set_stackup.thin(OLD).replace("(thickness 0.3)", "(thickness 0.6)")), ["Board file, sum of the stack without mask"]),
    (dict(board="(kicad_pcb)"), ["Board file, thickness", "Board file, sum of the stack without mask"]),
    (dict(job=1.6), ["Fab files, Gerber job"]), (dict(job=None), ["Fab files, Gerber job"]),
    (dict(table=TABLE.replace("06101H-1080B", "06161H-1080A")), ["Impedance table, build"]),
    (dict(table=TABLE.replace("/ 0.3,", "/ 0.6,")), ["Impedance table, sum of the stack"]),
    (dict(table=None), ["Impedance table, build", "Impedance table, sum of the stack"]),
    (dict(quote=("1.6mm", "JLC06161H-1080A")), ["JLCPCB, quote.json, thickness", "JLCPCB, quote.json, build"]),
    (dict(quote=()), ["JLCPCB, quote.json, thickness", "JLCPCB, quote.json, build"])])
def test_each_file_that_says_something_else_is_named(tmp_path, change, names):
    assert failed(tmp_path, **change) == names


def test_a_missing_file_fails(tmp_path):
    bad = {name for name, ok, _ in board_mm.rows(tmp_path / "no.kicad_pcb", tmp_path / "no.zip", [tmp_path / "no.json"]) if not ok}
    assert bad == {"Board file", "Fab files", f"JLCPCB, {tmp_path / 'no.json'}"}


def test_without_both_records_of_jlcpcb_it_passes_only_as_a_check_of_our_own_files(monkeypatch, capsys):
    monkeypatch.setattr(board_mm, "rows", lambda *a: [("x", True, "")])
    for args, code in ((["--files"], 0), ([], 1), (["--quote", "a"], 1), (["--quote", "a", "--quote", "a"], 1), (["--quote", "a", "--quote", "b"], 0)):
        monkeypatch.setattr("sys.argv", ["board_mm.py", *args])
        assert board_mm.main() == code, args
        assert ("not checked here" in capsys.readouterr().out) == ("--files" in args)


def test_the_table_in_the_test_is_what_the_tool_writes():
    source = (board_mm.ROOT / "tools/rescope/impedance_table.py").read_text()
    assert '"Stackup: " + spec["fab"]["stackup"].split(",")[0] + f", {len(names)} layers.' in source and '"Stack in the board file, top to bottom' in source
