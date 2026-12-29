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
    rows = re.findall(r"^\| (\S+) \| [\d.]+ A \| ([\d.]+) mV \| ([\d.]+) K \| ([\d.]+) mV \| ([\d.]+) K \| .* \| \d+ mW \|$", text, re.M)
    assert len(rows) == 4
    for _, whole, bound, stretch, rise in rows:
        assert float(stretch) <= float(whole)
        for volt, kelvin in ((whole, bound), (stretch, rise)):
            assert thermal.neck_rise(float(volt) / 1e3) == pytest.approx(float(kelvin), abs=.11)
    assert {name: bound for name, _, bound, _, _ in rows if float(bound) > thermal.NECK_RISE} == {"+0V9_VDD_CPU": "22.1", "+5V": "23.5"}
    assert f"more than {necks.WIDE:.1f} A/mm2" in text
    assert f"**{thermal.neck_volt() * 1e3:.1f} mV across one neck**" in text and "**OPEN until" in text and "not the release board" in text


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


def test_a_long_neck_is_not_hidden_by_a_denser_spot():
    """Found in review: 1 x 25 mm at 1 A drops 35.6 mV, 17.7 K. A 0.4 x 0.5 mm spot behind it made the tool report 0.06 K."""
    for pieces in (LONG, HIDDEN):
        mesh, drops, bars = solved_strip(pieces)
        r = necks.worst(mesh, drops["L.1"])
        assert bars[1] == pytest.approx(35.6, abs=.1) and bars[1] <= r["drop"] < 1.1 * bars[1]
        assert 17.7 < r["rise"] < 21 and r["rise"] > thermal.NECK_RISE
        assert r["layer"] == "In4.Cu" and r["at"][0] == pytest.approx(22.5, abs=2)


def test_two_branches_are_judged_apart():
    """A narrow branch beside a wide one: its own density and drop count, not the mean over both."""
    import shapely as sh
    from rea_hardware.gates import dc_drop
    copper = sh.union_all([sh.box(0, 0, 10, 20), sh.box(35, 0, 45, 20), sh.box(10, 0, 35, 1), sh.box(10, 10, 35, 20)])
    mesh = dc_drop.Mesh()
    mesh.sheet("In4.Cu", copper, .0152, {"S.1": sh.box(.2, 1, .6, 19), "L.1": sh.box(44.4, 1, 44.8, 19)}, .2)
    drops = mesh.solve({"S.1": -6., "L.1": 6.}, "S.1", 85., 20., diagnose_island=True)["drop_mV"]
    assert necks.worst(mesh, drops["L.1"])["drop"] > 15


def test_wide_copper_is_no_stretch():
    mesh, drops, _ = solved_strip([(30, 10)])
    r = necks.worst(mesh, drops["L.1"])
    assert r["drop"] < .3 * drops["L.1"]        # only the corners of the two contacts are dense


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
    drops = mesh.solve(currents, min(currents, key=currents.get), 85., 20., diagnose_island=True)["drop_mV"]
    whole = max(drops[p] for p, i in currents.items() if i > 0)
    return whole, necks.worst(mesh, whole)


def test_fewer_vias_never_look_cooler(tmp_path):
    """Found in review: with five vias of VDD_SYS taken away the whole drop rose, but the drop reported for the neck fell from 3.7 to 0.4 mV."""
    whole, before = vdd_sys(tmp_path)
    less, after = vdd_sys(tmp_path, without=(6, 9, 13, 16, 21))
    assert whole == pytest.approx(13.2, abs=.05) and less > whole
    assert after["drop"] >= before["drop"] > 3.7 and after["rise"] >= before["rise"]
    for r, all_of_it in ((before, whole), (after, less)):
        assert r["drop"] <= all_of_it * 1.001
