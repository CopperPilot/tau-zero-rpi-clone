"""The thermal table of TABLES.md section 5 must follow from the model, and the cap in the model from the device tree."""
from pathlib import Path
import re
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/rescope"))
import necks
import thermal


def test_power_and_temperature_are_inverse():
    for air in (25, 40):
        for board in thermal.BOARD_TO_AIR:
            assert thermal.temperatures(thermal.soc_power(105, air, board=board), air, board=board)[1] == pytest.approx(105)


def test_the_table_holds_the_model_numbers():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("## 5. SoC temperature"):text.index("## 6. Antenna")]
    for air in (25, 40):
        for limit in (70, 105, 110):
            assert f"{thermal.soc_power(limit, air):.2f} W" in text, (air, limit)
        for name, sys_w in (("1008 MHz", 0), ("1008 MHz", thermal.SYS_GUIDE), ("480 MHz", 0), ("480 MHz", thermal.SYS_GUIDE)):
            got = thermal.temperatures(thermal.CPU[name] + thermal.INTERFACE + sys_w, air)
            assert f"{got[0]:.0f} / {got[1]:.0f} C" in text, (air, name, sys_w)


def test_the_measured_board_rows_follow_the_model():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5a."):text.index("### 5b.")]
    assert "{:.1f} to {:.1f} C/W".format(*thermal.WHOLE_BOARD) in text and thermal.WHOLE_BOARD[0] < thermal.WHOLE_BOARD[1]
    for air in (25, 40):
        for power in (thermal.board_power(), thermal.FULL):
            assert f"{power:.2f} W" in text
            assert "{:.0f} to {:.0f} C".format(*(air + power * r for r in thermal.WHOLE_BOARD)) in text, (air, power)
            assert f"at most {thermal.sink(power, air) - thermal.JUNCTION_TO_CASE - 1:.0f} C/W" in text, (air, power)


def test_a_sink_of_the_calculated_size_holds_the_limit():
    r, board = thermal.sink(2.2, 40), thermal.WHOLE_BOARD[1]
    assert 40 + 2.2 * r * board / (r + board) == pytest.approx(70)


def test_no_temperature_row_is_a_pass():
    """Everything in section 5 rests on another board or on assumed numbers."""
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5a."):text.index("## 6. Antenna")]
    assert "PASS" not in text


def test_a_neck_warms_like_a_bar_with_both_ends_held():
    """Independent of the formula: I^2 R l / (8 k A) of a copper bar, 0.5 x 0.0152 mm, 2 mm long, k and rho tied by Wiedemann-Franz at 85 C."""
    rho, area, length, amp = 2.16e-8, .5e-3 * 15.2e-6, 2e-3, 1.
    k, ohm = thermal.LORENZ * thermal.NECK_END / rho, rho * length / area
    assert thermal.neck_rise(amp * ohm) == pytest.approx(amp ** 2 * ohm * length / (8 * k * area), rel=.01)


def test_the_neck_table_follows_the_formula_and_stays_open():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5e."):text.index("## 6. Antenna")]
    rows = re.findall(r"^\| (\S+) \| [\d.]+ A \| ([\d.]+) mV \| ([\d.]+) K \| ([\d.]+) K \| \S+ at \([\d., ]+\) \| \d+ mW \|$", text, re.M)
    assert len(rows) == 4
    for _, whole, bound, _ in rows:
        assert thermal.neck_rise(float(whole) / 1e3) == pytest.approx(float(bound), abs=.11)
    over = [(name, rise) for name, _, _, rise in rows if float(rise) > thermal.NECK_RISE]
    assert over == [("+5V", "12.30")] and "**+5V is over the limit: 12.3 K**" in text
    assert "0.23 W/(m K)" in text and necks.FR4 == .23e-3 and "2.23e-8" in text and necks.LORENZ_COPPER == 2.23e-8
    assert "**OPEN until" in text and "not the release board" in text


def test_the_cap_and_the_trip_of_the_model_are_those_of_the_device_tree():
    dts = (ROOT / "firmware/u-boot/dts/sun50i-h616-tau-zero.dts").read_text()
    assert "/delete-node/ opp-1032000000;" in dts and "/delete-node/ opp-1008000000;" not in dts
    assert dts.count(f"temperature = <{thermal.TRIP}000>;") == 4


def test_5e_names_the_command_that_closes_it():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5e."):text.index("## 6. Antenna")]
    assert "`python tools/rescope/necks.py BOARD.kicad_pcb`" in text and (ROOT / "tools/rescope/necks.py").is_file()


def solved_strip(pieces):
    """In4 copper along x from pieces (length, width) in mm, 1 A from the left end to the right end. Returns the mesh, its drops and the drop of a bar of each piece."""
    import shapely as sh
    from rea_hardware.gates import dc_drop
    boxes, x = [], 0.
    for length, width in pieces:
        boxes.append(sh.box(x, -width / 2, x + length, width / 2))
        x += length
    mesh = dc_drop.Mesh()
    mesh.sheet("In4.Cu", sh.union_all(boxes), .0152, {"S.1": sh.box(.2, -4, .6, 4), "L.1": sh.box(x - .6, -4, x - .2, 4)}, .1)
    drops = mesh.solve({"S.1": -1., "L.1": 1.}, "S.1", 85., 20., diagnose_island=True)["drop_mV"]
    return mesh, drops, [dc_drop._rho(85.) * length / (width * .0152) * 1e3 for length, width in pieces]


LONG = [(10, 10), (25, 1), (10, 10)]
HIDDEN = [(10, 10), (25, 1), (10, 10), (.5, .4), (10, 10)]      # the same, with a denser spot behind it


def hottest(mesh, **how):
    return necks.hottest(mesh, necks.heat(mesh, **how))


def everywhere(rate, layer="In4.Cu"):
    import shapely as sh
    return {layer: [(rate, sh.box(-1e3, -1e3, 1e3, 1e3))]}


ENDS = ("S.1", "L.1")


def test_a_cooled_strip_follows_the_closed_solution():
    """Bar of width w, its two ends held, loss g per area: q / g (1 - cosh(x / a) / cosh(l / 2a)), a = sqrt(k t / g), q = rho I^2 / (w^2 t)."""
    import math
    import numpy as np
    import shapely as sh
    from rea_hardware.gates import dc_drop
    long, wide, thick, rate = 12., 1., .0152, 383e-6
    mesh = dc_drop.Mesh()
    mesh.sheet("In4.Cu", sh.box(0, 0, long + 1, wide), thick, {"S.1": sh.box(0, 0, .5, wide), "L.1": sh.box(long + .5, 0, long + 1, wide)}, .1)
    mesh.solve({"S.1": -1., "L.1": 1.}, "S.1", 85., 20., diagnose_island=True)
    rise = necks.heat(mesh, everywhere(rate), held=ENDS)
    a, q = math.sqrt(necks.COPPER * thick / rate), necks.RHO / (wide ** 2 * thick)
    (_, corners, index), = mesh.elements
    x = corners[..., 0] - .5 - long / 2
    assert np.allclose(rise[index], q / rate * (1 - np.cosh(x / a) / math.cosh(long / 2 / a)), atol=.003 * q / rate)
    assert rise.max() > 1.5


def test_without_loss_the_ends_give_the_bound_of_kohlrausch():
    """The same whole drop: V^2 / (8 L T0), which neck_rise becomes for a small rise."""
    for pieces in (LONG, HIDDEN):
        mesh, drops, _ = solved_strip(pieces)
        top, _, _ = hottest(mesh, held=ENDS, copper=thermal.LORENZ * thermal.NECK_END / necks.RHO)
        volt = drops["L.1"] / 1e3
        assert top == pytest.approx(volt ** 2 / (8 * thermal.LORENZ * thermal.NECK_END), rel=.003)
        assert top == pytest.approx(thermal.neck_rise(volt), rel=.05) and top >= thermal.neck_rise(volt)


def test_a_long_neck_is_not_hidden_by_a_denser_spot():
    """Found in review: 1 x 25 mm at 1 A drops 35.6 mV, 17.7 K. A 0.4 x 0.5 mm spot behind it made the first version of the tool report 0.06 K."""
    for pieces in (LONG, HIDDEN):
        mesh, _, bars = solved_strip(pieces)
        assert bars[1] == pytest.approx(35.6, abs=.1)
        assert hottest(mesh, held=ENDS)[0] > 17.7
        top, layer, at = hottest(mesh, sinks=everywhere(383e-6))      # ground 0.6 mm away: q / g in the middle of the neck
        assert layer == "In4.Cu" and 10 < at[0] < 35 and top == pytest.approx(necks.RHO / .0152 / 383e-6, rel=.08)


def test_half_the_mesh_size_changes_little():
    import shapely as sh
    from rea_hardware.gates import dc_drop
    copper = sh.union_all([sh.box(0, 0, 5, 5), sh.box(5, 2, 5.64, 2.15), sh.box(5.64, 0, 10.64, 5)])     # as on base_d17: 0.15 mm wide, 0.97 A
    tops = []
    for pitch in (.1, .05):
        mesh = dc_drop.Mesh()
        mesh.sheet("In4.Cu", copper, .0152, {"S.1": sh.box(.2, 1, .6, 4), "L.1": sh.box(10, 1, 10.4, 4)}, pitch)
        mesh.solve({"S.1": -.97, "L.1": .97}, "S.1", 85., 20., diagnose_island=True)
        tops.append(hottest(mesh, sinks=everywhere(383e-6))[0])
    assert tops[1] == pytest.approx(tops[0], rel=.03) and tops[1] > 1.5


def test_heat_leaves_only_where_ground_lies_opposite():
    import shapely as sh
    mesh, _, _ = solved_strip(LONG)
    for none in (None, {}, everywhere(1., "F.Cu"), {"In4.Cu": [(1., sh.box(500, 500, 501, 501))]}):
        with pytest.raises(ValueError, match="without any way out"):
            necks.heat(mesh, none)
    half = {"In4.Cu": [(383e-6, sh.box(-1, -9, 22.5, 9))]}
    assert hottest(mesh, sinks=half)[0] > hottest(mesh, sinks=everywhere(383e-6))[0]


def test_only_the_next_layers_cool(monkeypatch):
    import types
    names = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
    gaps = [(.0764, 3.91), (.6, 4.6), (.0918, 4.1), (.6, 4.6), (.0764, 3.91)]
    monkeypatch.setattr(necks, "filled_planes", lambda root, net: {"In1.Cu": "one", "In3.Cu": "three"})
    got = necks.ground(types.SimpleNamespace(stack=types.SimpleNamespace(copper=names, gaps=gaps)), root=[])
    assert got["In4.Cu"] == [(pytest.approx(383e-6, rel=.01), "three")] and got["F.Cu"] == [(pytest.approx(3010e-6, rel=.01), "one")]
    assert [s for _, s in got["In2.Cu"]] == ["one", "three"] and got["B.Cu"] == [] == got["In1.Cu"]


def vdd_sys(tmp_path, without=()):
    """VDD_SYS of layout D, base_d17 (md5 19909486): all its copper and pads, nothing else of the board."""
    import gzip
    import json
    from rea_hardware import routing
    from rea_hardware.gates import dc_drop
    path = tmp_path / "vdd_sys.kicad_pcb"
    path.write_bytes(gzip.decompress((ROOT / "tools/data/vdd_sys_d17.kicad_pcb.gz").read_bytes()))
    board, net = routing.load(path), "+0V9_VDD_SYS"
    assert len(board.vias) == 25
    board.vias = [v for i, v in enumerate(board.vias) if i not in without]
    currents = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"][0]["currents_A"][net]
    mesh = dc_drop.extract(board, net, .1)
    source = min(currents, key=currents.get)
    drops = mesh.solve(currents, source, 85., 20., diagnose_island=True)["drop_mV"]
    return max(drops[p] for p, i in currents.items() if i > 0), hottest(mesh, sinks=everywhere(383e-6))[0]


def test_fewer_vias_never_look_cooler(tmp_path):
    """Found in review: with five vias of VDD_SYS taken away the whole drop rose, but the drop reported for the neck fell from 3.7 to 0.4 mV."""
    whole, before = vdd_sys(tmp_path)
    less, after = vdd_sys(tmp_path, without=(6, 9, 13, 16, 21))
    assert whole == pytest.approx(13.2, abs=.05) and less > whole and after >= before > .5
