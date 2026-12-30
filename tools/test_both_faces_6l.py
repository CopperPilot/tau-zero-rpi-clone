"""The checks that know a face or a plane order see the same faults with the SoC on the front and on the back.

Each case runs on the board in hardware/ and on the same board turned over (turned_board.py), with the spec that belongs to it.
"""
from dataclasses import replace
import json
import math

import pytest

from rea_hardware import routing, sexpr
from rea_hardware.gates import GateResult, rf_path
from rescope import answers, antenna, frame, limits, make_critical
import turned_board

PCB = make_critical.ROOT / f"hardware/{make_critical.STEM}.kicad_pcb"
CFG = json.loads(make_critical.OUT.read_text())
OLD = json.loads(limits.BASELINE.read_text())
CLAMPS = ["In1.Cu", "In3.Cu", "In4.Cu"]  # rea/clamps-6l.json, written for a SoC on the front


@pytest.fixture(scope="module")
def both(tmp_path_factory):
    """{soc face: (board, spec)}"""
    tmp = tmp_path_factory.mktemp("both")
    turned, spec = turned_board.write(PCB, tmp / "turned.kicad_pcb"), tmp / "spec.yaml"
    spec.write_text(turned_board.spec(frame.SPEC.read_text()))
    pairs = [(PCB, frame.SPEC), (turned, spec)]
    return {frame.parts(pcb)["U1"].layer: (pcb, spec) for pcb, spec in pairs}


@pytest.fixture(params=["F.Cu", "B.Cu"])
def side(both, request, monkeypatch):
    pcb, spec = both[request.param]
    monkeypatch.setattr(frame, "BOARD", pcb)
    monkeypatch.setattr(frame, "SPEC", spec)
    return request.param, pcb, both


def test_turning_twice_gives_the_same_copper(both, tmp_path):
    pcb = both["F.Cu"][0]
    again = turned_board.write(turned_board.write(pcb, tmp_path / "1.kicad_pcb"), tmp_path / "2.kicad_pcb")
    a, b = routing.load(pcb), routing.load(again)
    assert sexpr.child(sexpr.load(pcb), "layers") == sexpr.child(sexpr.load(again), "layers")
    for kind in ("tracks", "vias"):
        assert len(getattr(a, kind)) == len(getattr(b, kind)) > 100
    for p, q in zip(a.pads, b.pads, strict=True):
        assert (p.ref, p.num, p.net, sorted(p.layers)) == (q.ref, q.num, q.net, sorted(q.layers))
        assert (p.x, p.y) == pytest.approx((q.x, q.y), abs=2e-6) and (p.rot - q.rot) % 360 == pytest.approx(0, abs=1e-6)


def test_plane_order_follows_the_soc(side, monkeypatch):
    face, pcb, both = side
    order = [frame.layer(name) for name in frame.COPPER]
    assert order == [*(frame.COPPER if face == "F.Cu" else frame.COPPER[::-1])]
    other = both["B.Cu" if face == "F.Cu" else "F.Cu"]
    monkeypatch.setattr(frame, "SPEC", other[1])
    with pytest.raises(ValueError, match="but the spec has its ground planes on"):
        frame.layer("In1.Cu")
    with pytest.raises(ValueError, match="No U1"):
        monkeypatch.setattr(frame, "parts", lambda pcb: {})
        frame.layer("In1.Cu")


@pytest.mark.parametrize("fault, seen", [("none", False), ("a plane left out", True), ("the planes of the other face", True), ("a signal layer", True)])
def test_clamp_planes_of_both_layouts(side, fault, seen):
    """The baseline names the front order, so a board with the SoC on the back failed with the right planes."""
    face = side[0]
    right = [name if face == "F.Cu" else turned_board.other(name) for name in CLAMPS]
    planes = {"none": right, "a plane left out": right[1:], "the planes of the other face": [turned_board.other(n) for n in right],
              "a signal layer": [*right[:2], turned_board.other(right[1])]}[fault]
    found = [r[0] for r in limits.failures(OLD, limits.current({**CFG, "clamps": {**CFG["clamps"], "planes": planes}}))]
    assert found == ["clamps.planes"] * seen


def feed(pcb, nets, *extra):
    """The findings of rf_path about the neighbours NETS, with EXTRA tracks on the board."""
    board = routing.load(pcb)
    board = replace(board, tracks=[*board.tracks, *extra])
    cfg = antenna.profile(pcb).model_copy(deep=True)
    cfg.isolation.nets = tuple(nets)
    result = GateResult("rf", "electrical", "neighbours")
    line = [t for t in board.tracks if t.net == cfg.line and t.length > 0]
    rf_path._isolation(board, sexpr.load(pcb), cfg, rf_path.LineString([line[0].a, line[0].b]), dict(face=frame.parts(pcb)["ANT1"].layer), result)
    return [f.message for f in result.findings if f.severity == "error"]


def test_switching_neighbours_on_both_faces(side, tmp_path):
    """A net without copper on the antenna's face was called missing. One beside the feed is seen on either face, and so is a wrong name."""
    _, pcb, _ = side
    board, face = routing.load(pcb), frame.parts(pcb)["ANT1"].layer
    away = turned_board.other(face)
    on = {f: {p.net for p in board.pads if p.on(f)} | {t.net for t in board.tracks if t.layer == f} | {v.net for v in board.vias}
          | {net for layer, net, _, _ in board.zones if layer == f} for f in (face, away)}
    behind = min(n for n in on[away] - on[face] if n)
    buck = "/Wi-Fi BT AP6212/WL_BUCK_LX"
    assert antenna.beside(pcb, [behind, buck, "a renamed net"], face) == [buck, "a renamed net"]
    assert any("declared neighbour a renamed net" in m for m in feed(pcb, ["a renamed net"]))
    assert not feed(pcb, antenna.beside(pcb, [behind, buck], face))
    first = next(t for t in board.tracks if t.net == "/Wi-Fi BT AP6212/RF_LINE" and t.length > 0)
    (x, y), (u, v), n = first.a, first.b, first.length
    dx, dy = -(v - y) / n * (first.w + .1), (u - x) / n * (first.w + .1)
    beside = replace(first, net=behind, a=(x + dx, y + dy), b=(u + dx, v + dy))
    text = pcb.read_text()
    for layer, seen in ((face, True), (away, False)):
        planted = tmp_path / f"{layer}.kicad_pcb"
        planted.write_text(text.rstrip().removesuffix(")") + routing.segment_sexpr(behind, beside.a, beside.b, beside.w, layer) + ")\n")
        nets = antenna.beside(planted, [behind, buck], face)
        assert (behind in nets) == seen
        assert any(f"to {behind} clearance 0." in m and "below 0.15 mm" in m for m in feed(planted, nets)) == seen


def test_the_profile_takes_only_the_neighbours_beside_the_feed(side):
    _, pcb, _ = side
    nets, face = antenna.config()["isolation"]["nets"], frame.parts(pcb)["ANT1"].layer
    assert set(antenna.profile(pcb).isolation.nets) == set(antenna.beside(pcb, nets, face)) and "/Wi-Fi BT AP6212/WL_BUCK_LX" in nets


def test_the_answers_are_the_same_on_both_faces(both):
    front, back = (answers.Answers(make_critical.ROOT, waived={}, pcb=both[face][0]) for face in ("F.Cu", "B.Cu"))
    assert list(front.loads.failures()) == list(back.loads.failures())
    assert front.returns == pytest.approx(back.returns, abs=1e-4)
    assert front.gaps and front.gaps == pytest.approx(back.gaps, abs=1e-3)
    assert front.pairs.keys() == back.pairs.keys() and front.pairs
    for name, halves in front.pairs.items():
        for half, other in zip(halves, back.pairs[name], strict=True):
            assert half[0] == pytest.approx(other[0], abs=1e-3), name
            # The pipeline rounds the share to thousandths. Compared in whole ones: as floats, 0.932 - 0.931 is a little more than 0.001
            shares = [None if s is None else round(s * 1000) for s in (half[1], other[1])]
            assert shares[0] == shares[1] or None not in shares and abs(shares[0] - shares[1]) <= 1, name


def test_a_capacitor_away_from_its_ball_is_seen_on_both_faces(side, tmp_path):
    """U1.D7 is the only +3V3 ball of the SoC. When its small capacitors stand at another part, it has none."""
    _, pcb, _ = side
    before, parts = answers.Answers(make_critical.ROOT, waived={}, pcb=pcb), frame.parts(pcb)
    caps = {ref for ref, (pin, _, limit) in before.loads.caps.items() if pin == "U1.D7" and limit == 3}
    cap = parts["C12"]
    assert "C12" in caps
    there = next(p for ref, p in sorted(parts.items()) if ref[0] == "U" and p.layer == cap.layer and math.dist((p.x, p.y), (cap.x, cap.y)) > 10)
    root = sexpr.load(pcb)
    for item in sexpr.children(root, "footprint"):
        if sexpr.prop(item, "Reference") in caps:
            sexpr.child(item, "at")[1:3] = [turned_board.number(there.x), turned_board.number(there.y)]
    planted = tmp_path / "planted.kicad_pcb"
    planted.write_text(turned_board.text(root))
    planted.with_suffix(".kicad_pro").write_text(pcb.with_suffix(".kicad_pro").read_text())
    after = answers.Answers(make_critical.ROOT, waived={}, pcb=planted)
    lost = [f for f in after.loads.failures() if f not in list(before.loads.failures())]
    assert any(f.startswith("U1 has no +3V3 capacitor") for f in lost)
