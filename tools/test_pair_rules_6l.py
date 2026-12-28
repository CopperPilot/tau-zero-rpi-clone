"""The custom rule for the gap of inner 100 ohm pairs, run by KiCad on small planted boards."""
from collections import Counter
import json
import subprocess

import pytest

from rea_hardware import sexpr as sx
from rescope import set_rules
from test_supply_crossing_6l import text
from turned_board import write
from rescope.supply_crossing import BOARD

NETS = ["DDR_CK", "DDR_DQS0", "DDR_DQS1", "HTX0", "HTX1", "HTX2", "HTXC"]
INNER = [f"In{n}.Cu" for n in range(1, 5)]


@pytest.fixture(scope="module")
def head():
    return " ".join(text(n) for n in sx.load(BOARD)[1:] if sx.head(n) in ("version", "generator", "general", "layers", "setup"))


def gaps(head, tmp_path, net, rows, turned=False):
    """{layer: findings} of the gap check. rows: (layer, gap), each a pair of its own, in the order of the file."""
    copper = "".join(f'(segment (start 100 {100 + 5 * i + k * (gap + .1):.4f}) (end 120 {100 + 5 * i + k * (gap + .1):.4f}) (width 0.1) (layer "{layer}") (net "{net}_{pole}") (uuid "00000000-0000-0000-0000-0000000000{i}{k}"))'
                     for i, (layer, gap) in enumerate(rows) for k, pole in enumerate("PN"))
    edge = '(gr_rect (start 90 90) (end 140 140) (stroke (width 0.1) (type solid)) (fill no) (layer "Edge.Cuts") (uuid "00000000-0000-0000-0000-0000000000ff"))'
    pcb, out = tmp_path / "x.kicad_pcb", tmp_path / "drc.json"
    pcb.write_text(f"(kicad_pcb {head} {edge} {copper})")
    for ext in (".kicad_pro", ".kicad_dru"):
        pcb.with_suffix(ext).write_text(BOARD.with_suffix(ext).read_text())
    if turned:
        pcb = write(pcb, tmp_path / "turned.kicad_pcb")
    subprocess.run(["kicad-cli", "pcb", "drc", "--severity-all", "--format", "json", "-o", out, pcb], check=True, capture_output=True)
    found = [v for v in json.loads(out.read_text())["violations"] if v["type"] == "diff_pair_gap_out_of_range"]
    assert all(v["severity"] == "error" for v in found)
    return Counter(layer for v in found for layer in ["F.Cu", *INNER, "B.Cu"] if f"on {layer}" in v["items"][0]["description"])


@pytest.mark.parametrize("net", NETS)
def test_a_narrow_inner_gap_is_found_although_the_pair_starts_outside(head, tmp_path, net):
    """KiCad 10 judged every place of a pair with the rule of its first track. The rule for In2 was then never used."""
    found = gaps(head, tmp_path, net, [("F.Cu", .11), *((layer, .149) for layer in INNER), ("B.Cu", .11)])
    assert found.keys() == set(INNER)


def test_the_limit_itself_passes(head, tmp_path):
    assert not gaps(head, tmp_path, "DDR_CK", [("F.Cu", .09), *((layer, .15) for layer in INNER), ("B.Cu", .09)])


def test_the_outer_layers_keep_their_own_limit(head, tmp_path):
    assert gaps(head, tmp_path, "DDR_CK", [("In2.Cu", .2), ("F.Cu", .085), ("B.Cu", .085)]).keys() == {"F.Cu", "B.Cu"}


def test_the_rule_holds_on_the_turned_board(head, tmp_path):
    assert gaps(head, tmp_path, "DDR_CK", [("F.Cu", .11), ("In2.Cu", .14)], turned=True).keys() == {"In3.Cu"}


def test_set_rules_writes_the_same_pair_rules():
    def pairs(rules):
        return [text(n) for n in sx.parse(f"(x {rules})")[1:] if sx.head(n) == "rule" and "100R" in n[1]]
    assert len(pairs(set_rules.DRU_TEXT)) == 2 and pairs(set_rules.DRU_TEXT) == pairs(BOARD.with_suffix(".kicad_dru").read_text())
