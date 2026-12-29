"""supply_crossing.py on small planted boards: a supply pin A1.1, a header pin DP1.1 10 mm away, and copper between them."""
import json

import pytest

from rea_hardware import routing, sexpr as sx
from rea_hardware.gates import dc_drop
from rescope import supply_crossing as sc

NET = "+3V3"
OTHER = {"F.Cu": "B.Cu", "In1.Cu": "In4.Cu", "In2.Cu": "In3.Cu"}
OTHER |= {b: a for a, b in OTHER.items()}


def text(node):
    if isinstance(node, list):
        return "(" + " ".join(map(text, node)) + ")"
    return node if isinstance(node, sx.Sym) else f'"{node}"'


@pytest.fixture(scope="module")
def head():
    """Layers and stackup of the real board, without its copper."""
    root = sx.load(sc.BOARD)
    return " ".join(text(n) for n in root[1:] if sx.head(n) in ("version", "generator", "general", "layers", "setup"))


@pytest.fixture(params=["F.Cu", "B.Cu"])
def judge(head, tmp_path, request):
    """judge(*copper) -> problems. The copper is given for the front and turned over for the back."""
    def on(layer):
        return layer if request.param == "F.Cu" else OTHER[layer]

    def item(kind, *a, net=NET):
        if kind == "track":
            layer, w, *points = a
            return "".join(f'(segment (start {p[0]} {p[1]}) (end {q[0]} {q[1]}) (width {w}) (layer "{on(layer)}") (net "{net}"))' for p, q in zip(points, points[1:]))
        if kind == "via":
            x, y, size, drill = a
            return f'(via (at {x} {y}) (size {size}) (drill {drill}) (layers "F.Cu" "B.Cu") (net "{net}"))'
        layer, *points = a
        shape = "".join(f"(xy {x} {y})" for x, y in points)
        return f'(zone (net "{net}") (layer "{on(layer)}") (connect_pads (clearance 0)) (min_thickness 0.1) (polygon (pts {shape})) (filled_polygon (layer "{on(layer)}") (pts {shape})))'

    def run(*copper, width=.30, most=None, longest=None):
        parts = (f'(footprint "a" (layer "{on("F.Cu")}") (at 0 0) (property "Reference" "A1") (pad "1" smd rect (at 0 0) (size 1 1) (layers "{on("F.Cu")}") (net "{NET}")))'
                 f'(footprint "d" (layer "{on("F.Cu")}") (at 10 0) (property "Reference" "DP1") (pad "1" thru_hole circle (at 0 0) (size 1.7 1.7) (drill 1) (layers "*.Cu") (net "{NET}")))')
        pcb = tmp_path / "x.kicad_pcb"
        pcb.write_text(f'(kicad_pcb {head} {parts} {" ".join(item(k, *a, **dict(*kw)) for k, a, *kw in copper)})')
        cfg = dict(paths=dict(x=dict(net=NET, start="A1.1", min_width_mm=width, ends={"DP1.1": "-"})))
        if longest:
            cfg["paths"]["x"]["max_length_mm"] = longest
        rows, _, bad = sc.widths(routing.load(pcb), sx.load(pcb), cfg, 20.)
        if most:
            case = dict(name="c", role="required", copper_C=85., wall_um=20., currents_A={NET: {"A1.1": -1., "DP1.1": 1.}},
                        budgets=[dict(name="DP1.1", available_mV=most, fixed_mV=0., path={NET: ["A1.1", "DP1.1"]})])
            volts, more = sc.voltages(routing.load(pcb), dc_drop.Profile(rails={NET: dict(pitch_mm=.15)}, cases=[case]))
            return rows, bad + more, volts
        return rows, bad, None
    return run


def track(layer, w, *points, **net):
    return "track", (layer, w, *points), *([net] if net else [])


def via(x, y, size=.4, drill=.2, **net):
    return "via", (x, y, size, drill), *([net] if net else [])


def neck(layer, w):
    """A pour from pin to pin, W wide in the middle. It reaches the header pin only, so a via takes the supply down."""
    return "zone", (layer, (1, -1), (4, -1), (4, -w / 2), (6, -w / 2), (6, -1), (10, -1), (10, 1), (6, 1), (6, w / 2), (4, w / 2), (4, 1), (1, 1))


A, B, C, D = (0, 0), (4, 0), (6, 0), (10, 0)


@pytest.mark.parametrize("name,copper,says", [
    ("a track of the width", [track("F.Cu", .30, A, D)], None),
    ("a neck of 0.29", [track("F.Cu", .5, A, B), track("F.Cu", .29, B, C), track("F.Cu", .5, C, D)], "is only 0.290 mm wide, at "),
    ("a cut", [track("F.Cu", .5, A, B), track("F.Cu", .5, C, D)], "is not joined"),
    ("another net between", [track("F.Cu", .5, A, B), track("F.Cu", .5, B, C, net="GND"), track("F.Cu", .5, C, D)], "is not joined"),
    ("two layers and a via", [track("F.Cu", .30, A, B), via(4, 0), track("In3.Cu", .30, B, D)], None),
    ("two layers without the via", [track("F.Cu", .5, A, B), track("In3.Cu", .5, B, D)], "is not joined"),
    ("the via of another net", [track("F.Cu", .5, A, B), via(4, 0, net="GND"), track("In3.Cu", .5, B, D)], "is not joined"),
    ("a via beside the track", [track("F.Cu", .5, A, B), via(4, .5), track("In3.Cu", .5, B, D)], "is not joined"),
    ("a thin via between wide tracks", [track("F.Cu", 1, A, B), via(4, 0, .3, .15), track("In3.Cu", 1, B, D)], "is only 0.270 mm wide, at the barrel at (4.00, "),
    ("a via in the way on one layer", [track("F.Cu", .30, A, B), via(4, 0), track("F.Cu", .30, B, D)], None),
    ("a hole in the track", [track("F.Cu", .5, A, D), via(5, 0, .3, .3, net="GND")], "is only 0.10"),
    ("a pour of the width", [track("F.Cu", .5, A, (2, 0)), via(2, 0), neck("In4.Cu", .30)], None),
    ("a pour with a neck of 0.29", [track("F.Cu", .5, A, (2, 0)), via(2, 0), neck("In4.Cu", .29)], "is only 0.290 mm wide, at "),
    ("two thin vias beside each other", [track("F.Cu", 1, A, (4.4, 0)), via(4, 0, .3, .15), via(4.4, 0, .3, .15), track("In3.Cu", 1, B, D)], None),
    ("two thin vias, one on another way", [track("F.Cu", 1, A, B), via(4, 0, .3, .15), via(7, 0, .3, .15), track("In3.Cu", 1, B, D)], "is only 0.270 mm wide, at the barrel"),
], ids=lambda v: v if isinstance(v, str) and v[:1] in "at" else "-")
def test_plants(judge, name, copper, says):
    rows, bad, _ = judge(*copper)
    if says is None:
        assert not bad and rows["x"]["DP1.1"] >= .30
    else:
        assert any(says in line for line in bad), bad


def test_the_same_thin_via_is_enough_for_a_narrower_track(judge):
    copper = [track("F.Cu", 1, A, B), via(4, 0, .3, .15), track("In3.Cu", 1, B, D)]
    assert judge(*copper)[1] and not judge(*copper, width=.25)[1]


def test_a_wide_detour_fails_on_voltage(judge):
    """1 A over 8.65 mm of 0.30 mm track in 35 um copper at 85 C is about 18 mV, 0.62 mOhm per square. The detour is four times as long."""
    straight, detour = (judge(track("F.Cu", .30, *way), most=60.) for way in ((A, D), (A, (0, 15), (10, 15), D)))
    assert not straight[1] and 15 < straight[2]["DP1.1"]["path_mV"][NET] < 21
    assert detour[0]["x"]["DP1.1"] >= .30 and "voltage margin" in detour[1][0]


@pytest.mark.parametrize("copper,length", [
    ([track("F.Cu", .30, A, D)], 10.),                                             # exactly the width: the centre of the disc has no room at all
    ([track("F.Cu", .5, A, (0, 3), (10, 3), D)], 16.),                             # a little less, the disc cuts the corners
    ([track("F.Cu", .30, A, (0, 100), (10, 100), D)], 210.),
    ([track("F.Cu", .5, A, B), via(4, 0), track("In3.Cu", .5, B, D)], 10.),
    ([track("F.Cu", 1, A, B), via(4, 0, .3, .15), via(4.4, 0, .3, .15), track("F.Cu", 1, B, (4.4, 0)), track("In3.Cu", 1, B, D)], 10.),
    ([track("F.Cu", .5, A, (0, 5)), via(0, 5), track("In3.Cu", .5, (0, 5), (10, 5), D)], 20.),
    ([track("F.Cu", .5, A, (2, 0)), via(2, 0), neck("In4.Cu", .30)], 10.),
    ([track("F.Cu", .5, A, D), track("F.Cu", .5, A, (0, 50), (10, 50), D)], 10.),  # the shorter of two ways
    ([track("F.Cu", .29, A, D), track("F.Cu", .5, A, (0, 5), (10, 5), D)], 20.),   # the short way is too narrow and does not count
], ids=str)
def test_a_detour_is_too_long(judge, copper, length):
    assert not judge(*copper, longest=length + .05)[1]
    bad = judge(*copper, longest=length - .75)[1]
    assert len(bad) == 1 and "mm long" in bad[0], bad


def test_the_way_from_cs12_to_cs13_has_a_largest_length():
    """The way at the edge of the window that the check had before: 2.26 mm between the lands on layout M, and out and back by 0.665 mm."""
    row = sc.profile()["paths"]["CS13_1V8"]
    assert row["max_length_mm"] == pytest.approx(2.26 + 2 * .665)


def test_a_cut_has_no_voltage_and_fails(judge):
    _, bad, volts = judge(track("F.Cu", .5, A, D, net="GND"), most=60.)
    assert "is not joined" in bad[0] and not volts and "no voltage was calculated" in bad[-1]


@pytest.fixture(scope="module")
def dc():
    return json.loads(sc.CRITICAL.read_text()), {c.name: c for c in sc.dc_profile(sc.profile(), json.loads(sc.CRITICAL.read_text())).cases}


def test_the_header_cases_are_the_load_of_the_gate_and_the_whole_budget_at_one_pin(dc):
    critical, cases = dc
    main = critical["dc_drop"]["cases"][0]["currents_A"]
    assert cases.keys() == {"3.3 V at DP40.17", "3.3 V at DP40.1", "1.8 V at CS13.1"}
    for pin in ("DP40.17", "DP40.1"):
        case = cases[f"3.3 V at {pin}"]
        for net, amps in case.currents_A.items():
            assert abs(sum(amps.values())) < 1e-9, net
        assert {p: a for p, a in case.currents_A["+3V3"].items() if p not in (pin, "L2.2")} == {p: a for p, a in main["+3V3"].items() if p != "L2.2"}
        assert case.currents_A["+3V3"][pin] == .17 and case.currents_A["+3V3"]["L2.2"] == pytest.approx(-.17 - .56556)
        # 0.588 V reference, 0.1 % resistors over 60 K, 50 nA: 3.2361 V, less 30 mV of reserve and 3.135 V
        assert case.budgets[0].available_mV == pytest.approx(88.0, abs=.1) and case.budgets[0].path["+3V3"] == ("R40.1", pin)
    assert cases["1.8 V at CS13.1"].currents_A["+1V8"]["CS13.1"] == pytest.approx(.0457, abs=1e-4)
    assert cases["1.8 V at CS13.1"].budgets[0].available_mV == 54


def test_more_load_or_a_higher_floor_leaves_less(dc):
    cfg = sc.profile()
    cfg["header"].update(load_A=.3, min_V=3.2)
    case = sc.dc_profile(cfg, dc[0]).cases[0]
    assert case.currents_A["+3V3"]["DP40.17"] == .3 and case.budgets[0].available_mV == pytest.approx(23.0, abs=.1)
    cfg["header"]["min_V"] = 3.23
    with pytest.raises(ValueError, match="cannot hold"):
        sc.dc_profile(cfg, dc[0])


def test_the_current_of_the_header_is_the_one_in_the_readme():
    """The check takes 0.01 A more than the README allows, as it did before R40 and R41 changed. Never less."""
    assert "at most 0.16 A**" in (sc.ROOT / "README.md").read_text() and sc.profile()["header"]["load_A"] == .17
