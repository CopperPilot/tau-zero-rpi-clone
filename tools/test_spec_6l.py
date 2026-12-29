"""rea/spec.yaml must describe this board: its parts, its memory balls and where its connectors sit."""
import re

import pytest
import yaml
from rea_hardware import kicad, routing
from rea_hardware.spec import load_spec
from rescope import make_critical

ROOT = make_critical.ROOT
SPEC = yaml.safe_load((ROOT / "rea/spec.yaml").read_text())
# Centres and turns the enclosure and the ten-layer board used, mm from the top left corner of the outline, all on top.
# TYPEC1: 0.31 mm west of the Pi Zero place since 28 Dec, so that two plugs fit (12.50 mm between the ports, docs/STATE.md)
FIXED = {"TYPEC1": (11.09, 3.68, 180), "TYPEC2": (23.59, 3.68, 180), "HDMI1": (47.5, 4.1, 180), "TF1": (56.19, 16.15, 90),
         "DP40": (32.5, 26.49, 180), "J1": (2.96, 15.0, -90)}


@pytest.fixture(scope="module")
def fitted():
    return kicad.load_board(ROOT / f"hardware/{make_critical.STEM}.kicad_pcb")


def test_no_text_of_the_old_memory_and_radio():
    load_spec(ROOT)
    old = next(row for row in SPEC["decisions"] if row["question"].startswith("Memory, radio and process"))
    text = yaml.safe_dump({**SPEC, "decisions": [row for row in SPEC["decisions"] if row is not old]}, width=10**6)
    assert not re.search(r"LPDDR4|\b(U60|D16|Q1|Q3)\b|U\.FL|UFL|IPEX|AP6256|SY6280|1V1_VCC|VDD18|Micron|VFBGA|DQS[23]", text)


def bom_errors(rows, board):
    feet, out = board.by_ref(), []
    for row in rows:
        for ref in row["refs"]:
            f = feet.get(ref)
            if f is None or f.fields.get("LCSC") != row["lcsc"] or f.lib_id != row["footprint"]:
                out.append(ref)
    return out


def test_selected_hardware(fitted):
    """Codes and footprints of the main parts, and the process."""
    fab = SPEC["fab"]
    assert (fab["layers"], fab["process_variant"], fab["assembly_sides"]) == (6, "jlc-6l-std", ["top", "bottom"]) and "hdi" not in fab
    assert not bom_errors(SPEC["bom"], fitted)
    wrong = [dict(row, lcsc="C2838451") if row["refs"] == ["UD1"] else row for row in SPEC["bom"]]
    assert bom_errors(wrong, fitted) == ["UD1"]
    blocks = {ref for row in SPEC["electrical"]["blocks"] for ref in row["key_parts"]}
    assert {"UD1", "UW1", "U6"} <= blocks <= fitted.by_ref().keys()


def test_connections_of_the_spec():
    """The first four pairs were LPDDR4 balls: UD1.H2 is a supply ball on this memory."""
    nets = {f"{p.ref}.{p.num}": p.net for p in routing.load(ROOT / f"hardware/{make_critical.STEM}.kicad_pcb").pads}
    pairs = SPEC["electrical"]["nets_must_connect"]
    assert len(pairs) >= 14 and all(nets[a] and nets[a] == nets[b] for a, b in pairs)
    assert sum(b.startswith("UD1.") for _, b in pairs) == 4 and nets["U1.T21"] != nets["UD1.H2"]


def interface_errors(board):
    """The connectors a user plugs into: face, place and turn."""
    x0, y0 = board.outline_bbox[:2]
    feet = board.by_ref()
    return [ref for ref, (x, y, rot) in FIXED.items()
            if feet[ref].side != "top" or abs((feet[ref].rot - rot + 180) % 360 - 180) > .01
            or max(abs(feet[ref].x - x0 - x), abs(feet[ref].y - y0 - y)) > .001]


@pytest.mark.parametrize("ref", sorted(FIXED))
def test_interface_rotation(fitted, ref):
    row, = [row for row in SPEC["board"]["placement"] if row["ref"] == ref]
    x, y, rot = FIXED[ref]
    assert ((row["x_mm"] - x) ** 2 + (row["y_mm"] - y) ** 2) ** .5 <= row["tolerance_mm"] and (row["rot_deg"] - rot) % 360 == 0
    assert not interface_errors(fitted)
    f = fitted.by_ref()[ref]
    for change in (dict(rot=f.rot + 180), dict(x=f.x + .01), dict(layer="B.Cu")):
        before = {k: getattr(f, k) for k in change}
        vars(f).update(change)
        assert interface_errors(fitted) == [ref]
        vars(f).update(before)
