"""tools/rescope/board_lands.py: a land, mask or paste opening that is not the recorded one is red, for a part with a drawing and for one without."""
import copy
import json

import pytest
from rea_hardware import sexpr as sx

import release
from rescope import board_lands as bl

ROOT = release.ROOT
DRAWINGS = json.loads((ROOT / "rea/critical.json").read_text())["land_patterns"]
NEXPERIA = "Nexperia PESD5V0R1BSF on the DFN0603-2 land"
NAMES = {"R1": "lcsc:QFN-20_L3.0-W3.0-P0.40-BL-EP1.7", "R2": "lcsc:DFN-2L_L1.0-W0.6-P0.65-BI", "ED11": "tau_zero:D_DFN0603-2_C461221"}


def place(name, ref, side, angle):
    """The library footprint as KiCad saves it on the board: turned, and with its local Y turned over on the bottom."""
    part = copy.deepcopy(bl.library_of(name))
    part[1] = name
    bottom = side == "B"
    swap = lambda n: {"F.": "B.", "B.": "F."}.get(n[:2], n[:2]) + n[2:] if bottom else n
    next(c for c in sx.children(part, "layer"))[1] = f"{side}.Cu"
    for p in sx.children(part, "property"):
        if p[1] == "Reference":
            p[2] = ref
    if ref == "ED11":
        part.append(["property", "LCSC", "C461221"])
    for pad in sx.children(part, "pad"):
        at = sx.child(pad, "at")
        turn = float(at[3]) if len(at) > 3 else 0.
        at[1:] = [at[1], str(-float(at[2])) if bottom else at[2], str((-turn if bottom else turn) + angle)]
        sx.child(pad, "layers")[1:] = [swap(n) for n in sx.child(pad, "layers")[1:]]
        if sx.child(pad, "primitives"):
            for poly in sx.child(pad, "primitives")[1:]:
                for xy in sx.child(poly, "pts")[1:]:
                    xy[2] = str(-float(xy[2])) if bottom else xy[2]
    part.append(["at", "50", "50", str(angle)])
    return part


def judge(change=None, side="F", angle=0, ref=None, setup="0", names=NAMES):
    root = ["kicad_pcb", ["setup", ["pad_to_mask_clearance", setup]], *(place(n, r, side, angle) for r, n in names.items())]
    if change:
        part = next(f for f in sx.children(root, "footprint") if sx.prop(f, "Reference") == ref)
        change(part)
    one = DRAWINGS[NEXPERIA] | dict(parts={"ED11": "C461221"})
    return bl.findings(root, {NEXPERIA: one} if "ED11" in names else {})


def pad(part, number="1"):
    return next(p for p in sx.children(part, "pad") if p[1] == number)


@pytest.mark.parametrize("side", "FB")
@pytest.mark.parametrize("angle", [0, 90, 180, -90])
def test_the_library_part_itself_passes_on_both_faces_and_in_every_turn(side, angle):
    bad, drawn, plain = judge(side=side, angle=angle)
    assert bad == [] and drawn == {"ED11"} and plain == {"R1", "R2"}


CHANGES = {"wider land": lambda p: sx.child(pad(p), "size").__setitem__(1, "0.31"), "moved land": lambda p: sx.child(pad(p), "at").__setitem__(1, "9"),
           "mask of one land": lambda p: pad(p).append(["solder_mask_margin", "0.02"]), "mask of the part": lambda p: p.append(["solder_mask_margin", "0.02"]),
           "paste of one land": lambda p: pad(p).append(["solder_paste_margin", "-0.02"]), "land without mask": lambda p: sx.child(pad(p), "layers").remove("F.Mask"),
           "land gone": lambda p: p.remove(pad(p)), "one land more": lambda p: p.append(copy.deepcopy(pad(p))), "round": lambda p: pad(p).__setitem__(3, "oval")}


@pytest.mark.parametrize("ref", NAMES)
@pytest.mark.parametrize("what", CHANGES)
def test_each_change_on_the_board_alone_is_red(ref, what):
    bad, *_ = judge(CHANGES[what], ref=ref)
    assert bad and all(ref in b for b in bad), what


def test_a_custom_land_is_compared_by_its_copper():
    def grow(part):
        sx.child(sx.child(sx.child(pad(part), "primitives"), "gr_poly"), "pts")[1][1] = "-0.35"
    bad, *_ = judge(grow, ref="R2")
    assert len(bad) == 1 and "copper of" in bad[0]


def test_the_common_mask_setting_and_an_unknown_part_are_red():
    assert "board setup" in judge(setup="0.02")[0][0]
    bad, *_ = judge(lambda p: p.__setitem__(1, "lcsc:no_such_part"), ref="R1")
    assert bad == ["R1, lcsc:no_such_part: no drawing and no library footprint"]


def test_a_part_of_a_drawing_that_is_not_on_the_board_is_red():
    bad, *_ = bl.findings(["kicad_pcb", ["setup"]], {NEXPERIA: DRAWINGS[NEXPERIA]})
    assert bad and "not on the board: ED11, ED12, ED28, ED29" in bad[0]


def test_the_run_and_the_layout_report_have_it():
    import layout_report
    assert "rescope/board_lands.py" in release.AUDITS and "rescope/board_lands.py" in layout_report.TOOLS
