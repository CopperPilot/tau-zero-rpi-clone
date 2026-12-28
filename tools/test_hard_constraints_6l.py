"""tools/hard_constraints.py on the fallback board with one planted fault each. Without the fault every pass or fail row passes."""
import re
import subprocess

import pytest

import hard_constraints as hc


@pytest.fixture(scope="module")
def as_built():
    return subprocess.run(["git", "-C", str(hc.ROOT), "show", f"{hc.TAG}:{hc.PCB}"], capture_output=True, text=True, check=True).stdout


@pytest.fixture(scope="module")
def text(as_built):
    """The fallback board with the mounting holes of the final board."""
    assert as_built.count("(drill 3)") == 4
    return as_built.replace("(drill 3)", "(drill 2.7)")


@pytest.fixture(scope="module")
def base():
    return hc.fallback()


def moved(text, ref, dx=0.0, dy=0.0, turn=0):
    """The board with one footprint moved or turned."""
    end = text.index(f'(property "Reference" "{ref}"')
    start = text.rindex("(footprint ", 0, end)
    head = text[start:end]
    at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", head)
    new = f"\n\t\t(at {float(at[1]) + dx:.6f} {float(at[2]) + dy:.6f} {float(at[3] or 0) + turn:g})"
    return text[:start] + head[:at.start()] + new + head[at.end():] + text[end:]


@pytest.fixture
def failed(tmp_path, base):
    def run(text):
        pcb = tmp_path / "b.kicad_pcb"
        pcb.write_text(text)
        return [r.item for r in hc.check(pcb, base) if r.ok is False]
    return run


def test_the_fallback_board_passes_with_the_new_holes(text, failed):
    assert failed(text) == []


@pytest.mark.parametrize("drill,ok", [("3", False), ("2.81", False), ("2.69", False), ("2.8", True)])
def test_hole_diameter(as_built, failed, drill, ok):
    assert failed(as_built.replace("(drill 3)", "(drill 2.7)", 3).replace("(drill 3)", f"(drill {drill})")) == ([] if ok else ["Mounting hole diameter"])


@pytest.mark.parametrize("ref,dx,dy,item", [
    ("HDMI1", 3.05, 0, "HDMI1, mini-HDMI: movement"), ("HDMI1", 0, .1, "HDMI1, mini-HDMI: movement"),
    ("TYPEC1", -3.05, 0, "TYPEC1, USB (Pi: power): movement"), ("TYPEC2", 3.05, 0, "TYPEC2, USB (Pi: OTG): movement"),
    ("TF1", 0, -3.05, "TF1, microSD slot: movement"), ("J1", 0, 3.05, "J1, ribbon connector (Pi: camera): movement"),
    ("H3", .06, 0, "Mounting hole centres"), ("DP40", 0, .1, "40-pin header")])
def test_a_moved_part_is_found(text, failed, ref, dx, dy, item):
    found = failed(moved(text, ref, dx, dy))
    assert len(found) == 1 and found[0].startswith(item)


def test_a_connector_may_move_3_mm(text, failed, tmp_path, base):
    assert failed(moved(text, "HDMI1", 2.99)) == []
    rows = hc.check(tmp_path / "b.kicad_pcb", base)
    pair = [r for r in rows if r.item.startswith("HDMI1")]
    assert [r.ok for r in pair] == [True, None] and "+2.99" in pair[0].have and "-2.11" in pair[1].have


def test_a_turned_header_has_pin_1_at_the_wrong_end(text, failed):
    assert failed(moved(text, "DP40", turn=180)) == ["40-pin header"]
    assert failed(moved(text, "J1", turn=180))[0].startswith("J1")


VIA = r"\(via\n(\t+)\(at"


@pytest.mark.parametrize("old,new,item", [
    (VIA, r"(via blind\n\1(at", "Through vias only"), (VIA, r"(via micro\n\1(at", "Through vias only"),
    (r'(\(via\n[^@]*?\(layers "F\.Cu" )"B\.Cu"', r'\1"In1.Cu"', "Through vias only"),
    (r"(\(via\n[^@]*?\(size )[\d.]+", r"\g<1>0.25", "Via size"), (r"(\(via\n[^@]*?\(drill )[\d.]+", r"\g<1>0.1", "Via size"),
    (r"(\(via\n[^@]*?)(\(drill )", r"\1(padstack (mode front_inner_back))\2", "Vias with one size on all layers")])
def test_a_forbidden_via_is_found(text, failed, old, new, item):
    bad, n = re.subn(old, new, text, count=1)
    assert n == 1 and failed(bad) == [item]


def test_a_fourth_inner_layer_pair_is_found(text, failed):
    bad, n = re.subn(r'(\n\t\t\(\d+ "In4\.Cu" \w+[^\n]*\))', r'\1\n\t\t(12 "In5.Cu" signal)\n\t\t(14 "In6.Cu" signal)', text, count=1)
    assert n == 1 and "Copper layers" in failed(bad)


def test_an_outline_of_another_size_is_found(text, failed):
    assert "181" in text
    edges = re.findall(r"\n\t\(gr_(?:line|arc)(?:(?!\n\t\)).)*?\"Edge\.Cuts\"", text, re.S)
    bad = text
    for e in edges:
        bad = bad.replace(e, re.sub(r"\b(181|178(?:\.\d+)?|180\.\d+)(?=[ )])", lambda m: f"{float(m[1]) + .2:g}" if float(m[1]) >= 178 else m[1], e))
    assert "Outline" in failed(bad)


def test_missing_parts_and_unknown_footprints_are_no_pass(text, failed):
    assert failed(text.replace('"Reference" "HDMI1"', '"Reference" "HDMI9"', 1))[0].startswith("HDMI1")
    assert failed(text.replace('"lcsc:SD-SMD_DM3AT-SF-PEJM5"', '"lcsc:OTHER"', 1))[0].startswith("TF1")
    assert failed(text.replace('"Reference" "H2"', '"Reference" "H9"', 1)) == ["Mounting hole centres"]


def test_a_tag_on_another_board_stops(monkeypatch):
    monkeypatch.setattr(hc, "TAG_MD5", "00000000")
    with pytest.raises(ValueError):
        hc.fallback()


def test_the_document_says_that_a_case_does_not_fit(text, tmp_path, base):
    pcb = tmp_path / "b.kicad_pcb"
    pcb.write_text(text)
    out = hc.document({"b": ("0", hc.check(pcb, base))})
    assert "case does not fit: the HDMI opening is 5.10 mm off. A fit is not required" in out
    pcb.write_text(moved(text, "HDMI1", 5.1))
    assert "does not fit" not in hc.document({"b": ("0", hc.check(pcb, base))})
