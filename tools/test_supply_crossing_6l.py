"""supply_crossing.py on small planted boards: a supply pin A1.1, a header pin DP1.1 10 mm away, and copper between them."""
import pytest

from rea_hardware import routing, sexpr as sx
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

    def run(*copper, width=.30, most=60.):
        parts = (f'(footprint "a" (layer "{on("F.Cu")}") (at 0 0) (property "Reference" "A1") (pad "1" smd rect (at 0 0) (size 1 1) (layers "{on("F.Cu")}") (net "{NET}")))'
                 f'(footprint "d" (layer "{on("F.Cu")}") (at 10 0) (property "Reference" "DP1") (pad "1" thru_hole circle (at 0 0) (size 1.7 1.7) (drill 1) (layers "*.Cu") (net "{NET}")))')
        pcb = tmp_path / "x.kicad_pcb"
        pcb.write_text(f'(kicad_pcb {head} {parts} {" ".join(item(k, *a, **dict(*kw)) for k, a, *kw in copper)})')
        cfg = dict(wall_um=20., copper_C=85., paths=dict(x=dict(net=NET, start="A1.1", min_width_mm=width, max_mohm={"DP1.1": most})))
        return sc.check(routing.load(pcb), sx.load(pcb), cfg)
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
    ("a detour", [track("F.Cu", .30, A, (0, 15), (10, 15), D)], "mOhm, limit 60 mOhm"),
], ids=lambda v: v if isinstance(v, str) and v[:1] in "at" else "-")
def test_plants(judge, name, copper, says):
    rows, bad = judge(*copper)
    if says is None:
        assert not bad and rows["x"]["DP1.1"]["width_mm"] >= .30
    else:
        assert any(says in line for line in bad), bad


def test_the_same_thin_via_is_enough_for_a_narrower_track(judge):
    copper = [track("F.Cu", 1, A, B), via(4, 0, .3, .15), track("In3.Cu", 1, B, D)]
    assert judge(*copper)[1] and not judge(*copper, width=.25)[1]


def test_a_missing_pin_fails(judge, monkeypatch):
    rows, bad = judge(track("F.Cu", .5, A, D, net="GND"))
    assert "is not joined" in bad[0] and "no resistance" in bad[1] and rows["x"]["DP1.1"]["mohm"] is None


def test_the_resistance_is_that_of_the_copper(judge):
    """8.65 mm of 0.30 mm track in 35 um copper at 85 C, from the pad's contact to the hole: about 0.62 mOhm per square."""
    rows, _ = judge(track("F.Cu", .30, A, D))
    assert 15 < rows["x"]["DP1.1"]["mohm"] < 21
