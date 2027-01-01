"""tools/rescope/field.py against closed solutions, the JEDEC figure of the H616 and the lumped model of TABLES.md section 5."""
import math
from pathlib import Path
import re
import sys

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/rescope"))
import field
import cooling
import five_volt
import heat_list
import thermal

GAPS, THICK = [.0764, .6, .0918, .6, .0764], [.035, .0152, .0152, .0152, .0152, .035]
MIDDLE = field.CORNERS["middle"]
THIN = MIDDLE | {"through": 1.}         # no drop from face to face, as the closed solutions have it


def plain(wide, high, share=(1.,) * 6, gaps=GAPS, thick=THICK, cell=.5, barrels=()):
    shape = round(high / field.PIXEL), round(wide / field.PIXEL)
    return field.Board([np.full(shape, float(s)) for s in share], gaps, thick, np.ones(shape, bool), cell, barrels)


class Fixed(field.Field):
    """The same film everywhere, W/(mm2 K), whatever the temperature."""
    h = 1e-5

    def film(self, t, air):
        out = np.zeros(self.n)
        for start in (0, self.cells - self.grid.size):
            out[start:start + self.grid.size] = self.h * self.grid.cell ** 2
        return out


def test_an_even_board_has_the_temperature_of_its_film():
    grid = plain(65, 30)
    t = field.Field(grid, {}, THIN).steady({"copper": 3.}, 25)
    mean, top = field.Field(grid, {}, MIDDLE).board(t)
    length = 65 * 30 / 190
    away = 1950 * (mean - 25) * (field.convection(mean - 25, 25, length, "up") + field.convection(mean - 25, 25, length, "down")
                                 + 2 * field.radiation(mean, 25, .9))
    assert away == pytest.approx(3., rel=.005) and top - mean < .5


def test_a_strip_heated_at_one_end_is_the_fin_of_the_textbook(monkeypatch):
    grid = plain(60, 2)
    ends = [(i * grid.nx, 1 / grid.ny) for i in range(grid.ny)]
    monkeypatch.setattr(Fixed, "h", 2e-4)
    t = Fixed(grid, {"R1": ("F", ends, (0, 0, .5, 2))}, THIN).steady({"R1": .1}, 25)[:grid.size].reshape(grid.ny, grid.nx)[0] - 25
    sheet = sum(field.COPPER * c for c in THICK) + sum(GAPS) * THIN["through"]        # W/K of a square
    m = math.sqrt(2 * Fixed.h / sheet)
    x = grid.cell * np.arange(grid.nx)                 # the heat enters in the middle of the first cell
    long = 60 - grid.cell / 2
    exact = .1 / (sheet * 2 * m) * np.cosh(m * (long - x)) / math.sinh(m * long)
    assert t[4:] == pytest.approx(exact[4:], rel=.01) and exact[0] > 1.4 * exact[-1]


def test_warming_up_follows_the_exponential():
    grid = plain(20, 20)
    f = Fixed(grid, {"U1": ("F", [(i, 1 / grid.size) for i in range(grid.size)], (0, 0, 20, 20))}, THIN, package={"U1": (.01, None)})
    mass = f.mass(connectors=1.).sum()
    loss = 2 * 400 * Fixed.h
    end = f.of(f.steady({"U1": .5}, 25), "U1") - 25
    assert end == pytest.approx(.5 / loss, rel=.01)
    wait = f.until(np.full(f.n, 25.), {"U1": .5}, 25, limit=25 + end / 2, connectors=1.)
    assert wait == pytest.approx(mass / loss * math.log(2), rel=.05)
    assert f.until(np.full(f.n, 25.), {"U1": .5}, 25, limit=26 + end) is None


def test_copper_that_is_cut_carries_less_than_its_share():
    """Half of each cell is copper. Stripes along the heat carry half; stripes across it are cut, whatever the bound."""
    shape, half = (40, 40), .5 * field.COPPER * .035
    along, across = np.zeros(shape), np.zeros(shape)
    along[(np.arange(40) // 5) % 2 == 0] = 1
    across[:, (np.arange(40) // 5) % 2 == 0] = 1
    for image, value in ((along, half), (across, None)):
        a, b, g = field.Board([image], [], [.035], np.ones(shape, bool), .5).links(0, 1e-9)
        x = g[b - a == 1]
        assert x == pytest.approx(value, rel=.01) if value else x.max() < half / 1000
    checks = (np.indices(shape) // 3).sum(0) % 2
    board = field.Board([checks.astype(float)], [], [.035], np.ones(shape, bool), .5)
    assert (board.links(1, 1e-9)[2] >= board.links(0, 1e-9)[2] * (1 - 1e-9)).all()


def test_barrels_join_the_faces():
    cold = []
    for barrels in ((), [(x, y, .3, 0, 5) for x in np.arange(1, 10, .5) for y in np.arange(1, 10, .5)]):
        grid = plain(10, 10, barrels=barrels)
        t = Fixed(grid, {"R1": ("F", [(i, 1 / grid.size) for i in range(grid.size)], (0, 0, 10, 10))}, MIDDLE).steady({"R1": 1.}, 25)
        cold.append(t[:grid.size].mean() - t[-grid.size:].mean())
    slab, face = sum(GAPS) / (100 * MIDDLE["through"]), 1 / (100 * Fixed.h)
    assert cold[0] == pytest.approx(slab * face / (slab + 2 * face), rel=.01) and cold[1] < cold[0] / 10


def test_the_h616_on_the_board_of_jedec_comes_near_its_data_sheet():
    """27.26 C/W to the air on four layers (H p57). JESD51-7: 114.3 x 101.6 mm, 0.07 mm outside, 0.035 mm planes. 20 % of traces outside: assumed."""
    grid = plain(115, 102, (.2, 1., 1., .2), [.3, .9, .3], [.07, .035, .035, .07], cell=1.)
    cells = {(i, j) for i in range(44, 58) for j in range(50, 64)}
    pads = [(i * grid.nx + j, 1 / len(cells)) for i, j in cells]
    vias = [(j + .5, i + .5, .3, 0, 3) for i in range(48, 54) for j in range(54, 60)]
    grid.barrels = vias
    f = field.Field(grid, {"U1": ("F", pads, (50, 44, 64, 58))}, MIDDLE)
    got = (f.of(f.steady({"U1": 1.}, 25), "U1") - 25)
    assert 22 < got < 33, got


@pytest.fixture(scope="module")
def board():
    path, = (ROOT / "hardware").glob("*.kicad_pcb")
    return field.read(path, 1.)


def test_the_real_board_lies_in_the_range_of_the_lumped_model(board):
    grid, bodies = board
    assert grid.area == pytest.approx(65 * 30, rel=.05) and all(.05 < i.mean() < .98 for i in grid.images)
    watts = field.like_n1(1.68)
    assert sum(watts.values()) == pytest.approx(1.68) and sum(field.like_n1(2.21).values()) == pytest.approx(2.21)
    f = field.Field(grid, bodies, MIDDLE)
    t = f.steady(watts, 25)
    mean, _ = f.board(t)
    low, high = thermal.BOARD_TO_AIR["low"], thermal.BOARD_TO_AIR["high"]
    assert low < (mean - 25) / 1.68 < high
    # N1 settled at 80 C in 24.4 C of air: the model may be too warm, not much too cool
    assert 75 < f.of(t, "U1") < 105
    hot, cool = (field.Field(grid, bodies, field.CORNERS[c]).steady(watts, 25) for c in ("high", "low"))
    assert f.of(cool, "U1") < f.of(t, "U1") < f.of(hot, "U1")
    sink = field.Field(grid, bodies, MIDDLE, sink=24.)
    shut = field.Field(grid, bodies, MIDDLE, case=True)
    assert sink.of(sink.steady(watts, 25), "U1") < f.of(t, "U1") - 10 and shut.of(shut.steady(watts, 25), "U1") > f.of(t, "U1") + 5
    idle = f.steady(field.IDLE, 25)
    assert sum(field.IDLE.values()) == pytest.approx(.97) and 5 < f.until(idle, watts, 25) < 3600 and f.until(t, watts, 25) == 0


@pytest.mark.parametrize("sys_w", [0, thermal.SYS_GUIDE])
@pytest.mark.parametrize("speed", thermal.CPU)
def test_the_heat_of_everything_in_use_is_what_goes_in_and_does_not_leave(speed, sys_w):
    """Energy balance at the plug. Until 30 Dec the table was 0.35 W low and a tolerance of 0.5 W hid it: the flash and the small loads of +3V3
    were missing, and U3 counted at 85 % left a part of the loss of the planned 80 % to nobody."""
    watts = field.loads(thermal.CPU[speed], sys_w)
    board = five_volt.BOARD_W - (thermal.CPU["1008 MHz, speed grade 4"] - thermal.CPU[speed] + thermal.SYS_GUIDE - sys_w) / .8
    row, out = five_volt.solve(4.845, board=board), five_volt.output()[1]
    leaves = (five_volt.PORT_A + five_volt.HDMI_A) * out - five_volt.PORT_A ** 2 * five_volt.SWITCH_OHM
    assert sum(watts.values()) == pytest.approx(4.845 * row["input_A"] - leaves, abs=.02)
    assert watts["U6"] == pytest.approx(row["input_A"] ** 2 * five_volt.EFUSE_OHM, abs=.001)
    assert {r for r in watts if r != "copper"} <= field.PACKAGE.keys() and min(watts.values()) > 0


def test_the_heat_at_the_planned_peak():
    watts = field.loads(thermal.CPU["1008 MHz, speed grade 4"], thermal.SYS_GUIDE)
    assert sum(watts.values()) == pytest.approx(8.08, abs=.02)          # 10.89 W in, 2.82 W to TYPEC2 and HDMI
    assert watts["U3"] / (five_volt.BOARD_3V3_A * five_volt.BUCK_NOMINAL_V) == pytest.approx(1 / .85 - 1)     # what BRINGUP 11.11 accepts


def test_the_result_in_the_tables_is_marked_and_is_no_pass():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5d."):text.index("### 5e.")]
    assert "**Calculated, not measured.**" in text and "release board h15f" in text and "tools/rescope/field.py" in text
    cells = [[c.strip().replace("**", "") for c in l.split("|")[1:-1]] for l in text.splitlines() if re.search(r"\| \d\.\d\d W \| (25|40) C \|", l)]
    assert sorted((c[0], c[2]) for c in cells) == sorted((n, f"{air} C") for n in field.scenes(0) for air in (25, 40))
    assert {c[0]: c[1] for c in cells} == {n: f"{sum(w.values()):.2f} W" for n, w in field.scenes(thermal.INTERFACE).items()}
    for ref, (board, case) in field.PACKAGE.items():
        if ref in ("U1", "U2", "U8", "UW1"):
            assert f"{ref} {board:g} / {case:g}" in text, ref
    heat = (ROOT / "README.md").read_text()
    heat = heat[heat.index("### Heat"):heat.index("## J1, 24-contact")]
    assert "**Do not run CPU, GPU and memory at full load without a pause, also not with a heatsink and a fan.**" in heat
    assert "everything in use at once" in heat and "release board h15f" in heat and "h14" not in heat and "still to come" not in heat
    # README repeats the rows at 480 MHz in 25 C air, with their range
    rows = {c[0]: c for c in cells if c[2] == "25 C"}
    for title, column in (("SoC", 3), ("Memory", 4), ("Power chip", 5), ("5 V converter", 7), ("Radio", 8)):
        for sys_w, shown in zip(("0", "1.5"), re.search(rf"^\| {title} \| (.*?) \| (.*?) \|", heat, re.M).groups()):
            assert shown.replace(" °C", "") == rows[f"Everything in use, 480 MHz, SYS {sys_w} W"][column], (title, sys_w)


def test_a_fan_takes_more_heat_than_still_air():
    """0.664 Re^1/2 Pr^1/3 for 2 m/s along 65 mm at 55 C: 21.5 W/(m2 K), natural convection gives 5 to 11."""
    assert field.wind(2., 25, 65) * 1e6 == pytest.approx(21.5, abs=.2) and field.wind(2., 25, 65) > field.convection(60, 25, 10, "up")


@pytest.mark.parametrize("cell", [.5, 1.])
@pytest.mark.parametrize("shift", [0., .3, .6])
def test_a_part_smaller_than_a_cell_keeps_its_top(cell, shift):
    """U4 is 1.0 x 0.6 mm. On the rehearsal board no centre of a 1 mm cell lay under it: top area 0, division by zero."""
    grid = plain(20, 20, cell=cell)
    box = 8.02 + shift, 8.02 + shift, 9.03 + shift, 8.63 + shift
    f = field.Field(grid, {"U4": ("F", [(grid.at(8.5 + shift, 8.3 + shift), 1.)], box, )}, MIDDLE)
    assert f.top["U4"][0] == pytest.approx(1.01 * .61)
    assert f.open["F"].sum() == pytest.approx(400 - 1.01 * .61) and f.open["B"].sum() == pytest.approx(400)
    assert np.isfinite(f.steady({"U4": .1}, 25)[f.live]).all()


def test_a_part_that_is_not_over_the_board_is_an_error():
    grid = plain(20, 20)
    with pytest.raises(ValueError, match="U4 does not lie on the board"):
        field.Field(grid, {"U4": ("F", [(grid.at(20, 20), 1.)], (20.5, 20.5, 21.5, 21.))}, MIDDLE)


class Even:
    """U1 is ``air`` + 20 C/W times what it takes."""
    def steady(self, watts, air):
        return air + 20 * watts["U1"]

    def of(self, t, ref):
        return t


def test_the_slowdown_stops_at_70_c_or_at_480_mhz():
    low = thermal.CPU["480 MHz"] / thermal.CPU["1008 MHz, speed grade 4"]
    assert field.slowed(1.68, 1) == pytest.approx(field.like_n1(1.68)) and field.slowed(1.68, 0)["U1"] == field.IDLE["U1"]
    assert field.settled(Even(), 1.68, 25) == (pytest.approx(48.8), 1.)                         # never gets to 70 C
    t, speed = field.settled(Even(), 1.68, 50)
    assert t == pytest.approx(field.SLOW, abs=.1) and low < speed < 1
    t, speed = field.settled(Even(), 1.68, 60)
    assert t > field.SLOW and speed == low


def test_the_x5r_table_is_sorted_and_readme_repeats_it():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("#### X5R capacitors against 85 C"):text.index("### 5e.")]
    for said in ("**Calculated, not measured.**", "Release board h15f", "not below 480 MHz", "own heating", "--lands"):
        assert said in text, said
    rows = [[c.strip() for c in l.split("|")[1:-1]] for l in text.splitlines() if re.match(r"\| C[A-Z]?\d+ \|", l)]
    pair = lambda c: [tuple(int(x) for x in re.findall(r"\d+", part)) for part in c.split(" / ")]
    warm = [pair(r[2])[1] for r in rows]                # radio and HDMI, slowed, 40 C air: middle, hot end
    assert len({r[0] for r in rows}) == len(rows) and [w[0] for w in warm] == sorted((w[0] for w in warm), reverse=True)
    for r, w in zip(rows, warm):
        over = [int(x) for x in re.findall(r"[+-]\d+", r[3])]
        assert all(abs(o - (v - 85)) <= 1 for o, v in zip(over, w)), r
    heat = (ROOT / "README.md").read_text()
    line, = [l for l in heat.splitlines() if l.startswith("| Everything in use, slowed down to 480 MHz, 25 °C air: the X5R")]
    shown = [int(x) for x in re.findall(r"(\d+) to (\d+) °C", line)[0] + re.findall(r"(\d+) to (\d+) °C", line)[1]]
    calm, busy = ([pair(r[k])[0][0] for r in rows] for k in (6, 7))
    assert shown == [min(calm), max(calm), min(busy), max(busy)] and min(calm) > 85
    assert "a short circuit is not excluded" in line and f"all {len(rows)}" in line


def section_5d():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    return text[text.index("### 5d."):text.index("### 5e.")]


def test_readme_names_every_condition_that_is_calculated_above_a_limit():
    """Owner, 28 Dec, point 3: such a condition is accepted only when README lists it. The tables of 5d are what field.py prints."""
    assert heat_list.problems((ROOT / "README.md").read_text(), section_5d(), section_5d()) == []


def test_the_list_finds_what_is_missing():
    readme, text = (ROOT / "README.md").read_text(), section_5d()
    rows = [l for l in text.splitlines() if re.search(r"\| \d\.\d\d W \| (25|40) C \|", l)]
    assert heat_list.over_map(text)[1] == {(n, a) for n in field.scenes(0) for a in (25, 40)}
    assert heat_list.problems(readme, text.replace(rows[-1], ""), text) == ["no row: Everything in use, 480 MHz, SYS 1.5 W, 40 C air"]
    assert heat_list.problems(readme, text, "") == ["no capacitor in the rows of --lands"]
    assert heat_list.problems(readme, "md5 11111111\n" + text, "md5 11111111\n" + text, "11111111") == []
    assert len(heat_list.problems(readme, text, text, "11111111")) == 2
    # another part gets too hot, or README loses a line
    cool = rows[0].split("|")
    cool[8] = " 126 (120 to 130) "
    assert heat_list.problems(readme, text.replace(rows[0], "|".join(cool)), text) == ["README does not name: Four busy cores, 25 C air: 5 V converter"]
    line, = [l for l in readme.splitlines() if l.startswith(f"| {heat_list.CORES} | 40 °C |")]
    assert heat_list.problems(readme.replace(line + "\n", ""), text, text) == [f"README does not name: Four busy cores, 40 C air: {p}" for p in ("SoC", "capacitors")]


def test_the_advice_on_heatsinks_follows_from_the_calculation():
    """The review found "unless the board has a heatsink and a fan" in README while a capacitor was at 110 C with both."""
    rows = [[c.strip() for c in l.split("|")[1:-1]] for l in section_5d().splitlines() if re.search(r"\| \d+ C/W \| (none|\d m/s) \| (25|40) C \|", l)]
    over = {(r[0], r[1], r[3]): [int(re.search(r"\((\d+)\)", c)[1]) > x for c, x in zip(r[4:], (105, 125, 85))] for r in rows}
    assert len(over) == 8
    for (name, sink, _), hot in over.items():
        if "Everything" in name:
            assert hot[2], name             # avoid it, also with a heatsink and a fan
        elif sink == "24 C/W":
            assert not any(hot), name       # enough for the busy cores
    assert any(any(h) for (n, sink, _), h in over.items() if sink == "126 C/W")     # the small one is not, so README names the size
    table = (ROOT / "README.md").read_text().split(heat_list.TITLE)[1].split("**The figures behind it**")[0]
    assert "**Avoid it, also with a heatsink and a fan.**" in table and "unless" not in table
    assert all("heatsink of 24 °C/W or better" in l for l in table.splitlines() if l.startswith("| Four busy cores") and "| 40 °C |" in l)


def small():
    grid = plain(30, 20)
    block = lambda x, y: ("F", [(grid.at(x + i * .5, y + j * .5), 1 / 16) for i in range(4) for j in range(4)], (x, y, x + 2, y + 2))
    return grid, {r: block(x, y) for r, (x, y) in {"U1": (6, 8), "U2": (11, 8), "UD1": (20, 8), "UW1": (24, 14), "U3": (24, 3)}.items()}


def test_a_shared_heatsink_carries_the_heat_that_the_parts_give_it():
    grid, bodies = small()
    f, watts = cooling.Shared(grid, bodies, MIDDLE), {"U1": 1., "U2": .5, "UD1": .1}
    t = f.shared(watts, 25)
    gives = {r: f.way(r) for r in cooling.PADS}
    # both parts to a plate at one temperature, the plate to the air
    plate = sum(g * (f.of(t, r) - 25) for r, g in gives.items()) / (sum(gives.values()) + 1 / cooling.SINK)
    assert plate > 0 and sum(g * (f.of(t, r) - 25 - plate) for r, g in gives.items()) == pytest.approx(plate / cooling.SINK, abs=.005)
    own = f.steady({r: w + gives.get(r, 0) * plate for r, w in watts.items()}, 25)
    assert f.of(own, "U1") == pytest.approx(f.of(t, "U1"), abs=.1)
    assert f.of(t, "U1") < field.Field(grid, bodies, MIDDLE).of(field.Field(grid, bodies, MIDDLE).steady(watts, 25), "U1")


def test_the_air_temperature_found_gives_the_limit():
    grid, bodies = small()
    f = field.Field(grid, bodies, MIDDLE)
    air = cooling.reaches(f, {"U1": .8}, 70)
    assert f.of(f.steady({"U1": .8}, air), "U1") == pytest.approx(70, abs=.06)


def test_a_better_converter_is_cooler():
    grid, bodies = small()
    f_in = {k: v for k, v in bodies.items()} | {r: bodies["UD1"] for r in ("U4", "U6", "U8", "TF1")}
    rows = cooling.converter(grid, f_in)
    assert [r[:2] for r in rows] == [(45., .85), (45., .94), (130., .85), (130., .94)]
    assert all(a < b for *_, a, b in rows) and rows[1][2] < rows[0][2] < rows[2][2]
