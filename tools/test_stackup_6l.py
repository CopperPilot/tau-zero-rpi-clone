"""The 1.0 mm stackup: one build in the spec, in the board file and in every check that needs the thickness."""
import re

import pytest
import yaml

import mechanical_check
from rea_hardware import sexpr as sx
from rescope import set_stackup

ROOT = mechanical_check.ROOT
STACK = ('(kicad_pcb (general\n (thickness 1.6)\n) (setup (stackup (layer "dielectric 1" (type "prepreg") (thickness 0.0764) (material "1080") (epsilon_r 3.91)) '
         '(layer "dielectric 2" (type "core") (thickness 0.6) (material "FR4") (epsilon_r 4.6)) '
         '(layer "dielectric 3" (type "prepreg") (thickness 0.0918) (material "3313") (epsilon_r 4.1)) '
         '(layer "dielectric 4" (type "core") (thickness 0.6) (material "FR4") (epsilon_r 4.6)) '
         '(layer "dielectric 5" (type "prepreg") (thickness 0.0764) (material "1080") (epsilon_r 3.91)))) (segment (width 0.6)))')


def test_spec_names_one_build_with_its_thickness():
    fab = yaml.safe_load((ROOT / "rea/spec.yaml").read_text())["fab"]
    assert fab["stackup"].startswith("JLC06101H-1080B, 1.0 mm:") and fab["thickness_mm"] == 1.0
    assert re.findall(r"(?:1080|3313|core) ([\d.]+)", fab["stackup"]) == ["0.0764", "0.3", "0.0918", "0.3", "0.0764"]


def test_only_the_cores_and_the_thickness_change():
    text = set_stackup.thin(STACK)
    assert text == STACK.replace("(thickness 1.6)", "(thickness 1.0)").replace("(thickness 0.6)", "(thickness 0.3)")
    assert set_stackup.thin(text) == text
    with pytest.raises(SystemExit):
        set_stackup.thin(STACK.replace("0.0918", "0.1088").replace("3313", "2116"))


def test_the_3d_check_reads_the_thickness_of_the_board():
    """It had 1.6 mm typed in: legs through a 1.0 mm board would have been 0.6 mm too short in the report."""
    assert mechanical_check.board_mm(sx.parse(set_stackup.thin(STACK))) == 1.0
