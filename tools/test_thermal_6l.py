"""The thermal table of TABLES.md section 5 must follow from the model, and the cap in the model from the device tree."""
import json
import math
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
            row, = re.findall(rf"^\| {name}, SYS {sys_w:g} W \| (.*) \|$", text, re.M)
            for k, interface in enumerate((thermal.INTERFACE, thermal.INTERFACE_HIGH)):
                got = thermal.temperatures(thermal.CPU[name] + interface + sys_w, air)
                assert row.split(" | ")[2 * k + (air == 40)] == f"{got[0]:.0f} / {got[1]:.0f} C", (air, name, sys_w, interface)


def test_the_planned_load_and_the_sum_of_the_maxima_are_two_rows(monkeypatch):
    import five_volt
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 1c."):text.index("### 1d.")]
    parts = [float(w) for w in re.findall(r"^\| [^|]+ \| ([\d.]+) W \|", text[text.index("| Part of the 5.77 W"):], re.M)]
    assert len(parts) == 5 and sum(parts) == pytest.approx(5.77, abs=.02) and five_volt.BOARD_W == pytest.approx(5.77 / .8)
    assert "2.248 A at 4.845 V" in text and f"{five_volt.solve(4.845)['input_A']:.3f}" == "2.248"
    planned, each = parts[3:], (1.36, 1.5)          # DRAM through a converter, IO and +1V8 through linear regulators at 5 V
    watts = five_volt.BOARD_W + (each[0] - planned[0]) / .8 + each[1] - planned[1] / .8
    monkeypatch.setattr(five_volt, "BOARD_W", watts)
    assert f"{watts:.2f} W at +5V: " + ", ".join(f"{five_volt.solve(v)['input_A']:.2f} A at {v} V" for v in (4.845, 5.0, 5.1)) in text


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


def test_the_neck_table_names_what_is_over_the_limit_and_stays_open():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5e."):text.index("## 6. Antenna")]
    rows = re.findall(r"^\| ([DM]) \| (\S+)[^|]* \| [\d.]+ A \| [\d.]+ mV \| ([\d.]+) K \| ([\d.]+) K \| \S+ at \([\d., ]+\) \|$", text, re.M)
    assert len(rows) == 6 and all(float(r[2]) > 8 for r in rows)
    over = {(board, net) for board, net, rise, _ in rows if float(rise) > thermal.NECK_RISE}
    assert over == {("D", "+5V")}
    assert "**+5V on D is over the limit: 10.2 K**" in text and "**M passes with 0.3 K to spare at LX1**" in text
    for net, (amps, _) in necks.LOADS.items():
        name = net.removeprefix("+0V9_").replace("+1V35_VCC_DRAM", "+1V35")
        assert re.search(rf"^\| {re.escape(name)}[^|]* \| \**{amps:.4g}(\.0)? A\** \|", text, re.M), net
    assert "0.23 W/(m K)" in text and necks.FR4 == .23e-3 and "2.23e-8" in text and necks.LORENZ_COPPER == 2.23e-8
    assert "**OPEN until" in text and "not the release board" in text and f"{thermal.BOARD_TO_AIR['high']:.0f} C/W" in text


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


def test_the_first_ground_above_and_below_cools(monkeypatch):
    import types
    import shapely as sh
    names = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"]
    gaps = [(.0764, 3.91), (.6, 4.6), (.0918, 4.1), (.6, 4.6), (.0764, 3.91)]
    fills = {"In1.Cu": sh.box(0, 0, 10, 10), "In3.Cu": sh.box(0, 0, 20, 10)}
    monkeypatch.setattr(necks, "filled_planes", lambda root, net: fills)
    got = necks.ground(types.SimpleNamespace(stack=types.SimpleNamespace(copper=names, gaps=gaps)), root=[])
    near, far = got["F.Cu"]     # In3 only where In1 has a hole, through all the laminate between
    assert near[0] == pytest.approx(3010e-6, rel=.01) and near[2] == "In1.Cu" and near[1].area == 100
    assert far[0] == pytest.approx(necks.FR4 / .7682) and far[2] == "In3.Cu" and far[1].bounds == (10, 0, 20, 10)
    assert [(r[0], r[2]) for r in got["In4.Cu"]] == [(pytest.approx(383e-6, rel=.01), "In3.Cu")]
    assert [r[2] for r in got["In2.Cu"]] == ["In1.Cu", "In3.Cu"] and [r[2] for r in got["In1.Cu"]] == ["In3.Cu"]


def ground_strip(to_air, second=()):
    """A ground strip of 60 x 10 mm, with a rail of 2 x 10 mm over its left end that carries 1 A, and further rails without current at x."""
    import shapely as sh
    from rea_hardware.gates import dc_drop

    def sheet(layer, x, X, volts, pitch):
        mesh = dc_drop.Mesh()
        mesh.sheet(layer, sh.box(x, 0, X, 10), .0152, {"S.1": sh.box(x, .2, x + 1, .4), "L.1": sh.box(x, 9.6, x + 1, 9.8)}, pitch)      # small: a contact has one temperature
        mesh.solve({"S.1": -1., "L.1": 1.}, "S.1", 85., 20., diagnose_island=True)
        mesh.solution = mesh.solution * volts
        return mesh

    earth = necks.Ground(sheet("In3.Cu", 0, 60, 0, .5), to_air)
    fills = earth.sinks_of({"In3.Cu": sh.box(0, 0, 60, 10)})
    rails = {x: necks.Copper(sheet("In4.Cu", x, x + 2, x == 0, .25), {"In4.Cu": [(3e-3, fills["In3.Cu"], "In3.Cu")]}) for x in (0, *second)}
    return earth, rails, necks.Together(earth, rails)


def test_the_ground_warms_like_a_fin_heated_at_one_end():
    """k t w T'' = g T with the heat Q at x = 0: T = Q cosh(m (l - x)) / (k t w m sinh(m l)), less the mean Q / (g l). The heated end is 2 mm of the 60."""
    import numpy as np
    to_air = 100.
    earth, rails, both = ground_strip(to_air)
    base, rise = both.rise([0])
    watts, long, sheet = rails[0].heat().sum(), 60., necks.COPPER * .0152 * 10
    g = 1 / to_air / long
    m = math.sqrt(g / sheet)
    want = lambda x: watts * (math.cosh(m * (long - x)) / (sheet * m * math.sinh(m * long)) - to_air)  # noqa: E731
    (_, corners, index), = earth.mesh.elements
    for x in (10, 30, 50, 59):
        near = np.abs(corners[..., 0] - x) < .3
        assert base[index][near].mean() == pytest.approx(want(x), abs=.03 * want(3))
    each = np.zeros(earth.m)
    each[earth.group] = base
    assert each @ earth.size == pytest.approx(0, abs=1e-9)
    assert rise[0].max() > base.max() > .5 * want(0)


def test_a_rail_without_current_takes_the_temperature_of_the_ground_under_it():
    _, rails, both = ground_strip(100., second=(6, 50))
    rails[6].mesh.solution, rails[50].mesh.solution = (rails[x].mesh.solution * 0 for x in (6, 50))
    base, rise = both.rise([0, 6, 50])
    assert rise[0].max() > rise[6].max() > 0 > rise[50].max()
    assert rise[6].max() == pytest.approx(both.under(base, 6, [7., 5.]), rel=.05)


def test_the_cases_hold_every_full_load_and_the_switch_nodes():
    loads = necks.cases()
    top = lambda net: max(-min(rows[net].values()) for rows in loads.values())  # noqa: E731
    assert len(loads) == 21 and all(len(rows) == 22 for rows in loads.values())
    assert max(rows["ACC_5V"].get(p, 0) for rows in loads.values() for p in ("DP40.2",)) == .52
    for pin in ("J1.9", "DP40.1", "DP40.17"):
        assert max(rows["+3V3"].get(pin, 0) for rows in loads.values()) == necks.PINS_3V3_A
    assert "at most 0.17 A" in (ROOT / "README.md").read_text()
    assert top("Net-(U2-LX2)") == pytest.approx(1.65, abs=.02) and top("Net-(U3-LX)") > .7356 and top("Net-(U8-L1)") == pytest.approx(1.35, abs=.01)
    assert 2.299 < top("+5V") < 2.96     # over the lowest limit of U6, under its highest
    with pytest.raises(ValueError, match="no coil"):
        necks.switch_nodes({}, loads["all loads"])


def below_table_1a(loads):
    """Nets that no case loads as TABLES.md 1a does."""
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 1a."):text.index("### 1b.")]
    rows = {c[0]: c[1:] for c in (line.strip("| ").split(" | ") for line in text.splitlines() if line.startswith("| "))}
    amps = lambda cell: float(re.search(r"([\d.]+) (m?)A\b", cell)[1]) / (1e3 if re.search(r"([\d.]+) (m?)A\b", cell)[2] else 1)  # noqa: E731
    want = {"+0V9_VDD_CPU": amps(rows["VDD_CPU"][2]) * 1008 / 1512, "+0V9_VDD_SYS": amps(rows["VDD_SYS, GPU off"][1]), "+1V35_VCC_DRAM": amps(rows["DRAM rail"][2]),
            "+1V8": amps(rows["1.8 V rail"][2]), "+1V8_AVCC": amps(rows["AVCC regulator, new"][2]), "+3V3_VCC_IO": amps(rows["3.3 V IO rail"][2]),
            "+3V3": float(re.search(r"= ([\d.]+) A", rows["+3V3, on-board load"][2])[1]) - .005, "+5V1": .583, "ACC_5V": .52}
    assert (want["+0V9_VDD_SYS"], want["+1V35_VCC_DRAM"], want["+3V3_VCC_IO"], want["+1V8"]) == (1.5, 1., .2, .1)
    return {net for net, i in want.items() if max(-min(rows[net].values()) for rows in loads.values()) < i - 1e-9}


def test_no_load_of_critical_json_is_under_table_1a():
    """Found in review: SYS at 1.10 and DRAM at 0.70 A came from the ten-layer profile. For the voltage drops and for the heat."""
    base = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"][0]["currents_A"]
    limits = json.loads((ROOT / "rea/critical-baseline.json").read_text())
    ports = {"ACC_5V"}      # 0.52 A there is the case of j1_case.py
    assert below_table_1a({"": base}) == ports and not below_table_1a(necks.cases())
    assert all("TABLES.md 1a" in source for _, source in necks.LOADS.values())
    for net, old in (("+0V9_VDD_SYS", 1.1), ("+1V35_VCC_DRAM", .7), ("+3V3_VCC_IO", .06), ("+1V8", .046)):
        less = base | {net: {p: a * old / necks.LOADS[net][0] for p, a in base[net].items()}}
        assert below_table_1a({"": less}) == ports | {net}
        assert limits[f"dc_load.{net}"]["value"] == pytest.approx(2 * necks.LOADS[net][0])      # both ends, limits.py
        with pytest.raises(ValueError, match="less than LOADS"):
            necks.raised(less, base["+5V"])


def test_the_loads_arrive_at_the_coils_the_inputs_and_the_ground():
    loads = necks.cases()["all loads"]
    base = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"][0]["currents_A"]
    assert -loads["Net-(U2-LX1)"]["U2.18"] == pytest.approx(1.5, abs=.01) and -loads["Net-(U2-LX3)"]["U2.3"] == pytest.approx(1., abs=.02)
    assert {pin: loads["+5V"][pin] for pin in necks.INPUTS} == pytest.approx({"U2.17": .371, "U2.2": .34, "U2.20": .6375}, abs=.001)
    more = loads["+5V"]["U6.6"] - base["+5V"]["U6.6"]
    assert loads["GND"]["U2.21"] - base["GND"]["U2.21"] == pytest.approx(more) == base["GND"]["TYPEC1.A1B12"] - loads["GND"]["TYPEC1.A1B12"]


def test_the_pulses_of_a_converter_heat_only_the_way_to_its_capacitors():
    """20 mm of a 1 mm strip, two capacitors at 4 mm and 16 mm, the pin at 18 mm: the near one takes all of it, and the steady solution comes back."""
    import shapely as sh
    from rea_hardware.gates import dc_drop
    mesh = dc_drop.Mesh()
    spots = {"U6.6": .5, "C1.1": 4, "C2.1": 16, "U2.2": 18, "L.1": 19.5}
    mesh.sheet("In4.Cu", sh.box(0, 0, 20, 1), .0152, {k: sh.box(x - .05, 0, x + .05, 1) for k, x in spots.items()}, .1)
    rail = necks.Copper(mesh, everywhere(383e-6))
    mesh.solve({"U6.6": -1., "L.1": 1.}, "U6.6", 85., 20., diagnose_island=True)
    before, ties = rail.heat().sum(), list(mesh.ties)
    rail.pulse({"U2.2": (.5, ("C1.1", "C2.1"))})
    assert rail.heat().sum() - before == pytest.approx(.25 * necks.RHO * 1.9 / .0152, rel=1e-3) and mesh.ties == ties
    rail.pulse({})
    assert rail.heat().sum() == pytest.approx(before)


def test_the_pulsed_pins_and_their_capacitors_are_those_of_the_schematic():
    import make_critical
    from rea_hardware.gates.sourcing import parse_value
    design, rows = make_critical.Design(ROOT / f"hardware/{make_critical.STEM}.kicad_sch"), necks.cases()["all loads"]
    for pin, (net, coil, share, caps) in necks.PULSES.items():
        assert {design.net[p] for p in (pin, *caps)} == {net} and design.net[coil] in rows and 0 < share < 1
        assert all(parse_value(design.value[c.split(".")[0]], "F") > 9.9e-6 for c in caps), pin
    got = necks.pulses(rows, "+5V")
    assert set(got) == {"U2.17", "U2.20", "U2.2", "U3.4"} and got["U2.17"][0] == pytest.approx(1.654 * math.sqrt(.2198 * .7802), rel=.01)


def vdd_sys(tmp_path, without=()):
    """VDD_SYS of layout D, base_d17 (md5 19909486): all its copper and pads, nothing else of the board."""
    import gzip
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
    assert whole == pytest.approx(18.0, abs=.05) and less > whole and after >= before > .5


GAP = .6        # mm of laminate between the track and the ground


def track_over_ground(path, wide, amps, at=()):
    """A board of 40 x 24 mm: a track of 36 mm on F.Cu over a thick solid ground on In1.Cu, and pads for the currents of both. Returns its load case."""
    layers = '(0 "F.Cu" signal) (2 "In1.Cu" signal) (4 "B.Cu" signal) (25 "Edge.Cuts" user)'
    pad = '(footprint "x" (layer "F.Cu") (at {x} {y}) (property "Reference" "{ref}" (at 0 0) (layer "F.Cu")) (pad "1" {kind} (at 0 0) (size {size} {size}) {rest} (net {net} "{name}")))'
    smd, hole = 'smd rect', 'thru_hole circle'
    pads = [pad.format(x=x, y=12, ref=ref, kind=smd, size=wide, rest='(layers "F.Cu")', net=1, name="RAIL") for ref, x in (("S1", 2), ("L1", 38))]
    pads += [pad.format(x=x, y=2, ref=ref, kind=hole, size=.8, rest='(drill 0.4) (layers "*.Cu")', net=2, name="GND") for ref, x in (("S2", 2), ("L2", 38))]
    lines = "".join(f'(gr_line (start {a} {b}) (end {c} {d}) (stroke (width 0.05) (type solid)) (layer "Edge.Cuts"))'
                    for a, b, c, d in ((0, 0, 40, 0), (40, 0, 40, 24), (40, 24, 0, 24), (0, 24, 0, 0)))
    corners = "(pts (xy 0.5 0.5) (xy 39.5 0.5) (xy 39.5 23.5) (xy 0.5 23.5))"
    stack = "".join(f'(layer "{n}" (type "copper") (thickness {t})){d}' for n, t, d in (
        ("F.Cu", .001, f'(layer "d1" (type "core") (thickness {GAP}) (epsilon_r 4.5))'), ("In1.Cu", .3, '(layer "d2" (type "core") (thickness 0.6) (epsilon_r 4.5))'), ("B.Cu", .035, "")))
    path.write_text(f'''(kicad_pcb (version 20240108) (generator "pcbnew") (general (thickness 1.6)) (layers {layers}) (setup (stackup {stack}))
(net 0 "") (net 1 "RAIL") (net 2 "GND") {"".join(pads)} {lines}
(segment (start 2 12) (end 38 12) (width {wide}) (layer "F.Cu") (net 1))
(zone (net 2) (net_name "GND") (layer "In1.Cu") (hatch edge 0.5) (connect_pads yes (clearance 0.2)) (min_thickness 0.2) (fill yes) (polygon {corners})
(filled_polygon (layer "In1.Cu") {corners})))''')
    path.with_suffix(".kicad_pro").write_text("{}")
    return {"one": {"RAIL": {"S1.1": -amps, "L1.1": amps}, "GND": {"L2.1": -amps, "S2.1": amps}}}


def exact_strip(wide, gap):
    """W/(m K) per W/(m K) of the laminate from a thin strip into an endless ground, nothing leaving upwards: half of a stripline, 2 K(k) / K'(k) with k = tanh(pi w / 4 h)."""
    from scipy.special import ellipk
    k = math.tanh(math.pi * wide / 4 / gap) ** 2
    return 2 * ellipk(k) / ellipk(1 - k)


def test_a_track_far_from_its_ground_has_the_exact_temperature(tmp_path, capsys):
    """Straight down only, the laminate would pass 0.33 instead of 1.15, and the track would fail with 3.5 times its rise."""
    wide, rise, thin = .2, 8., .001
    amps = (rise * exact_strip(wide, GAP) * necks.FR4 * wide * thin / necks.RHO) ** .5
    loads = track_over_ground(tmp_path / "track.kicad_pcb", wide, amps)
    failed = necks.main(tmp_path / "track.kicad_pcb", [], loads)
    text = capsys.readouterr().out
    got = float(re.search(r"^\| RAIL \|.*? ([\d.]+) K \|", text, re.M).group(1))
    assert not failed and got == pytest.approx(rise, rel=.12), text


@pytest.mark.parametrize("mils, amps", [(20, 2.), (100, 7.)])
def test_a_track_alone_in_still_air_follows_the_published_fit(mils, amps):
    """Brooks and Adam, Signal Integrity Journal, 8 October 2019, eq. 1, their fit to the external tracks of IPC-2152: 215.3 I^2 w^-1.15 t^-1, in mil and K.
    Board of 63 mil, 10.5 W/(m2 K) and 0.4 to 0.7 W/(m K) are theirs. Assumed: 76 mm of board across the track, 0.5 W/(m K), air at 20 C."""
    import numpy as np
    import block
    wide, thick = mils * .0254, 1.3 * .0254
    want = 215.3 * amps ** 2 * mils ** -1.15 / 1.3
    ys = np.concatenate([np.linspace(-38, -wide / 2, 76), np.linspace(-wide / 2, wide / 2, 13)[1:], np.linspace(wide / 2, 38, 76)[1:]])
    inside = np.ones((len(ys) - 1, 40), bool)
    track = inside & (abs((ys[1:] + ys[:-1]) / 2) < wide / 2)[:, None]
    whole = block.Block(np.arange(41.), ys, [track, ~inside], [thick, .001], [1.6], 10.5e-6, inside, laminate=.5e-3)
    rho = 1.68e-5 * (1 + .0039 * want)
    got = whole.rise([np.where(track, amps ** 2 * rho / (wide ** 2 * thick) * whole.area, 0), inside * 0.])[0]
    assert np.nanmax(got) == pytest.approx(want, rel=.1)


def test_two_heated_nets_above_each_other_are_not_read_too_low(tmp_path, capsys, monkeypatch):
    """Where the mesh reads low: it sends the heat of each net straight to the ground, past the copper of other nets. Wide copper on F.Cu and In1.Cu, the
    ground on B.Cu, the lower net with twice the heat q of the upper one: the lower laminate carries the heat of both, 3 q, and the mesh gives it 2 q. The mesh passed this board
    with 8.4 K. Half of all heat leaves evenly through the upper face, p per mm2, and does not pass the laminate: (q - p) + (3 q - p) laminates. No net is
    over LOOK here, so the hottest one alone must bring in the block."""
    path, wide, rise, thin = tmp_path / "stacked.kicad_pcb", 14., 12., .001
    amps = (rise / 4 * necks.FR4 / GAP * wide ** 2 * thin / necks.RHO) ** .5
    track_over_ground(path, wide, amps)
    text = path.read_text()
    text = text.replace('(layer "In1.Cu") (hatch', '(layer "B.Cu") (hatch').replace('(filled_polygon (layer "In1.Cu")', '(filled_polygon (layer "B.Cu")')
    text = text.replace('(type "copper") (thickness 0.3)', '(type "copper") (thickness 0.001)').replace('(type "copper") (thickness 0.035)', '(type "copper") (thickness 0.3)')
    second = [f'(footprint "{n}" (layer "F.Cu") (at {x} 12) (property "Reference" "{n}" (at 0 0) (layer "F.Cu")) (pad "1" smd rect (at 0 0) (size {wide} {wide}) (layers "In1.Cu") (net 3 "LOWER")))'
              for n, x in (("S3", 8), ("L3", 32))]
    first = text.replace("(at 2 12)", "(at 8 12)").replace("(at 38 12)", "(at 32 12)").replace("(start 2 12) (end 38 12)", "(start 8 12) (end 32 12)")
    segment = f'(segment (start 8 12) (end 32 12) (width {wide}) (layer "In1.Cu") (net 3))'
    path.write_text(first.replace('(net 2 "GND") (foot', f'(net 2 "GND") (net 3 "LOWER") {"".join(second)} {segment} (foot', 1))
    loads = {"one": {"RAIL": {"S1.1": -amps, "L1.1": amps}, "LOWER": {"S3.1": -2 ** .5 * amps, "L3.1": 2 ** .5 * amps}, "GND": {"L2.1": -(1 + 2 ** .5) * amps, "S2.1": (1 + 2 ** .5) * amps}}}
    monkeypatch.setattr(necks, "LOOK", 100.)     # the block must judge even when nothing is high on the mesh
    failed = necks.main(path, [], loads)
    out = capsys.readouterr().out
    k, ground = map(float, re.search(r"^\| RAIL \|.*? ([\d.]+) K \| ([\d.]+) K \|", out, re.M).groups())
    every = sum(map(float, re.findall(r" (\d+) mW \|$", out, re.M))) / 1e3
    q, p = (amps / wide) ** 2 * necks.RHO / thin, every / 2 / (40 * 24)
    assert failed and "FAIL RAIL" in out and k == pytest.approx((4 * q - 2 * p) * GAP / necks.FR4 + ground, rel=.12), out


def test_every_load_case_is_judged_in_the_block(tmp_path, capsys):
    """Found in review: one net with a narrow and a wide track, each loaded in a case of its own. The mesh has the narrow one hotter, 13.5 to 12.7 K. In truth
    it has about 4 K and the wide one over 10 K, so a block of the worst case of the mesh alone passes the board."""
    path, thin = tmp_path / "cases.kicad_pcb", .001
    amps = lambda rise, wide: (rise * necks.FR4 / GAP * wide ** 2 * thin / necks.RHO) ** .5  # noqa: E731
    narrow, wide = amps(13.5, .2), amps(12.3, 4.)
    track_over_ground(path, .2, narrow)
    lands = "".join(f'(footprint "x" (layer "F.Cu") (at {x} 7) (property "Reference" "{ref}" (at 0 0) (layer "F.Cu")) (pad "1" smd rect (at 0 0) (size 3.8 3.8) (layers "F.Cu") (net 1 "RAIL")))'
                    for ref, x in (("S3", 3), ("L3", 37)))
    tracks = '(segment (start 2 7) (end 38 7) (width 4) (layer "F.Cu") (net 1)) (segment (start 2 7) (end 2 12) (width 0.2) (layer "F.Cu") (net 1))'
    path.write_text(path.read_text().replace("(zone ", f"{lands} {tracks} (zone ", 1))
    case = lambda a, i: {"RAIL": {f"S{a}.1": -i, f"L{a}.1": i}, "GND": {"L2.1": -i, "S2.1": i}}  # noqa: E731
    failed = necks.main(path, [], {"narrow": case(1, narrow), "wide": case(3, wide)})
    out = capsys.readouterr().out
    assert failed and re.search(r"^\| RAIL \| wide \|", out, re.M), out
