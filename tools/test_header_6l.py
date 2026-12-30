"""Preserve the two physical I2C2 assignments in the fixed 40-pin header."""
from pathlib import Path

from rea_hardware import rail_islands, routing
from rescope.frame import layer
from shapely import LineString, line_merge, unary_union

BOARD = Path(__file__).resolve().parents[1] / "hardware/tau-zero-rpi-clone.kicad_pcb"
PINS = {"I2C2_SDA_PI10": ("U1.L5", "DP40.27"), "I2C2_SCL_PI9": ("U1.D5", "DP40.28")}
# The two nets on In3, the GND plane under In2: harmless by these figures; not placed there on purpose.
# Longest piece in mm of each In2 net that has no In3 GND under it at one of them, read on h15a (h14 is the same). In1 GND, 0.3 mm away, lies
# over all of it except 0.38 mm of GPIO_PI4. The SD clock's 0.93 mm is 6.5 ps, 0.4 % of its 1.77 ns edge. The others are slow lines or +3V3.
# No DDR, HDMI, USB or radio line crosses a slot. Another net, or a longer slot than recorded, fails: then read the figures again.
SLOTS = {"+3V3": .82, "FPC_GPIO_PC15": 3.20, "GPIO_PC10": 4.13, "GPIO_PC12": 2.41, "GPIO_PI3": 9.24, "GPIO_PI4": 2.37, "I2C0_SCL_PI5": .94,
         "I2C1_SCL_PI7": .77, "PWM4_PI14": 2.67, "SDC0_CLK": .93, "SDC0_D1": .90, "SDC0_DET_N": 1.15}
IN3_MM = {"I2C2_SDA_PI10": 13.1, "I2C2_SCL_PI9": 8.1}
NO_IN1_MM = {"GPIO_PI4": .38}


def slots(board, fills, nets):
    """{In2 net: (longest piece without In3 GND, sum without In3 and In1 GND)} in mm, at the In3 tracks of the nets."""
    pour = {on: unary_union([g for l, n, g, *_ in fills if (l, n) == (layer(on), "GND")]) for on in ("In1.Cu", "In3.Cu")}
    run = unary_union([LineString((t.a, t.b)).buffer(t.w / 2) for t in board.tracks if t.net in nets and t.layer == layer("In3.Cu")])
    over = [t for t in board.tracks if t.layer == layer("In2.Cu") and t.net not in nets]

    def pieces(shape):
        shape = line_merge(shape) if shape.geom_type == "MultiLineString" else shape
        return [g.length for g in getattr(shape, "geoms", [shape]) if g.length > 1e-4 and g.distance(run) < .4]

    out = {}
    for net in {t.net for t in over if LineString((t.a, t.b)).distance(run) < .4}:
        line = unary_union([LineString((t.a, t.b)) for t in over if t.net == net])
        if bare := pieces(line.difference(pour["In3.Cu"])):
            out[net] = max(bare), sum(pieces(line.difference(pour["In3.Cu"].union(pour["In1.Cu"]))))
    return out


def unread(found):
    """The slots that the record above does not cover."""
    return {net: mm for net, mm in found.items() if mm[0] > SLOTS.get(net, 0) + .01 or mm[1] > NO_IN1_MM.get(net, 0) + .01}


def test_id_bus_geometry_and_refilled_connections():
    board = routing.load(BOARD)
    for net, pins in PINS.items():
        assert {f"{p.ref}.{p.num}" for p in board.pads if p.net == net} == set(pins)
        wires = [t for t in board.tracks if t.net == net]
        assert wires and all(t.layer in {"F.Cu", layer("In2.Cu"), layer("In3.Cu"), "B.Cu"} and t.w >= .13 for t in wires)
        assert sum(t.length for t in wires if t.layer == layer("In3.Cu")) <= IN3_MM[net] + .1
        assert sum(t.length for t in wires) <= 15
        vias = [v for v in board.vias if v.net == net]
        assert len(vias) <= 2
        assert all(v.drill >= .15 and v.size >= .30 and v.size - v.drill >= .15 - 1e-9 for v in vias)
    result = rail_islands.check_refill(BOARD, list(PINS.values()))
    assert result["stable"] and len(result["connections"]) == 2
    assert all(item["connected"] for item in result["connections"])


def test_id_bus_on_in3_cuts_only_the_recorded_slots():
    assert unread(slots(routing.load(BOARD), routing.filled_zones(BOARD), set(PINS))) == {}


def test_a_new_or_longer_slot_is_not_covered():
    assert unread({"SDC0_CLK": (.93, 0), "GPIO_PI4": (2.37, .38)}) == {}
    assert set(unread({"SDC0_CLK": (.95, 0)})) == {"SDC0_CLK"}
    assert set(unread({"SDC0_CLK": (.5, .2)})) == {"SDC0_CLK"}
    assert set(unread({"HDMI_TX0_P": (.1, 0)})) == {"HDMI_TX0_P"}
