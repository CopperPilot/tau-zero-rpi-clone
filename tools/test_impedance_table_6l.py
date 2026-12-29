"""The table for JLCPCB follows the board: every width, spacing, layer and position in it comes from tracks."""
import copy
import json
import re
import sys
import uuid
import zipfile

import pytest
import yaml

from rescope import impedance_table as it

SPEC = {"fab": {"stackup": "JLC06101H-1080B, 1.0 mm: F.Cu / 1080 0.0764 / In1 GND / core 0.3 / In2 sig / 3313 0.0918 / In3 GND / core 0.3 / In4 power / 1080 0.0764 / B.Cu"},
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
            f'(uuid "{uuid.uuid5(uuid.NAMESPACE_OID, repr((net, layer, w, a, b)))}"))')


def lands(lines, also=()):
    """One footprint per end of every routed net. ``also`` holds lands that no track reaches."""
    ends = {}
    for line in lines:
        x0, y0, x1, y1 = map(float, re.search(r"start (\S+) (\S+)\) \(end (\S+) (\S+)\)", line).groups())
        layer, net = re.search(r'layer "([^"]+)"\) \(net (\d+)', line).groups()
        for spot in ((x0, y0), (x1, y1)):
            ends[spot, layer, int(net)] = ends.get((spot, layer, int(net)), 0) + 1
    # An end that two tracks share is a joint, not a land.
    spots = [k for k, n in ends.items() if n == 1] + [((x, y), layer, NETS.index(net)) for net, layer, x, y in also]
    return "".join(f'(footprint "x:P" (layer "F.Cu") (uuid "{i:08x}-0000-4000-8000-000000000001") (at {x} {y}) (property "Reference" "P{i}" (at 0 0) '
                   f'(layer "F.SilkS") (uuid "{i:08x}-0000-4000-8000-000000000002")) (pad "1" smd rect (at 0 0) (size 0.08 0.08) (layers "{layer}") '
                   f'(net {net} "{NETS[net]}") (uuid "{i:08x}-0000-4000-8000-000000000003")))' for i, ((x, y), layer, net) in enumerate(spots, 1))


def zone(layer, x0, y0, x1, y1):
    pts = f"(pts (xy {x0} {y0}) (xy {x1} {y0}) (xy {x1} {y1}) (xy {x0} {y1}))"
    return (f'(zone (net 1) (net_name "GND") (layer "{layer}") (uuid "{uuid.uuid5(uuid.NAMESPACE_OID, repr((layer, x0, y0)))}") (hatch edge 0.5) (connect_pads (clearance 0.1)) (min_thickness 0.1) '
            f'(fill yes) (polygon {pts}) (filled_polygon (layer "{layer}") {pts}))')


def board(tmp_path, usb=.12, gap=.15, dq=.1, rf_layer="F.Cu", tracks=None, prepreg=.0764, extra="", also=()):
    step = usb + gap
    lines = tracks or [segment("U_DP", "In2.Cu", usb, (10, 10), (30, 10)), segment("U_DM", "In2.Cu", usb, (10, 10 + step), (30, 10 + step)),
                       segment("DQ0", "B.Cu", dq, (10, 20), (16, 20)), segment("DQ0", "B.Cu", .09, (16, 20), (16.4, 20)),
                       segment("/radio/RF", rf_layer, .122, (40, 5), (40, 9)), segment("RST", "F.Cu", .2, (1, 1), (9, 1))]
    plies = [(prepreg, 3.91), (.3, 4.6), (.0918, 4.1), (.3, 4.6), (.0764, 3.91)]
    stack = ""
    for i, name in enumerate(COPPER):
        stack += f'(layer "{name}" (type "copper") (thickness {.035 if i in (0, 5) else .0152}))'
        if i < 5:
            stack += f'(layer "dielectric {i + 1}" (type "prepreg") (thickness {plies[i][0]}) (material "x") (epsilon_r {plies[i][1]}) (loss_tangent 0.02))'
    ids = dict(zip(COPPER, (0, 4, 6, 8, 10, 2)))
    layers = "".join(f'({ids[n]} "{n}" {"power" if n in ("In1.Cu", "In3.Cu", "In4.Cu") else "signal"})' for n in COPPER) + '(25 "Edge.Cuts" user)'
    nets = "".join(f'(net {i} "{n}")' for i, n in enumerate(NETS))
    planes = "".join(zone(n, 0, 0, 50, 30) for n in ("In1.Cu", "In3.Cu", "In4.Cu"))
    edge = '(gr_rect (start 0 0) (end 50 30) (stroke (width 0.05) (type default)) (fill no) (layer "Edge.Cuts") (uuid "00000000-0000-4000-8000-00000000000e"))'
    path = tmp_path / "b.kicad_pcb"
    path.write_text(f'(kicad_pcb (version 20241229) (generator "test") (general (thickness 1.0)) (paper "A4") (layers {layers}) (setup (stackup {stack})) '
                    f'{nets} {edge} {" ".join(lines)} {lands(lines, also)} {planes} {extra})')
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
    assert "JLC06101H-1080B" in text and "DRAFT" not in text and "1  U_DP, U_DM" in text and "2  RF\n" in text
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


GAP = [segment("U_DP", "In2.Cu", .12, (10, 10), (30, 10)), segment("U_DM", "In2.Cu", .12, (10, 10.27), (30, 10.27)),
       segment("/radio/RF", "F.Cu", .122, (40, 5), (40, 9)), segment("DQ0", "B.Cu", .1, (10, 20), (16, 20)), segment("DQ0", "B.Cu", .1, (17, 20), (20, 20))]


@pytest.mark.parametrize("change, net", [
    (dict(tracks=GAP), "DQ0"),                                 # a gap in the middle, every section measured
    (dict(also=[("DQ0", "B.Cu", 20, 20)]), "DQ0"),             # one land of a branch not reached
    (dict(also=[("U_DM", "F.Cu", 30, 10.27)]), "U_DM"),        # track end under a land of another layer, no via
    (dict(also=[("/radio/RF", "F.Cu", 44, 9)]), "/radio/RF"),
])
def test_an_open_connection_on_a_controlled_net_stops_it(tmp_path, change, net):
    path, z = board(tmp_path, **change), tmp_path / "g.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("b-F_Cu.gtl", "x")
    with pytest.raises(ValueError, match=f"open connection.*{net}"):
        table(path, tmp_path, archive=z)
    assert not (tmp_path / "t.txt").exists() and zipfile.ZipFile(z).namelist() == ["b-F_Cu.gtl"]
    text, _ = table(path, tmp_path, draft=True)
    assert "DRAFT" in text and re.search(rf"OPEN.*\n.*{net}", text)


def test_an_open_connection_elsewhere_does_not_stop_it(tmp_path):
    text, rows = table(board(tmp_path, also=[("RST", "F.Cu", 20, 1)]), tmp_path)
    assert len(rows) == 3 and "OPEN" not in text


def test_a_controlled_net_with_one_land_stops_it(tmp_path):
    """Nothing to be open against, so nothing is proven: the connectivity needs at least two lands."""
    path = board(tmp_path)
    data = path.read_text()
    last = re.findall(r'\(footprint "x:P".*?\(net 4 "DQ0"\) \(uuid "[^"]+"\)\)\)', data)[-1]
    path.write_text(data.replace(last[last.rindex('(footprint "x:P"'):], ""))
    with pytest.raises(ValueError, match="DQ0"):
        table(path, tmp_path)


def test_pair_that_never_couples_stops_it(tmp_path):
    with pytest.raises(ValueError, match="no parallel section"):
        table(board(tmp_path, gap=2.), tmp_path)


def pair(coupled, dm=.12):
    """U_DP and U_DM side by side for ``coupled`` mm from x = 10, then 3 mm apart up to x = 30. The other nets as usual."""
    a = 10 + coupled
    return [segment("U_DP", "In2.Cu", .12, (10, 10), (30, 10)), segment("U_DM", "In2.Cu", .12, (10, 10.27), (a, 10.27)),
            segment("U_DM", "In2.Cu", .12, (a, 10.27), (a, 13)), segment("U_DM", "In2.Cu", dm, (a, 13), (30, 13)),
            segment("/radio/RF", "F.Cu", .122, (40, 5), (40, 9)), segment("DQ0", "B.Cu", .1, (10, 20), (16, 20))]


def test_a_mostly_uncoupled_pair_gets_a_row_per_track(tmp_path):
    """Two lines that do not couple are two single lines of half the target. The coupled part is too short for a row."""
    text, rows = table(board(tmp_path, tracks=pair(.5)), tmp_path)
    row = rows["single-ended, half of a pair L3 (In2.Cu)"]
    assert row[2] == "L2 (In1.Cu) + L4 (In3.Cu)" and row[4:6] == ["0.1200", "-"] and row[7] == "45 ohm"
    # 19.5 on U_DP and 2.73 + 19.5 on U_DM, less the ends within three widths of the other track: sqrt(.48^2 - .27^2) = .40 and .48 - .27 = .21
    assert row[8] == "20.250, -13.000" and row[9] == "41.1"
    assert not any("differential" in k for k in rows) and re.search(rf"^ +{row[0]}  U_DP, U_DM$", text, re.M)
    assert "Half of a pair: " in text and "do not run side by side" not in text


def test_each_width_of_an_uncoupled_pair_has_its_own_row(tmp_path):
    path = board(tmp_path, tracks=pair(.5, dm=.13))
    it.write(path, tmp_path / "t.txt", SPEC, PROFILE)
    halves = [line.split("  ") for line in (tmp_path / "t.txt").read_text().splitlines() if "half of a pair  " in line]
    assert len(halves) == 2 and {w for w in ("0.1200", "0.1300") for h in halves if w in h} == {"0.1200", "0.1300"}


def test_a_mostly_coupled_pair_keeps_its_differential_row_only(tmp_path):
    text, rows = table(board(tmp_path, tracks=pair(15)), tmp_path)
    assert rows["differential L3 (In2.Cu)"][9] == "15.0" and not any("half" in k for k in rows)
    assert "do not run side by side (escapes, length tuning): 12.1 mm" in text  # 12.73 less .61 near the corner


def test_a_mostly_uncoupled_pair_still_shows_its_coupled_part(tmp_path):
    _, rows = table(board(tmp_path, tracks=pair(6)), tmp_path)
    assert rows["differential L3 (In2.Cu)"][9] == "6.0" and rows["single-ended, half of a pair L3 (In2.Cu)"][9] == "30.1"  # 30.73 less .61 near the corner


def run(monkeypatch, capsys, path, out, *more, profile=PROFILE):
    root = out.parent / "root"
    (root / "rea").mkdir(parents=True, exist_ok=True)
    (root / "rea/spec.yaml").write_text(yaml.safe_dump(SPEC))
    (root / "rea/critical.json").write_text(json.dumps({"line_sections": profile}))
    monkeypatch.setattr(it, "ROOT", root)
    monkeypatch.setattr(sys, "argv", ["impedance_table.py", str(path), str(out), *more])
    try:
        code = it.main()
    except SystemExit as exc:
        code = exc.code
    return code, capsys.readouterr().out


def test_a_row_outside_the_tolerance_stops_it(tmp_path, monkeypatch, capsys):
    good, out, z = board(tmp_path), tmp_path / "t.txt", tmp_path / "g.zip"
    code, said = run(monkeypatch, capsys, good, out)
    assert not code and "OUTSIDE" not in said and out.exists()
    out.unlink()
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("b-F_Cu.gtl", "x")
    bad = board(tmp_path, dq=.2)
    code, said = run(monkeypatch, capsys, bad, out, "--zip", str(z))
    assert code and "1 row outside" in code and "B.Cu" in code
    assert len(re.findall("OUTSIDE the tolerance", code)) == 1 and "about" in code
    assert not out.exists() and zipfile.ZipFile(z).namelist() == ["b-F_Cu.gtl"]
    # A draft is written, but it does not pass either.
    code, said = run(monkeypatch, capsys, bad, out, "--draft")
    assert code and "DRAFT" in out.read_text() and "OUTSIDE the tolerance" in said


def test_an_uncoupled_pair_is_judged_by_half_its_target(tmp_path, monkeypatch, capsys):
    narrow = [s.replace("(width 0.12)", "(width 0.09)") if "In2.Cu" in s else s for s in pair(.5)]
    code, _ = run(monkeypatch, capsys, board(tmp_path, tracks=narrow), tmp_path / "t.txt")
    assert code and re.search(r"In2.Cu +single-ended, half of a pair 0.0900 / -: about .* target 45, OUTSIDE", code)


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


def usb(dp, dm, w=.12):
    """U_DP and U_DM through these corners on In2.Cu, the other nets as usual."""
    lines = [segment(net, "In2.Cu", w, a, b) for net, pts in (("U_DP", dp), ("U_DM", dm)) for a, b in zip(pts, pts[1:])]
    return lines + [segment("/radio/RF", "F.Cu", .122, (40, 5), (40, 9)), segment("DQ0", "B.Cu", .1, (10, 20), (16, 20))]


def steps(gaps, w=.12, long=.8, first=1., good=.15):
    """Corners of U_DM beside a straight U_DP on y = 10: ``first`` mm at the good gap, then ``long`` mm at each gap, with a jog in between."""
    x, pts = 10., [(10., 10 + w + good), (10. + first, 10 + w + good)]
    x += first
    for g in gaps:
        pts += [(round(x + .05, 4), round(10 + w + g, 4)), (round(x + .05 + long, 4), round(10 + w + g, 4))]
        x += .05 + long
    return pts


# One millimetre at the right gap, then 20 mm much too close and slightly out of parallel. It came out as an uncoupled pair that passes.
TILTED = usb([(10, 10), (31, 10)], [(10, 10.27), (11, 10.27), (11.1, 10.17), (31, 10.19)])
# 19 mm at bad gaps, no piece as long as 1 mm. It gave no row at all.
STEPPED = usb([(10, 10), (30.55, 10)], steps([.05, .06, .055, .065] * 6)[:-2])


@pytest.mark.parametrize("tracks", [TILTED, STEPPED], ids=["tilted", "in steps"])
def test_a_pair_at_a_bad_gap_fails_even_if_no_piece_is_long_and_parallel(tmp_path, monkeypatch, capsys, tracks):
    out = tmp_path / "t.txt"
    code, _ = run(monkeypatch, capsys, board(tmp_path, tracks=tracks), out)
    assert code and "U_DP / U_DM" in code and "for 90 ohm" in code and not out.exists()
    code, _ = run(monkeypatch, capsys, board(tmp_path, tracks=tracks), out, "--draft")
    assert code and "U_DP / U_DM" in code and "single-ended, half of a pair L3" not in out.read_text()


def test_short_bad_pieces_add_up_only_over_the_limit(tmp_path):
    """Under 1 mm in all, as at the lands of a connector, is no fault."""
    m = it.write(board(tmp_path, tracks=usb([(10, 10), (30, 10)], [(10, 10.27), (29, 10.27), (29.05, 10.175), (29.55, 10.175), (29.6, 10.27), (30, 10.27)])),
                 tmp_path / "t.txt", SPEC, PROFILE)
    assert not it.refusal(m)


def test_a_tilted_pair_at_a_good_gap_is_named_with_its_spacing(tmp_path):
    text, rows = table(board(tmp_path, tracks=usb([(10, 10), (31, 10)], [(10, 10.27), (12, 10.27), (31, 10.29)])), tmp_path)
    assert rows["differential L3 (In2.Cu)"][9] == "2.0" and not any("half" in k for k in rows)
    line, = re.findall(r"^  L3 \(In2.Cu\), 90 ohm.*$", text, re.M)
    assert "width 0.1200" in line and "spacing 0.150 to 0.170" in line and "19.0 mm" in line and "U_DP, U_DM" in line
    assert "do not run side by side" not in text


@pytest.mark.parametrize("w, coupled", [(.15, True), (.12, False)])
def test_three_widths_decide_whether_a_wide_gap_is_coupled(tmp_path, w, coupled):
    """0.5 mm at the right gap, then 0.40 to 0.45 mm. Within three widths that is a differential run at the wrong spacing. Outside it is an
    uncoupled pair, which stands in the table with its coupled share. It is never dropped without a word."""
    y = 10 + w
    m = it.write(board(tmp_path, tracks=usb([(10, 10), (31, 10)], [(10, y + .15), (10.5, y + .15), (10.8, y + .4), (31, y + .4499)], w)),
                 tmp_path / "t.txt", SPEC, PROFILE, draft=True)
    text = (tmp_path / "t.txt").read_text()
    assert ("spacing 0." in text and "to 0.450" in text) == coupled
    listed = re.findall(r"U_DP / U_DM: (\d+) % of its length", text)
    assert (listed == []) if coupled else (int(listed[0]) < 10 and any(k[0] == it.HALF for k in m.rows))


def test_the_short_pieces_of_unequal_width_count_as_well(tmp_path):
    """The model of the pipeline skips a mate of another width. Both widths are tried, and the worse one counts."""
    tracks = usb([(10, 10), (31, 10)], [(10, 10.27), (12, 10.27)])
    tracks += [segment("U_DM", "In2.Cu", .13, (12, 10.27), (12.1, 10.18)), segment("U_DM", "In2.Cu", .13, (12.1, 10.18), (31, 10.18))]
    assert "U_DP / U_DM" in it.refusal(it.write(board(tmp_path, tracks=tracks), tmp_path / "t.txt", SPEC, PROFILE, draft=True))


def test_short_uncoupled_pieces_of_a_loose_pair_add_up(tmp_path):
    """Six widths far too thin, each piece under 1 mm, on a pair that hardly couples."""
    x, tracks = 10.5, usb([(10, 10), (10.5, 10)], [(10, 10.27), (10.5, 10.27)])
    tracks += [segment("U_DP", "In2.Cu", .12, (10.5, 10), (10.5, 8)), segment("U_DM", "In2.Cu", .12, (10.5, 10.27), (10.5, 13))]
    for i in range(6):
        for net, y in (("U_DP", 8), ("U_DM", 13)):
            tracks.append(segment(net, "In2.Cu", round(.06 + i / 1000, 3), (round(x, 3), y), (round(x + .9, 3), y)))
        x += .9
    assert "U_DP / U_DM" in it.refusal(it.write(board(tmp_path, tracks=tracks), tmp_path / "t.txt", SPEC, PROFILE, draft=True))


def apart(width, mm=8., good=14.):
    """The reviewer's pair: ``good`` mm at the right gap, then ``mm`` on each leg alone at ``width``, on both sides."""
    x = 10 + good
    tracks = usb([(10, 10), (x, 10)], [(10, 10.27), (x, 10.27)])
    for net, y0, y1 in (("U_DP", 10, 8), ("U_DM", 10.27, 12.27)):
        tracks += [segment(net, "In2.Cu", width, (x, y0), (x, y1)), segment(net, "In2.Cu", width, (x, y1), (round(x + mm - 2, 3), y1))]
    return tracks


def group(name, ohm=90.):
    spec = copy.deepcopy(SPEC)
    spec["electrical"]["high_speed"][0].update(name=name, diff_impedance_ohm=ohm)
    return spec, {**PROFILE, "groups": [name, "BYTE"]}


def split(tmp_path, tracks, name="USB_DIFF", ohm=90.):
    m = it.write(board(tmp_path, tracks=tracks), tmp_path / "t.txt", *group(name, ohm), draft=True)
    return m, (tmp_path / "t.txt").read_text()


@pytest.mark.parametrize("name", ["USB_DIFF", "HDMI_TMDS", "DDR_CK", "OTHER"])
@pytest.mark.parametrize("width", [.05, .30])
def test_uncoupled_pieces_of_a_mostly_coupled_pair_far_off_are_refused(tmp_path, name, width):
    """64 % good coupling, then 8 mm per leg at about 134 or 60 ohm. It passed as "keep as drawn"."""
    m, _ = split(tmp_path, apart(width), name)
    said = it.refusal(m)
    assert not m.loose and "U_DP / U_DM" in said and any("alone" in s and f"{width:.4f}" in s for s in m.stray)
    with pytest.raises(ValueError, match="U_DP / U_DM"):
        it.write(board(tmp_path, tracks=apart(width)), tmp_path / "x.txt", *group(name))
    assert not (tmp_path / "x.txt").exists()


def test_uncoupled_pieces_near_the_target_pass_and_are_listed_with_their_ohm(tmp_path, monkeypatch, capsys):
    m, text = split(tmp_path, apart(.12))
    assert not it.refusal(m)
    line, = re.findall(r"^  L3 \(In2.Cu\), 90 ohm, width 0.1200.* mm.*$", text[text.index("do not run side by side"):], re.M)
    assert "U_DP 7.8" in line and "U_DM 7.8" in line and " 96" not in line  # the first .21 mm of each leg are near
    row, = [s for s in it.summary(m) if "alone" in s]
    assert "In2.Cu" in row and "0.1200" in row and "about 92.6 ohm" in row and "70 to 110" in row


def test_every_width_of_the_uncoupled_pieces_is_named(tmp_path):
    tracks = apart(.12) + [segment("U_DP", "In2.Cu", .05, (30, 8), (30.6, 8))]
    m, text = split(tmp_path, tracks)
    assert re.search(r"width 0.0500: U_DP 0\.6 mm", text) and re.search(r"width 0.1200: U_DP 7\.8 mm, U_DM", text)
    assert not it.refusal(m)  # under report_length_mm in all


def test_uncoupled_pieces_out_of_range_add_up(tmp_path):
    tracks = apart(.12) + [segment("U_DP", "In2.Cu", .05, (30, 8), (30.6, 8)), segment("U_DP", "In2.Cu", .06, (30.6, 8), (31.2, 8))]
    assert "1.2 mm" in it.refusal(split(tmp_path, tracks)[0])


def test_the_limits_are_those_of_the_sources():
    """USB 2.0 7.1.6.2 printed p144, Samsung K4B4G1646E Tables 19 and 23. A change needs another source.
    HDMI keeps the +/-10 % of the table: 85 to 115 ohm in HDMI 1.3 Table 4-20 is for a sink, and this board is a source."""
    assert it.ALONE["USB"][:2] == (70., 110.) and it.ALONE["HDMI"][:2] == (90., 110.)
    assert it.DDR_EDGE_PS == pytest.approx(.4 * 1.35 / 12 * 1000)
    spec = yaml.safe_load((it.ROOT / "rea/spec.yaml").read_text())
    pairs = [g["name"] for g in spec["electrical"]["high_speed"] if g.get("diff_impedance_ohm")]
    assert pairs and all(it.interface(n) for n in pairs) and it.interface("OTHER") is None


@pytest.mark.parametrize("mm, passes", [(.6, True), (4, False)])
def test_a_dram_pair_is_judged_by_its_electrical_length(tmp_path, mm, passes):
    """0.05 mm wide. Short against 45 ps it reflects less than a long line that is 10 % off, which the table allows."""
    tracks = apart(.11) + [segment("U_DP", "In2.Cu", .05, (30, 8), (30 + mm, 8))]
    stray = split(tmp_path, tracks, "DDR_CK", 100.)[0].stray
    assert (stray == []) if passes else ("45 ps edge" in stray[0])


def test_an_unknown_interface_has_the_tolerance_of_the_table(tmp_path):
    """0.095 mm: about 103 ohm for 90. Inside the range of USB, outside +/-10 %."""
    assert not it.refusal(split(tmp_path, apart(.095))[0])
    assert "+/-10 %" in it.refusal(split(tmp_path, apart(.095), "OTHER")[0])
