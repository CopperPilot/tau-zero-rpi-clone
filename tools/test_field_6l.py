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
    f = Fixed(grid, {"U1": ("F", [(i, 1 / grid.size) for i in range(grid.size)], (-1, -1, -1, -1))}, THIN, package={"U1": (.01, None)})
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


def test_the_heat_of_everything_in_use_is_that_of_the_tables():
    """What the 5.77 W of 1c and the converters turn into heat on the board: all but the USB device."""
    watts = field.loads(thermal.CPU["1008 MHz, speed grade 4"], thermal.SYS_GUIDE)
    load = 5.77 / .8 + .561 * 5.09 / .9
    assert sum(watts.values()) == pytest.approx(load - .561 * 5.09, abs=.5)
    assert {r for r in watts if r != "copper"} <= field.PACKAGE.keys()


def test_the_result_in_the_tables_is_marked_and_is_no_pass():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5d."):text.index("### 5e.")]
    assert "**Calculated, not measured.**" in text and "not the release board" in text and "tools/rescope/field.py" in text
    rows = re.findall(r"^\| ([^|]+), (25|40) C air \|", text, re.M)
    assert {r[0] for r in rows} == {n.split(",")[0] + ("" if n.count(",") < 2 else "," + ",".join(n.split(",")[1:])) for n in field.scenes(0)}
    for ref, (board, case) in field.PACKAGE.items():
        if ref in ("U1", "U2", "U8", "UW1"):
            assert f"{ref} {board:g} / {case:g}" in text, ref
    heat = (ROOT / "README.md").read_text()
    heat = heat[heat.index("### Heat"):heat.index("## J1, 24-contact")]
    assert "**Do not run CPU, GPU and memory at full load without a pause unless the board has a heatsink and a fan.**" in heat
    assert "everything in use at once" in heat and "not the final board" in heat and "still to come" not in heat
    # README repeats the rows at 480 MHz in 25 C air, lowest to highest of the two layouts
    cells = [[c.strip() for c in l.split("|")[1:-1]] for l in text.splitlines() if l.startswith("| Everything in use, 480 MHz") and "25 C air" in l]
    assert len(cells) == 4
    for title, column in (("SoC", 3), ("Memory", 4), ("Power chip", 5), ("Radio", 7)):
        for sys_w, shown in zip(("0", "1.5"), re.search(rf"^\| {title} \| (.*?) \| (.*?) \|", heat, re.M).groups()):
            values = sorted(int(c[column].split()[0].strip("*")) for c in cells if f"SYS {sys_w} W" in c[0])
            assert shown == f"{values[0]} to {values[1]} °C", (title, sys_w)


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
