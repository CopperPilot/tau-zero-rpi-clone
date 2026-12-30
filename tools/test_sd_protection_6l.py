"""Both ends of the card data nets and their two-plane return must be present."""
import json
from pathlib import Path

import pytest

from rescope import guide_space, limits
from rescope.frame import layer
from rescope.sd_protection import measure

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
DATA = [("U1.J3", "RS10.2", "RS10.1", "TF1.7"), ("U1.J2", "RS11.2", "RS11.1", "TF1.8"), ("U1.L3", "RS12.2", "RS12.1", "TF1.1"), ("U1.L2", "RS13.2", "RS13.1", "TF1.2")]


def nearer_the_card(contact_mm, to_resistor_mm, to_soc_mm):
    """The clamp has to sit nearer to the contact than to the SoC it protects. The series resistor of 30 Dec lies on the way there and is not what is protected."""
    return contact_mm < to_resistor_mm + to_soc_mm


def test_the_clamp_is_judged_against_the_soc_behind_the_resistor():
    assert nearer_the_card(3.87, 1.28, 30.) and not nearer_the_card(3.87, 1.28, 2.) and not nearer_the_card(5., 2., 3.)


def test_sd_protection_leads_and_return():
    from rea_hardware import route_paths

    result = measure(BOARD)
    assert result.status == "PASS", result.findings
    cfg = result.metrics["profile"]
    assert cfg["ground_net"] == "GND" and set(cfg["planes"]) == {layer("In1.Cu"), layer("In3.Cu")}
    assert cfg["max_contact_transitions"] == 1
    assert cfg["max_contact_mm"] <= 8 and cfg["max_return_mm"] <= .25
    ways = [path[:2] for path in DATA]                # the ball of U1 to the far pad of its resistor
    behind = {f"TF_D{i}": row["board_mm"] for i, row in enumerate(route_paths.measure(BOARD, ways, reference_path=ways[0], max_skew_ps=1e4, max_mm={ways[0]: 1e3})["paths"])}
    assert result.metrics["clamps"].keys() == behind.keys()
    for net, row in result.metrics["clamps"].items():
        assert row["return_mm"] == 0
        assert len(row["contact_transitions"]) == 1
        assert nearer_the_card(row["contact_mm"], row["load_mm"], behind[net]), (net, row, behind[net])


def test_sd_protection_requires_exact_assignment(tmp_path):
    cfg = json.loads((ROOT / "rea/clamps-sd-6l.json").read_text())
    cfg["branches"]["TF_D1"]["load"] = "RS10.1"
    (tmp_path / "rea").mkdir()
    (tmp_path / "rea/clamps-sd-6l.json").write_text(json.dumps(cfg))
    with pytest.raises(ValueError):
        measure(BOARD, tmp_path)


def test_sd_board_flight_includes_both_clock_legs_and_all_card_data():
    """Project limits, 120 ps to the clock and STORAGE_MM of clock, 35 mm until 29 Dec (draft C3 of BRANCHES.md). These omit the card, drivers and series R delay."""
    from rea_hardware import route_paths
    from rescope.control_paths import STORAGE_MM

    ref = ("U1.K1", "RS4.2", "RS4.1", "TF1.5")
    group = [ref, ("U1.K3", "RS14.2", "RS14.1", "TF1.3"), *DATA]
    timing = route_paths.measure(BOARD, group, reference_path=ref, max_skew_ps=120., max_mm={ref: STORAGE_MM})
    assert timing["passed"], timing
    names = ("CLK", "CMD", "D0", "D1", "D2", "D3")
    found = {n: row["transitions"] for n, row in zip(names, timing["paths"], strict=True)}
    assert not layer_changes(found, clock_limit(limits.waived(), clock_under_guide()))


CLOCK_ROW = "sd_card.clock_layer_changes"      # draft row B22, 3 at most


def layer_changes(count, clock=2):
    """Lines of the card with too many layer changes. CLK: 2, our own figure of 24 Dec, or the row's. CMD and data: 4, NVIDIA Jetson AGX Orin
    Design Guide DG-10653-001 v1.6 p93, table 11-3, SD card and SDIO, "Max Via Count PTH 4". The H616 guide names no number for the card."""
    return {name: n for name, n in count.items() if n > (clock if name == "CLK" else 4)}


def clock_limit(waived, under_mm):
    """The row holds only while the clock keeps the 2 widths of the H616 guide 2.9 on its whole length, and for 3 changes at most."""
    return min(waived.get(CLOCK_ROW, 2), 3) if under_mm == 0 else 2


def clock_under_guide(pcb=BOARD):
    from rea_hardware import routing

    board = routing.load(pcb, pcb.with_suffix(".kicad_pro"))
    found = guide_space.measure(board, routing.filled_zones(pcb), guide_space.CLOCK)
    assert all(total > 0 for total, _, _ in found.values())
    return round(sum(under for _, under, _ in found.values()), 3)


def test_every_line_of_the_card_is_counted():
    h12b = dict(CLK=3, CMD=4, D0=4, D1=2, D2=2, D3=3)
    assert layer_changes(h12b) == {"CLK": 3}
    for name in h12b:
        assert name in layer_changes({**h12b, name: 5})
    assert not layer_changes(dict(CLK=2, CMD=4, D0=4, D1=4, D2=4, D3=4))


def test_the_row_of_the_clock_is_for_three_changes_and_the_guide_spacing():
    row, count = {CLOCK_ROW: 3.}, dict(CLK=3, CMD=4, D0=4, D1=2, D2=2, D3=3)
    assert not layer_changes(count, clock_limit(row, 0.))
    for waived, under in (({}, 0.), (row, .05), ({"sd_card.layer_changes": 3.}, 0.)):
        assert layer_changes(count, clock_limit(waived, under)) == {"CLK": 3}
    assert layer_changes({**count, "CLK": 4}, clock_limit({CLOCK_ROW: 9.}, 0.)) == {"CLK": 4}
    assert layer_changes({**count, "D0": 5}, clock_limit(row, 0.)) == {"D0": 5}


@pytest.mark.parametrize("gap, layer, net, under", [
    (.21, "F.Cu", "X", 0), (.19, "F.Cu", "X", 1), (.19, "B.Cu", "X", 0), (.19, "F.Cu", "GND", 0), (.19, "F.Cu", "Net-(U1B-PF2)", 0), (.19, "F.Cu", "SDC0_CMD", 1)])
@pytest.mark.parametrize("kind", ["track", "pad", "via", "fill"])
def test_guide_spacing_sees_every_kind_of_copper(gap, layer, net, under, kind):
    from rea_hardware import routing
    from shapely.geometry import box

    y = .05 + gap                                   # near edge of the neighbour, the line is 0.1 mm wide and 2 mm long
    copper = dict(tracks=[routing.Track("SDC0_CLK", "F.Cu", .1, (0., 0.), (2., 0.))], pads=[], vias=[])
    if kind == "track":
        copper["tracks"].append(routing.Track(net, layer, .1, (0., y + .05), (2., y + .05)))
    elif kind == "pad":
        copper["pads"].append(routing.Pad(ref="R1", num="1", net=net, x=1., y=y + .1, w=2., h=.2, rot=0., shape="rect", kind="smd", layers=[layer]))
    elif kind == "via":
        copper["vias"].append(routing.Via(net, 1., y + .15, .3, .15, layers=(layer, layer)))
    board = routing.Board(path=None, copper=["F.Cu", "B.Cu"], zones=[], outline=None, rules={}, stack=None, **copper)
    fills = [(layer, net, box(0, y, 2, y + 1), False)] if kind == "fill" else []
    total, mm, runs = guide_space.measure(board, fills, ["SDC0_CLK"])["SDC0_CLK"]
    assert total == 2 and bool(mm) == bool(under) == bool(runs) and mm <= 2 + 1e-9


def test_sd_lengths_of_the_soc_layout_guide():
    """Allwinner H616 Hardware Design Guide V1.0 section 2.9 (PDF p18): D0-D3 within 500 mil of CLK, and at most
    300 mil from the CLK ball to its series resistor. CMD has no limit there, the 120 ps above holds it."""
    from rea_hardware import route_paths, routing

    ref = ("U1.K1", "RS4.2", "RS4.1", "TF1.5")
    clock, *rows = route_paths.measure(BOARD, [ref, *DATA], reference_path=ref, max_skew_ps=1e4, max_mm={ref: 1e3})["paths"]
    off = {pads: round(row["board_mm"] - clock["board_mm"], 2) for pads, row in zip(DATA, rows, strict=True)}
    assert max(map(abs, off.values())) < 12.7, off
    board = routing.load(BOARD)
    net = next(p.net for p in board.pads if (p.ref, p.num) == ("U1", "K1"))
    assert sum(t.length for t in board.tracks if t.net == net) <= 7.62
