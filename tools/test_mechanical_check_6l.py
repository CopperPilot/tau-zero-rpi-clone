"""tools/mechanical_check.py on the fallback board, repaired where it fails today, with one planted fault each."""
import re
import subprocess
import sys

import pytest

pytest.importorskip("OCP")

import hard_constraints as hc
import mechanical_check as mc
from test_hard_constraints_6l import moved

HW = hc.ROOT / "hardware"


def block(text, ref):
    """(start, end) of a footprint in the text."""
    start = text.rindex("\n\t(footprint ", 0, text.index(f'(property "Reference" "{ref}"')) + 1
    return start, text.index("\n\t)\n", start) + 1


def changed(text, ref, change):
    a, b = block(text, ref)
    new = change(text[a:b])
    assert new != text[a:b]
    return text[:a] + new + text[b:]


def put(text, ref, x, y):
    """Move a footprint to x, y from the top left corner."""
    a, b = block(text, ref)
    at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)", text[a:b])
    return moved(text, ref, put.x0 + x - float(at[1]), put.y0 + y - float(at[2]))


@pytest.fixture(scope="module")
def good(tmp_path_factory):
    """The fallback board with its known failures put right: models from the library, ports apart, nothing under a screw."""
    text = subprocess.run(["git", "-C", str(hc.ROOT), "show", f"{hc.TAG}:{hc.PCB}"], capture_output=True, text=True, check=True).stdout
    pcb = tmp_path_factory.mktemp("m") / "tag.kicad_pcb"
    pcb.write_text(text)
    seen = hc.Seen(pcb)
    put.x0, put.y0 = seen.x0, seen.y0
    library = (HW / "libs/tau_zero.pretty/D_DFN0603-2_TPESD0P2RF.kicad_mod").read_text()
    model = "\t" + library[library.index("\t(model "):].rstrip().removesuffix(")").rstrip().replace("\n", "\n\t") + "\n"
    for n in range(20, 28):
        text = changed(text, f"ED{n}", lambda t: t + model)
    text = moved(text, "TYPEC1", -.31)
    for i, ref in enumerate(("R9", "Y3", "C4")):
        text = put(text, ref, 20 + 5 * i, 15)
    return text


@pytest.fixture
def rows(tmp_path):
    def run(text):
        pcb = tmp_path / "b.kicad_pcb"
        pcb.write_text(text)
        return {r.item: r for r in mc.check(pcb)[0]}
    return run


@pytest.fixture
def failed(rows):
    return lambda text: [r.item for r in rows(text).values() if r.ok is False]


def test_the_repaired_board_passes_and_today_s_fails(good, rows):
    seen = rows(good)
    assert [r.item for r in seen.values() if r.ok is False] == []
    assert seen["TYPEC1 to TYPEC2: two plugs side by side"].have.startswith("12.50 mm")
    assert seen["TYPEC1 to TYPEC2: distance USB recommends"].ok is None and "not met" in seen["TYPEC1 to TYPEC2: distance USB recommends"].have
    assert "**Collides**" in seen["Case: HDMI opening"].have and seen["Case: HDMI opening"].ok is None


def test_the_edge_of_the_sockets(good, rows, failed):
    """USB: land 0.31, slot 0.51 mm from the edge, measured in KiCad on layout h10 too. HDMI: 0.38 mm."""
    seen = rows(good)
    for ref, land, slot in (("TYPEC1", .31, .51), ("TYPEC2", .31, .51), ("HDMI1", .38, .63)):
        assert seen[f"{ref}: shell legs on the board"].have.startswith("4 of 4, narrowest ring 0.2")
        assert seen[f"{ref}: shell lands to the board edge"].have == f"{land:.2f} mm. Too near for a V-cut, 0.4 mm"
        row = seen[f"{ref}: shell slots to the board edge"]
        assert row.have == f"{slot:.2f} mm" and row.ok is None
    assert seen["TYPEC1: overmould of a seated plug to the board edge"].have == "1.81 mm, 1.61 at the deepest socket"
    assert failed(moved(good, "TYPEC2", 0, -.10)) == []
    assert failed(moved(good, "TYPEC2", 0, -.12)) == ["TYPEC2: shell lands to the board edge", "Copper to the USB and HDMI edge"]
    assert failed(moved(good, "TYPEC2", 0, -.4)) == ["TYPEC2: shell legs on the board", "TYPEC2: shell lands to the board edge", "Copper to the USB and HDMI edge"]


def test_a_lost_or_open_leg_fails(good, failed):
    first = r'\(pad "2" thru_hole'
    assert failed(changed(good, "TYPEC2", lambda t: re.sub(first, '(pad "2" smd', t))) == ["TYPEC2: shell legs on the board"]
    wide = lambda t: re.sub(r'(\(pad "2" thru_hole.*?\(drill oval) 0\.65', r"\1 1.2", t, count=1, flags=re.S)
    assert "TYPEC2: shell legs on the board" in failed(changed(good, "TYPEC2", wide))


def test_a_deep_socket_lets_the_overmould_touch(good, failed):
    assert failed(moved(good, "TYPEC2", 0, 1.7)) == ["TYPEC2: mouth beyond the board edge", "TYPEC2: overmould of a seated plug to the board edge"]


def test_copper_at_each_of_the_four_edges(good, rows, failed):
    names = {f"Copper to the {n} edge": n for n in ("USB and HDMI", "J1", "TF1", "header")}
    seen = rows(good)
    assert all(seen[n].ok and "Too near for a V-cut" in seen[n].have for n in names)
    for (x, y), name in {(30, .2): "USB and HDMI", (.2, 15): "J1", (64.8, 8): "TF1", (30, 29.8): "header"}.items():
        x, y = put.x0 + x, put.y0 + y
        track = f'\t(segment (start {x} {y}) (end {x} {y + .01}) (width 0.1) (layer "In2.Cu") (net "PLANTED"))\n)\n'
        assert failed(good.rstrip()[:-1] + track) == [f"Copper to the {name} edge"]


def test_the_order_remark_stands_in_the_readme():
    assert mc.ORDER_REMARK in (hc.ROOT / "README.md").read_text() and len(mc.ORDER_REMARK) <= 200


def test_the_ports_of_today_are_too_close(good, failed):
    assert failed(moved(good, "TYPEC1", .31)) == ["TYPEC1 to TYPEC2: two plugs side by side"]


def test_boxes_lie_over_the_lands_on_both_faces(good, tmp_path):
    """The placement of the models, checked with the lands, which the other code places."""
    pcb = tmp_path / "b.kicad_pcb"
    pcb.write_text(good)
    seen = hc.Seen(pcb)
    parts, lost = mc.parts_of(seen, HW)
    assert not lost and {p.top for p in parts} == {True, False}
    for part in parts:
        x0, y0, x1, y1 = part.box
        for p in seen.board.pads:
            if p.ref == part.ref:
                assert x0 - .35 <= p.x - seen.x0 <= x1 + .35 and y0 - .35 <= p.y - seen.y0 <= y1 + .35, (part.ref, p.num)


def no_model(t):
    return re.sub(r'\n\t\t\(model .*?\n\t\t\)', "", t, flags=re.S)


def taller(factor):
    return lambda t: re.sub(r"\(scale\s*\(xyz 1 1 1\)", f"(scale (xyz 1 1 {factor})", t)


@pytest.mark.parametrize("ref,change,item", [
    ("U4", no_model, "3D models"), ("U4", lambda t: re.sub(r'\(model "[^"]*"', '(model "${KIPRJMOD}/none.step"', t), "3D models"),
    ("HDMI1", taller(3), "Heights on the front")])
def test_a_part_without_model_or_too_high(good, failed, ref, change, item):
    assert failed(changed(good, ref, change)) == [item]


def test_a_high_part_on_the_back(good, failed, tmp_path):
    pcb = tmp_path / "a.kicad_pcb"
    pcb.write_text(good)
    low = next(p for p in mc.parts_of(hc.Seen(pcb), HW)[0] if not p.top and .8 < p.height < 1.6)
    assert failed(changed(good, low.ref, taller(3))) == ["Heights on the back"]


def test_an_unreadable_model_is_no_height(tmp_path):
    (tmp_path / "x.step").write_text("nothing")
    with pytest.raises(ValueError):
        mc.solid_box(tmp_path / "x.step")


@pytest.mark.parametrize("ref,dx,dy,item", [
    ("HDMI1", 0, .75, "HDMI1: mouth beyond the board edge"), ("TYPEC2", 0, 1.4, "TYPEC2: mouth beyond the board edge"),
    ("HDMI1", -10.8, 0, "TYPEC2 to HDMI1: two plugs side by side"), ("TF1", -.35, 0, "TF1: card at its stop"),
    ("TYPEC1", -.75, 0, "H1: M2.5 screw head, both faces")])
def test_a_moved_connector(good, failed, ref, dx, dy, item):
    assert failed(moved(good, ref, dx, dy)) == [item]


@pytest.mark.parametrize("ref,x,y,item", [
    ("D2", 11.1, -5, "TYPEC1: room for a plug of 12.35 x 6.5 mm"), ("D2", 66, 16.5, "TF1: path of the card"),
    ("D2", 2, 15, "J1: latch, 3.52 mm high when open"),
    ("D2", 5, 4, "H1: M2.5 screw head, both faces"), ("D2", 60, 26, "H4: M2.5 screw head, both faces"),
    ("R9", 4, 5.5, "H1: M2.5 screw head, both faces"), ("R9", 61.5, 5.2, "H2: M2.5 screw head, both faces"),
    ("R9", 5, 25, "H3: M2.5 screw head, both faces"), ("R9", 61.5, 24.8, "H4: M2.5 screw head, both faces")])
def test_a_part_in_the_way(good, failed, ref, x, y, item):
    """D2 sits on the front, R9 on the back. Two of the places are outside the board, so the lands of D2 fail at the edge as well."""
    found = [row for row in failed(put(good, ref, x, y)) if not row.startswith("Copper to the ")]
    # Hole names depend on the board: compare by what is under the head
    assert len(found) == 1 and (found[0] == item or item[0] == "H" and re.match(r"H\d: M2.5", found[0]))


@pytest.mark.parametrize("layer", ["F.Cu", "B.Cu"])
def test_copper_and_land_under_a_head(good, rows, layer):
    hole = "H1: M2.5 screw head, both faces"
    row = "H1: other copper than GND under the head"
    seen = rows(good)
    assert "PLANTED" not in seen[row].have
    a = good.index('(property "Reference" "H1"')
    at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)", good[good.rindex("(footprint ", 0, a):a])
    x, y = float(at[1]), float(at[2]) + 2

    def track(net):
        return good.rstrip()[:-1] + f'\t(segment (start {x - .2} {y}) (end {x + .2} {y}) (width 0.1) (layer "{layer}") (net "{net}"))\n)\n'
    seen = rows(track("PLANTED"))
    assert f"PLANTED track on the {'front' if layer == 'F.Cu' else 'back'} 1.95 mm" in seen[row].have and seen[row].ok is None and seen[hole].ok
    assert "GND track" not in rows(track("GND"))[row].have
    fill = (f'\t(zone (net "+5V") (layer "{layer}") (filled_polygon (layer "{layer}") (pts (xy {x} {y}) (xy {x + 1} {y}) (xy {x + 1} {y + 1}) (xy {x} {y + 1}))))\n)\n')
    assert "+5V zone" in rows(good.rstrip()[:-1] + fill)[row].have


def test_a_land_alone_under_the_head_fails(good, rows):
    """The body is outside, its land is not. A part that is not fitted still has its lands."""
    text = changed(put(good, "D2", 5, 4), "D2", lambda t: re.sub(r"\(attr smd", "(attr smd dnp", t))
    row = rows(text)["H1: M2.5 screw head, both faces"] if "D2" in rows(text)["H1: M2.5 screw head, both faces"].have else rows(text)["H3: M2.5 screw head, both faces"]
    assert row.ok is False and "land D2" in row.have and not re.search(r"(^|, )D2 on", row.have)


def test_a_missing_connector_or_hole_fails(good, failed):
    assert "Connectors" in failed(good.replace('"Reference" "J1"', '"Reference" "J9"', 1))
    assert "H2: M2.5 screw head, both faces" in failed(good.replace('"Reference" "H2"', '"Reference" "H9"', 1))


def test_exit_code_and_table(good, tmp_path):
    pcb, out = tmp_path / "b.kicad_pcb", tmp_path / "t.md"
    for text, code in ((good, 0), (moved(good, "TYPEC1", .31), 1)):
        pcb.write_text(text)
        run = subprocess.run([sys.executable, hc.ROOT / "tools/mechanical_check.py", f"X={pcb}", "--write", out], capture_output=True, text=True)
        assert run.returncode == code, run.stdout[-500:] + run.stderr[-500:]
        assert "a standard Raspberry Pi Zero case does not fit, on either layout. A fit is not required" in out.read_text() and ("**FAIL**" in out.read_text()) == bool(code)
