"""Protect the physical endpoints and test the limited uniform line model."""
import math

from shapely import LineString, Point

from rea_hardware import rail_islands, routing
from rescope import limits, rf_sensitivity as rf

CS8_ROW = "rf.CS8.track_mm"      # draft B33 in docs/fab/COMMON_ROWS.md: CS8 alone


def track_limit(ref, waived):
    """Length below which AC_VRA1 and DXLDO_OUT have to stay, mm. 0.51 is our own, an accepted row can widen it for CS8, to 2.7 at most, and for nothing else."""
    return min(waived.get(CS8_ROW, .51), 2.7) if ref == "CS8" else .51


def via_in_place(ref, inside, waived):
    """The one via lies in the land of the capacitor. With the row, that of CS8 may lie beside it, as on the reference board."""
    return inside or ref == "CS8" and CS8_ROW in waived


def test_only_the_row_for_cs8_widens_anything():
    row = {CS8_ROW: 2.7}
    assert (track_limit("CS8", {}), track_limit("CS11", {}), track_limit("CS8", row), track_limit("CS11", row)) == (.51, .51, 2.7, .51)
    assert track_limit("CS8", {CS8_ROW: 9.}) == 2.7
    assert not via_in_place("CS8", False, {}) and via_in_place("CS8", False, row) and via_in_place("CS8", True, {})
    assert not any(via_in_place(ref, False, row) for ref in ("CS9", "CS10", "CS11"))


def test_analogue_escape_and_rf_connections():
    pairs = [("UW1.2", "R10.1"), ("R10.2", "ANT1.1"), ("U1.J18", "CS9.1"),
             ("U1.K18", "RS8.1"), ("CS9.2", "U1.A21"), ("RS8.2", "U1.A18"),
             ("R10.1", "CW28.1"), ("R10.2", "CW29.1")]
    close = {"J18": "CS9", "J17": "CS10", "C17": "CS11", "D13": "CS8"}
    pairs.extend(("U1." + ball, ref + ".1") for ball, ref in close.items() if ref != "CS9")
    pairs.extend(("U1.A21", ref + ".2") for ref in close.values() if ref != "CS9")
    result = rail_islands.check_refill(rf.BOARD, required=pairs)
    assert result["stable"] and len(result["connections"]) == len(pairs)
    assert all(a["connected"] for a in result["connections"]), result["connections"]


def test_local_bypass_and_phy_land_escapes():
    board, waived = routing.load(rf.BOARD), limits.waived()
    by_number = {f"{p.ref}.{p.num}": p for p in board.pads}
    for ref in ("CS9", "CS10", "CS11", "CS8"):
        part = by_number[ref + ".1"]
        ball, = [p for p in board.pads if p.ref == "U1" and p.net == part.net]
        side = "B.Cu" if part.on("B.Cu") else "F.Cu"
        assert by_number[ref + ".2"].net == "GND"
        traces = [s for s in board.tracks if s.net == part.net]
        length = sum(math.dist(s.a, s.b) for s in traces)
        if ref in ("CS9", "CS10"):
            # Allwinner H616 Hardware Design Guide V1.0 section 2.7 (PDF p18): VRA1 and VRA2 at most 300 mil long and 10 mil wide or more.
            assert 0 < length <= 7.62 and min(s.w for s in traces) >= .25, (ref, length, {s.w for s in traces})
        else:  # the guide names no limit for AC_VRA1 and DXLDO_OUT
            assert 0 < length < track_limit(ref, waived), (ref, length)
        # One via in the land behind the ball. A part on the face of the SoC needs none.
        vias = [v for v in board.vias if v.net == part.net]
        assert len(vias) == (0 if ball.on(side) else 1), ref
        for via in vias:
            assert via.drill == .15 and via.size == .30
            assert via_in_place(ref, part.geom().covers(Point(via.x, via.y).buffer(via.drill / 2 + .07)), waived), ref
        for land in (part, by_number[ref + ".2"]):
            gap = min(land.geom().distance(LineString([t.a, t.b])) - t.w / 2
                      for t in board.tracks if t.layer == side and t.net != land.net)
            assert gap >= .10 - 1e-6, (ref, land.num, gap)
        ground = by_number[ref + ".2"].geom()
        if ref == "CS8" and CS8_ROW in waived:      # what the row rests on: the value the guide asks for, and GND in the land
            text = (rf.BOARD.parent / "soc_core_clock_flash.kicad_sch").read_text()
            assert '(property "Value" "220nF"' in next(part for part in text.split("(symbol (lib_id") if '"Reference" "CS8"' in part)
            assert any(v.net == "GND" and ground.contains(Point(v.x, v.y)) for v in board.vias), "CS8 has no GND via in its land"
        for other in board.vias:
            if other.net != "GND":
                continue
            bore = Point(other.x, other.y).buffer(other.drill / 2)
            assert ground.disjoint(bore) or ground.covers(bore), ref


def test_lossless_transform_and_fitted_stack():
    assert abs(rf.transform(50, .719, 50)) < 1e-12
    assert abs(rf.transform(50, math.pi / 2, 25) - 1/3) < 1e-12
    assert abs(abs(rf.transform(50, .928, 25 + 25j)) - abs((-25 + 25j) / (75 + 25j))) < 1e-12
    trial = rf.measure()
    assert trial["samples"] == 52 * 85 * 9
    assert 0 < trial["ohm"][0] < 50 < trial["ohm"][1] < 100
    assert trial["worst"]["unknown_load"]["magnitude"] > trial["worst"]["matched"]["magnitude"]
    for gap in trial["guard_gap_mm"]:
        a, b = [r for r in trial["rows"] if r["geometry"]["guard_gap"] == gap and
                r["case"] in ("nominal", "mesh")]
        assert abs(a["ohm"] - b["ohm"]) < .15 and 49 < b["ohm"] < 52
        assert a["geometry"]["height"] == .0764 and a["geometry"]["width"] == .122
