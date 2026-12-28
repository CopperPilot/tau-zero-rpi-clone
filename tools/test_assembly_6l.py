"""Gaps between fitted parts: JLCPCB's table, and JLCPCB's general 0.3 mm for the kinds of part that the table lacks."""
import json

import pytest

from rescope import assembly


def test_every_fitted_part_is_measured_and_no_pair_is_too_close():
    found, missing = assembly.measure(assembly.BOARD)
    assert not missing, f"no body or class: {missing}"
    assert not found, (len(found), found[:20])


@pytest.mark.parametrize("a, b, gap, stops", [
    # JLCPCB's table as it is, without a value of our own.
    ("0201", "BGA", .99, True), ("0201", "BGA", 1.0, False), ("0402", "QFN", .99, True), ("0402", "QFN", 1.0, False),
    ("BGA", "BGA", 1.985, True), ("BGA", "BGA", 2.0, False), ("BGA", "QFN", 1.49, True), ("BGA", "QFN", 1.5, False), ("QFN", "QFN", .99, True),
    ("SOT", "BGA", .99, True), ("0201", "0402", .149, True), ("0201", "0402", .15, False), ("SOT", "0603", .199, True),
    # Kinds that the table lacks: JLCPCB's general 0.3 mm between bodies.
    ("connector", "0201", .299, True), ("connector", "0201", .3, False), ("connector", "QFN", .299, True), ("connector", "BGA", .3, False),
    ("switch", "switch", .299, True), ("switch", "switch", .3, False), ("crystal", "0201", .299, True), ("crystal", "QFN", .3, False),
    ("tantalum", "0402", .299, True), ("inductor", "0201", .299, True), ("inductor", "BGA", .3, False), ("inductor", "inductor", .3, False),
    # Stricter: no inductor of the working reference board is closer to a QFN than 0.635 mm.
    ("inductor", "QFN", .639, True), ("inductor", "QFN", .64, False)])
def test_smallest_gap_of_a_pair(a, b, gap, stops):
    assert assembly.too_close(a, b, gap) == stops == assembly.too_close(b, a, gap)


def test_every_part_without_a_table_row_has_its_own_kind():
    shapes, _ = assembly.shapes(assembly.BOARD)
    kinds = {ref: kind for parts in shapes.values() for ref, kind, _ in parts}
    assert {r: k for r, k in kinds.items() if k in assembly.NO_ROW} == {
        **dict.fromkeys(["HDMI1", "J1", "TF1", "TYPEC1", "TYPEC2"], "connector"), "SW1": "switch", "SW2": "switch",
        **dict.fromkeys(["XS1", "Y3", "YW1"], "crystal"), **dict.fromkeys(["L2", "L3", "LP1", "LP2", "LP3", "LW1"], "inductor"), "CP26": "tantalum"}


def test_half_a_millimetre_is_counted_and_still_fails():
    rows = assembly.pairs({"top": [square("C1", "0201", 0), square("U2", "QFN", 1.6), square("C3", "0201", 3.0), square("C4", "0201", -1.2)]})
    assert [(r["refs"], r["gap_mm"]) for r in rows] == [(["C3", "U2"], .4), (["C1", "U2"], .6)]
    assert assembly.near_misses(rows) == 1
    rows = assembly.pairs({"top": [square("LP1", "inductor", 0), square("U2", "QFN", 1.6)]})
    assert len(rows) == 1 and assembly.near_misses(rows) == 0, "not a row of the table"


def square(ref, kind, x):
    from shapely import box

    return ref, kind, box(x, 0, x + 1, 1)


def test_no_pair_has_a_name_that_excuses_it():
    """LP2-U2, LW1-UW1 and U1-UD1 were on a list of exceptions with a floor of the project's own."""
    assert not (assembly.ROOT / "rea/assembly-pairs.json").exists()
    for a, b, kinds, gap in (("LP2", "U2", ("inductor", "QFN"), .3), ("LW1", "UW1", ("inductor", "QFN"), .4), ("U1", "UD1", ("BGA", "BGA"), 1.98)):
        row, = assembly.pairs({"top": [square(a, kinds[0], 0), square(b, kinds[1], 1 + gap)]})
        assert row["refs"] == sorted([a, b]) and row["gap_mm"] == pytest.approx(gap)
    assert not assembly.pairs({"top": [square("LP2", "inductor", 0)], "bottom": [square("U2", "QFN", 1.1)]})


def test_a_part_without_a_body_is_reported(monkeypatch):
    """The screen used to leave 29 references unclassified and pass."""
    known = json.loads(assembly.BODIES.read_text())
    monkeypatch.setattr(assembly, "bodies", lambda: {k: v for k, v in known["parts"].items() if k != "C2682170"})
    assert assembly.measure(assembly.BOARD)[1] == ["HDMI1"]


def test_connector_bodies_lie_over_their_own_lands():
    """The bodies are drawn in footprint coordinates. A wrong sign or origin would put one beside its lands."""
    from rea_hardware import kicad, routing
    from shapely import unary_union

    shapes, _ = assembly.shapes(assembly.BOARD)
    pads = routing.load(assembly.BOARD).pads
    fitted = {f.ref: f for f in kicad.load_board(assembly.BOARD).footprints}
    for ref in ("HDMI1", "J1", "TF1", "TYPEC1", "TYPEC2", "SW1", "SW2", "CP26"):
        shape = next(g for parts in shapes.values() for r, _, g in parts if r == ref)
        lands = unary_union([p.geom() for p in pads if p.ref == ref and p.on(fitted[ref].layer)])
        x0, y0, x1, y1 = next(row["body_mm"] for row in assembly.bodies().values() if ref in row["refs"])
        under = (x1 - x0) * (y1 - y0) + lands.area - shape.area
        assert shape.contains(lands.buffer(-1e-6)) and under > .4 * lands.area, (ref, under / lands.area)
