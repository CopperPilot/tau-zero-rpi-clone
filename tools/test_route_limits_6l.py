"""Track limits next to U8: the feedback route, its clearance to L1 and L2, and the limits that may not move without a waiver."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from rea_hardware import routing
from rescope import fb_clearance, limits, make_critical

ROOT = make_critical.ROOT
ROUTES = json.loads((ROOT / "rea/local-routes-6l.json").read_text())


def board(*tracks, vias=()):
    """A board of nothing but the given copper: (net, layer, (x1, y1), (x2, y2))."""
    return SimpleNamespace(tracks=[routing.Track(n, lay, .1, a, b) for n, lay, a, b in tracks],
                           vias=[routing.Via(n, x, y, .45, .2) for n, x, y in vias], pads=[], zones=[])


FB, L1, L2 = "Net-(U8-FB)", "Net-(U8-L1)", "Net-(U8-L2)"
FAR = (L2, "F.Cu", (9, 0), (9, 2))  # the other node, out of the way


def test_the_value_is_the_one_read_from_the_ti_figure():
    spec = json.loads((ROOT / "rea/fb-clearance-6l.json").read_text())
    assert spec["fb_net"] == FB and spec["near"] == [L1, L2]
    assert spec["min_mm"] == .8 and "SLVSEU9D" in spec["source"] and "Fig 12-1" in spec["source"]


def test_a_track_far_from_l1_and_l2_passes():
    got = fb_clearance.measure(board((FB, "F.Cu", (0, 0), (0, 2)), (L1, "F.Cu", (1.5, 0), (1.5, 2)), (L2, "F.Cu", (-2, 0), (-2, 2))))
    assert got["min_mm"] == pytest.approx(1.4, abs=.01) and got["ok"]


def test_a_track_beside_l1_fails():
    got = fb_clearance.measure(board((FB, "F.Cu", (0, 0), (0, 2)), (L1, "F.Cu", (.7, 0), (.7, 2)), FAR))
    assert got["min_mm"] == pytest.approx(.6, abs=.01) and not got["ok"]


def test_a_via_of_l2_under_the_track_fails():
    got = fb_clearance.measure(board((FB, "F.Cu", (0, 0), (0, 2)), (L1, "F.Cu", (9, 0), (9, 2)), vias=[(L2, .5, 1.)]))
    assert not got["ok"]


def test_copper_on_another_layer_does_not_count_except_through_a_via():
    assert fb_clearance.measure(board((FB, "F.Cu", (0, 0), (0, 2)), (L1, "B.Cu", (.3, 0), (.3, 2)), FAR))["ok"]
    assert not fb_clearance.measure(board((FB, "F.Cu", (0, 0), (0, 2)), (L1, "B.Cu", (.3, 0), (.3, 2)), FAR, vias=[(L1, .3, 1.)]))["ok"]


def test_a_board_without_the_nets_is_a_failure_not_a_pass():
    with pytest.raises(ValueError, match="no copper"):
        fb_clearance.measure(board((L1, "F.Cu", (0, 0), (0, 2))))


@pytest.mark.parametrize("missing", [L1, L2])
def test_copper_on_both_nodes_is_required(missing):
    both = {L1: (L1, "F.Cu", (1.5, 0), (1.5, 2)), L2: (L2, "F.Cu", (-2, 0), (-2, 2))}
    with pytest.raises(ValueError, match=missing.replace("(", r"\(").replace(")", r"\)")):
        fb_clearance.measure(board((FB, "F.Cu", (0, 0), (0, 2)), *[v for k, v in both.items() if k != missing]))


def test_an_fb_pour_counts_as_fb_copper():
    from shapely.geometry import box
    b = board((L1, "F.Cu", (.5, 0), (.5, 2)), (L2, "F.Cu", (5, 0), (5, 2)))
    b.zones = [("F.Cu", FB, box(-1, 0, 0, 2), None)]
    got = fb_clearance.measure(b)
    assert got["min_mm"] == pytest.approx(.45, abs=.01) and not got["ok"]


def test_what_it_does_not_judge_is_written_down():
    text = fb_clearance.__doc__
    assert "next layer" in text and "not judged" in text


def test_only_the_feedback_limit_of_u8_is_loosened():
    assert ROUTES["U8.4-R50.2"]["max_mm"] == 1.65
    for name, want in {"U4.C2-R45.1": 1.1, "U5.C2-RH12.1": 1.1, "U9.C2-R54.1": 1.1, "U8.10-C45.1": 1.5, "U8.6-C46.1": 1.5, "U8.4-R51.1": 3}.items():
        assert ROUTES[name]["max_mm"] == want, name
    assert json.loads(make_critical.OUT.read_text())["local_routes"]["U8.4-R50.2"]["max_mm"] == 1.65


def test_the_waiver_covers_exactly_that_limit():
    allowed = {k: v for k, v in limits.waived().items() if k.startswith("local_routes.")}
    assert allowed == {"local_routes.U8.4-R50.2.max_mm": 1.65}
    old, new = json.loads(limits.BASELINE.read_text()), limits.current()
    assert old["local_routes.U8.4-R50.2.max_mm"]["value"] == 1.5 and new["local_routes.U8.4-R50.2.max_mm"]["value"] == 1.65
    assert not limits.failures(old, new)


@pytest.mark.parametrize("name, value", [("U8.4-R50.2", 1.7), ("U8.10-C45.1", 2.), ("U8.6-C46.1", 1.8), ("U4.C2-R45.1", 1.4), ("U9.C2-R54.1", 1.4)])
def test_any_other_looser_route_limit_still_fails(name, value):
    old, new = json.loads(limits.BASELINE.read_text()), limits.current()
    new[f"local_routes.{name}.max_mm"] = dict(new[f"local_routes.{name}.max_mm"], value=value)
    assert limits.failures(old, new)
