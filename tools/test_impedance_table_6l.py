"""The table for JLCPCB follows the board: every width, spacing, layer and position in it comes from tracks."""
import copy
import json
import re
import zipfile

import pytest
import yaml

from rescope import impedance_table as it

SPEC = {"fab": {"stackup": "JLC06161H-1080A, 1.6 mm: F.Cu / 1080 0.0764 / In1 GND / core 0.6 / In2 sig / 3313 0.0918 / In3 GND / core 0.6 / In4 power / 1080 0.0764 / B.Cu"},
        "electrical": {"high_speed": [
            {"name": "USB", "nets": ["U_DP", "U_DM"], "kind": "diff_pairs", "diff_impedance_ohm": 90.},
            {"name": "BYTE", "nets": ["DQ0"], "kind": "length_match", "impedance_ohm": 50.},
            {"name": "CTRL", "nets": ["RST"], "kind": "length_match"}]}}
PROFILE = dict(basis="test", groups=["USB", "BYTE"], extra_ohm={"/radio/RF": 50}, tolerance=.1, report_length_mm=1., mask_mm=.015, mask_dk=3.8,
               mask_base_mm=.03, resolution=12)
COPPER = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
NETS = ["", "GND", "U_DP", "U_DM", "DQ0", "/radio/RF", "RST"]


def segment(net, layer, w, a, b):
    return (f'(segment (start {a[0]} {a[1]}) (end {b[0]} {b[1]}) (width {w}) (layer "{layer}") (net {NETS.index(net)}) '
            f'(uuid "{abs(hash((net, layer, w, a, b))):032x}"))')


def zone(layer, x0, y0, x1, y1):
    pts = f"(pts (xy {x0} {y0}) (xy {x1} {y0}) (xy {x1} {y1}) (xy {x0} {y1}))"
    return (f'(zone (net 1) (net_name "GND") (layer "{layer}") (uuid "{layer}{x0}{y0}") (hatch edge 0.5) (connect_pads (clearance 0.1)) (min_thickness 0.1) '
            f'(fill yes) (polygon {pts}) (filled_polygon (layer "{layer}") {pts}))')


def board(tmp_path, usb=.12, gap=.15, dq=.1, rf_layer="F.Cu", tracks=None, prepreg=.0764, extra=""):
    step = usb + gap
    lines = tracks or [segment("U_DP", "In2.Cu", usb, (10, 10), (30, 10)), segment("U_DM", "In2.Cu", usb, (10, 10 + step), (30, 10 + step)),
                       segment("DQ0", "B.Cu", dq, (10, 20), (16, 20)), segment("DQ0", "B.Cu", .09, (16, 20), (16.4, 20)),
                       segment("/radio/RF", rf_layer, .122, (40, 5), (40, 9)), segment("RST", "F.Cu", .2, (1, 1), (9, 1))]
    plies = [(prepreg, 3.91), (.6, 4.6), (.0918, 4.1), (.6, 4.6), (.0764, 3.91)]
    stack = ""
    for i, name in enumerate(COPPER):
        stack += f'(layer "{name}" (type "copper") (thickness {.035 if i in (0, 5) else .0152}))'
        if i < 5:
            stack += f'(layer "dielectric {i + 1}" (type "prepreg") (thickness {plies[i][0]}) (material "x") (epsilon_r {plies[i][1]}) (loss_tangent 0.02))'
    ids = dict(zip(COPPER, (0, 4, 6, 8, 10, 2)))
    layers = "".join(f'({ids[n]} "{n}" {"power" if n in ("In1.Cu", "In3.Cu", "In4.Cu") else "signal"})' for n in COPPER) + '(25 "Edge.Cuts" user)'
    nets = "".join(f'(net {i} "{n}")' for i, n in enumerate(NETS))
    planes = "".join(zone(n, 0, 0, 50, 30) for n in ("In1.Cu", "In3.Cu", "In4.Cu"))
    edge = '(gr_rect (start 0 0) (end 50 30) (stroke (width 0.05) (type default)) (fill no) (layer "Edge.Cuts") (uuid "e"))'
    path = tmp_path / "b.kicad_pcb"
    path.write_text(f'(kicad_pcb (version 20241229) (generator "test") (general (thickness 1.6)) (paper "A4") (layers {layers}) (setup (stackup {stack})) '
                    f'{nets} {edge} {" ".join(lines)} {planes} {extra})')
    return path


def table(path, tmp_path, **more):
    out = tmp_path / "t.txt"
    it.write(path, out, SPEC, PROFILE, **more)
    text = out.read_text()
    rows = [re.split(r"  +", line.strip()) for line in text.splitlines() if re.match(r"\d+ +L\d", line)]
    return text, {r[3] + " " + r[1]: r for r in rows}


def test_every_column(tmp_path):
    text, rows = table(board(tmp_path), tmp_path)
    assert rows == {
        "differential L3 (In2.Cu)": ["1", "L3 (In2.Cu)", "L2 (In1.Cu) + L4 (In3.Cu)", "differential", "0.1200", "0.150", "-", "90 ohm", "20.000, -10.000", "20.0"],
        "single-ended L1 (F.Cu)": ["2", "L1 (F.Cu)", "L2 (In1.Cu)", "single-ended", "0.1220", "-", "-", "50 ohm", "40.000, -7.000", "4.0"],
        "single-ended L6 (B.Cu)": ["3", "L6 (B.Cu)", "L5 (In4.Cu)", "single-ended", "0.1000", "-", "-", "50 ohm", "13.000, -20.000", "6.0"]}
    assert "JLC06161H-1080A" in text and "DRAFT" not in text and "1  U_DP, U_DM" in text and "2  RF\n" in text
    # The 0.4 mm neck is named, not hidden. A net without a target is not in the table.
    assert "L6 (B.Cu), single-ended 50 ohm nets, width 0.0900: 0.4 mm in total" in text and "RST" not in text


def test_the_table_follows_the_board(tmp_path):
    _, rows = table(board(tmp_path, usb=.111, gap=.177, dq=.0975, rf_layer="B.Cu"), tmp_path)
    assert rows["differential L3 (In2.Cu)"][4:6] == ["0.1110", "0.177"]
    assert {r[4] for k, r in rows.items() if k.startswith("single-ended L6")} <= {"0.0975", "0.1220"} and "single-ended L1 (F.Cu)" not in rows


def test_no_width_is_typed_in():
    code = it.__file__ and open(it.__file__).read()
    assert not re.findall(r"0?\.(?:0[89]|1[0-9])\d*\b(?!\s*\*)", code)


def test_ground_on_the_same_layer_makes_it_coplanar(tmp_path):
    _, rows = table(board(tmp_path, extra=zone("F.Cu", 40.261, 4, 45, 10)), tmp_path)
    row = rows["single-ended coplanar L1 (F.Cu)"]
    assert row[6] == "0.200"


def test_an_unrouted_net_stops_it(tmp_path):
    path = board(tmp_path, tracks=[segment("DQ0", "B.Cu", .1, (10, 20), (16, 20)), segment("/radio/RF", "F.Cu", .122, (40, 5), (40, 9))])
    with pytest.raises(ValueError, match="U_DP / U_DM"):
        table(path, tmp_path)
    text, rows = table(path, tmp_path, draft=True)
    assert "DRAFT" in text and "MISSING" in text and "U_DP / U_DM" in text and len(rows) == 2


def test_pair_that_never_couples_stops_it(tmp_path):
    with pytest.raises(ValueError, match="no parallel section"):
        table(board(tmp_path, gap=2.), tmp_path)


def test_a_stack_other_than_the_spec_stops_it(tmp_path):
    with pytest.raises(ValueError, match="Dielectric"):
        table(board(tmp_path, prepreg=.2104), tmp_path)


def test_a_group_that_lost_its_target_stops_it(tmp_path):
    spec = copy.deepcopy(SPEC)
    del spec["electrical"]["high_speed"][1]["impedance_ohm"]
    with pytest.raises(ValueError, match="BYTE"):
        it.write(board(tmp_path), tmp_path / "t.txt", spec, PROFILE)


def test_it_goes_into_the_gerber_zip_once_and_never_as_a_draft(tmp_path):
    z = tmp_path / "g.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("b-F_Cu.gtl", "x")
    with pytest.raises(ValueError, match="draft"):
        table(board(tmp_path), tmp_path, archive=z, draft=True)
    text, _ = table(board(tmp_path), tmp_path, archive=z)
    with zipfile.ZipFile(z) as f:
        assert f.namelist() == ["b-F_Cu.gtl", it.NAME] and f.read(it.NAME).decode() == text
    with pytest.raises(ValueError, match="already"):
        table(board(tmp_path), tmp_path, archive=z)


def test_the_real_spec_names_every_controlled_group():
    spec = yaml.safe_load((it.ROOT / "rea/spec.yaml").read_text())
    lines, _ = it.targets(spec, json.loads((it.ROOT / "rea/critical.json").read_text())["line_sections"])
    nets = {n for pair, _ in lines for n in pair}
    assert {o for _, o in lines} == {50, 90., 100.} and {"DDR_CK_P", "HTXC_N", "USB3_DM", "DDR_DQ15"} <= nets and any(n.endswith("RF_LINE") for n in nets)
