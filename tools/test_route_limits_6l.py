"""Track limits next to U8: the feedback route, its clearance to L1 and L2, and the limits that may not move without a waiver."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from rea_hardware import routing
from rea_hardware.gates import GateResult, protection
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


# Waiver 11, and the eight names of owner decision 1 in docs/BRIEF.md: (old limit, new limit)
LOOSER = {"U8.4-R50.2": (1.5, 1.65), "U4.C2-R45.1": (1.1, 1.4), "U5.C2-RH12.1": (1.1, 1.4), "U9.C2-R54.1": (1.1, 1.4), "U4.C1-CU4.2": (1.5, 1.55),
          "U9.C1-C50.2": (1.5, 1.55), "U5.C1-RH12.2": (1.5, 1.95), "U8.10-C45.1": (1.5, 2.), "U8.6-C46.1": (1.5, 2.)}

ILIM = ("U4", "U5", "U9")


def test_the_waivers_cover_exactly_these_route_limits():
    allowed = {k: v for k, v in limits.waived().items() if k.startswith("local_routes.")}
    assert allowed == {f"local_routes.{k}.max_mm": new for k, (_, new) in LOOSER.items()}
    old, new = json.loads(limits.BASELINE.read_text()), limits.current()
    changed = {r[0]: r[1:3] for r in limits.compare(old, new) if r[0].startswith("local_routes.")}
    gone = {name for name, (_, now) in changed.items() if now is None}
    assert gone == {f"local_routes.{k}.{part}" for k in ("U2.16-LP1.2", "U2.1-LP2.2", "U2.4-LP3.2") for part in ("max_mm", "path")}  # feedback inputs: sense.py
    assert {k: v for k, v in changed.items() if k not in gone} == {f"local_routes.{k}.max_mm": v for k, v in LOOSER.items()}
    assert not limits.failures(old, new)
    profile = json.loads(make_critical.OUT.read_text())["local_routes"]
    assert profile == ROUTES and all(ROUTES[k]["max_mm"] == v for k, (_, v) in LOOSER.items())


def test_the_waivers_cover_three_limits_of_the_protection_gate():
    """Owner decision 2 of 29 Dec, WAIVERS.md rows 22 to 24."""
    names = {f"protection.{ref}.max_track_mm" for ref in ILIM}
    assert {k: v for k, v in limits.waived().items() if k.startswith("protection")} == dict.fromkeys(names, 1.4)
    old, new = json.loads(limits.BASELINE.read_text()), limits.current()
    looser = {r[0]: r[1:4] for r in limits.compare(old, new) if r[0].startswith("protection") and r[3] == "looser"}
    assert looser == dict.fromkeys(names, (1.1, 1.4, "looser")) and not limits.failures(old, new)


@pytest.mark.parametrize("edit", [
    *(lambda s, ref=ref: s[ref].update(max_track_mm=1.41) for ref in ILIM), lambda s: s["U6"].update(max_track_mm=2.11), lambda s: s["U4"].update(max_vias=1),
    lambda s: s["U5"]["local"]["U5.B1"].update(max_mm=2.51), lambda s: s["U9"]["local"]["U9.B1"].update(min_nominal_uF=.9), lambda s: s["U4"].update(error_fraction=.26),
    lambda s: s["U6"].update(ceiling_A=3.01)])
def test_any_other_looser_protection_limit_still_fails(edit):
    changed = json.loads(make_critical.OUT.read_text())
    edit(changed["protection"]["switches"])
    assert limits.failures(json.loads(limits.BASELINE.read_text()), limits.current(changed))


@pytest.mark.parametrize("row", (22, 23, 24))
def test_without_its_row_the_protection_limit_fails(row, tmp_path, monkeypatch):
    text = (ROOT / "docs/WAIVERS.md").read_text()
    assert text.count(f"| {row} ACCEPTED |") == 1
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/WAIVERS.md").write_text(text.replace(f"| {row} ACCEPTED |", f"| {row} |"))
    old, new = json.loads(limits.BASELINE.read_text()), limits.current()
    monkeypatch.setattr(limits, "ROOT", tmp_path)
    assert [r[0] for r in limits.failures(old, new)] == [f"protection.{ILIM[row - 22]}.max_track_mm"]


class Fitted:
    """Every part and contact as the profile wants them: only the ILIM track is on trial. The board in hardware/ is an old layout without U9."""
    def __init__(self, sw):
        r, control = sw.resistor, {k: v or "ON" for k, v in sw.control.items()}
        self.net = {sw.vin: "IN", sw.vout: "OUT", sw.ground: "GND", sw.ilim: "ILIM", r.junction: "ILIM", r.outside: "GND", **control, **{p: f"open {p}" for p in sw.unused}}
        self.caps = {c.hot.split(".")[0] for c in sw.local.values()}
        for pin, c in sw.local.items():
            self.net |= {c.hot: self.net[pin], c.cold: "GND"}
        self.r, self.numbered, self.nodes = r, defaultdict(Counter), defaultdict(Counter)
        for pin, net in self.net.items():
            self.numbered[pin.split(".")[0]][pin] += 1
            self.nodes[net][pin] += 1
        for net in control.values():
            self.nodes[net]["U0.1"] += 1

    def part(self, ref, _):
        value = str(self.r.ohm) if ref == self.r.ref else "10uF" if ref in self.caps else "x"
        return SimpleNamespace(ref=ref, side="front", value=value)

    def pad(self, pin, net=None):
        assert net is None or self.net[pin] == net, pin
        return SimpleNamespace(net=self.net[pin], x=0, y=0)


@pytest.mark.parametrize("ref, limit", [*((ref, 1.4) for ref in ILIM), ("U6", 2.1)])
def test_the_gate_measures_the_routed_length_of_the_ilim_net(monkeypatch, ref, limit):
    """The whole copper of the net on the board counts, in two pieces here."""
    sw = protection.Profile.model_validate(json.loads(make_critical.OUT.read_text())["protection"]).switches[ref]
    monkeypatch.setattr(protection, "_Fit", lambda *_: Fitted(sw))
    profile = SimpleNamespace(input_pin="TYPEC1.A4B9", connector=None, converters={}, switches={ref: sw}, paths={}, ground_net="GND")

    def said(length, vias=0):
        result = GateResult("x", "x", "x")
        layout = board(("ILIM", "F.Cu", (0, 0), (1, 0)), ("ILIM", "F.Cu", (1, 0), (length, 0)), ("GND", "F.Cu", (0, 1), (9, 1)), vias=[("ILIM", 0, 0)] * vias)
        protection.check_layout(layout, [], profile, result)
        return [f.message for f in result.findings]
    assert said(limit) == [] and said(limit + .01) == said(limit, vias=3) == ["[protection] Missing or excessive ILIM routing"]


@pytest.mark.parametrize("name, value", [*((k, v + .05) for k, (_, v) in LOOSER.items()), ("U8.10-C48.1", 3.1), ("U4.C1-R45.2", 1.55), ("U8.4-R51.1", 3.1)])
def test_any_other_looser_route_limit_still_fails(name, value):
    old, new = json.loads(limits.BASELINE.read_text()), limits.current()
    new[f"local_routes.{name}.max_mm"] = dict(new[f"local_routes.{name}.max_mm"], value=value)
    assert limits.failures(old, new)
