"""Gaps between fitted parts: the reference board's for chips beside a BGA or QFN, JLCPCB's table for every other pair."""
import json

import pytest

from rescope import assembly


def test_every_fitted_part_is_measured_and_no_pair_is_too_close():
    found, missing = assembly.measure(assembly.BOARD)
    assert not missing, f"no body or class: {missing}"
    assert not found, (len(found), found[:20])


@pytest.mark.parametrize("a, b, gap, stops", [
    ("0201", "BGA", .449, True), ("0201", "BGA", .45, False), ("1206", "BGA", .449, True), ("1206", "BGA", .45, False),
    ("0402", "QFN", .489, True), ("0402", "QFN", .49, False), ("1206", "QFN", .489, True), ("QFN", "0805", .49, False),
    ("BGA", "BGA", 1.984, True), ("BGA", "BGA", 1.985, False),
    # No evidence was found for these, so JLCPCB's table stays.
    ("BGA", "QFN", 1.49, True), ("BGA", "QFN", 1.5, False), ("QFN", "QFN", .99, True), ("SOT", "BGA", .99, True), ("SOT", "QFN", .99, True),
    ("QFP", "BGA", 1.49, True), ("QFP", "0201", .49, True), ("QFP", "0201", .5, False), ("0201", "0402", .149, True), ("0201", "0402", .15, False),
    ("1206", "0201", .249, True), ("SOT", "0603", .199, True)])
def test_smallest_gap_of_a_pair(a, b, gap, stops):
    assert assembly.too_close(a, b, gap) == stops == assembly.too_close(b, a, gap)


def square(ref, kind, x):
    from shapely import box

    return ref, kind, box(x, 0, x + 1, 1)


def test_no_pair_has_a_name_that_excuses_it():
    """LP2-U2, LW1-UW1 and U1-UD1 were on a list of exceptions with a floor of the project's own."""
    assert not (assembly.ROOT / "rea/assembly-pairs.json").exists()
    for a, b, kinds, gap in (("LP2", "U2", ("1206", "QFN"), .3), ("LW1", "UW1", ("1206", "QFN"), .4), ("U1", "UD1", ("BGA", "BGA"), 1.98)):
        row, = assembly.pairs({"top": [square(a, kinds[0], 0), square(b, kinds[1], 1 + gap)]})
        assert row["refs"] == sorted([a, b]) and row["gap_mm"] == pytest.approx(gap)
    assert not assembly.pairs({"top": [square("LP2", "1206", 0)], "bottom": [square("U2", "QFN", 1.1)]})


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
