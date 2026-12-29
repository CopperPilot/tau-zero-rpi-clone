"""sync_board.py leaves no difference between schematic and board, in fields and models too."""
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SLUG = "tau-zero-rpi-clone"
SPOIL = """import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
u, l = b.FindFootprintByReference("U9"), b.FindFootprintByReference("LP1")
u.SetField("Description", "an old text")
u.SetField("LCSC", "C1")
l.Models().clear()
pcbnew.SaveBoard(sys.argv[1], b)
"""
MODELS = """import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
print(len(b.FindFootprintByReference("LP1").Models()))
"""
MARKS = """import sys, pcbnew
f = pcbnew.LoadBoard(sys.argv[1]).FindFootprintByReference("TF1")
pad = f.FindPadByNumber("1").GetPosition()
dots = [g.GetPosition() for g in f.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS and g.GetShapeStr() == "Circle"]
arrows = sum(g.GetLayer() == pcbnew.F_SilkS and g.GetShapeStr() == "Polygon" for g in f.GraphicalItems())
print(len(dots), arrows, *(round(pcbnew.ToMM((d - pad).EuclideanNorm()), 3) for d in dots))
"""


def test_every_field_that_parity_compares_is_synced(tmp_path):
    hw = tmp_path / "hardware"
    shutil.copytree(ROOT / "hardware", hw)
    board = hw / f"{SLUG}.kicad_pcb"

    def python(*args):
        return subprocess.run(["/usr/bin/python3", *map(str, args)], cwd=ROOT, check=True, capture_output=True, text=True).stdout

    def parity():
        out = tmp_path / "drc.json"
        subprocess.run(["kicad-cli", "pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json", "-o", out, board], check=True, capture_output=True)
        return [i["description"] for v in json.loads(out.read_text())["schematic_parity"] for i in v["items"]]

    python("-c", SPOIL, board)
    assert parity()  # the check does see the old texts
    net = tmp_path / "net.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", net, hw / f"{SLUG}.kicad_sch"], check=True, capture_output=True)
    assert "'LP1'" in python("tools/rescope/sync_board.py", net, board)
    assert not parity()
    assert python("-c", MODELS, board).split()[-1] == "1"
    assert python("-c", MARKS, board).splitlines()[-1] == "1 1 0.95"  # the dot stands beside pin 1 of the card socket, once
    python("tools/rescope/sync_board.py", net, board)
    assert python("-c", MARKS, board).splitlines()[-1] == "1 1 0.95"
