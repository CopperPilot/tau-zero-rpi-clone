"""Keep loose board-level pin 1 indicators on the right face after placement changes."""
import json
import math
from pathlib import Path

from rea_hardware import kicad, sexpr as sx

ROOT = Path(__file__).resolve().parents[1]


def test_board_level_pin_one_marks():
    path = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
    fp = {f.ref: f for f in kicad.load_board(path).footprints}
    manifest = json.loads((ROOT / "rea/tau-zero-rpi-clone.legend.json").read_text())["marks"]
    marks = [o for o in sx.children(sx.load(path), "gr_circle")
             if sx.value(sx.child(o, "layer")) in {"F.SilkS", "B.SilkS"}]
    by_id = {sx.value(sx.child(o, "uuid")): o for o in marks}
    assert len(marks) == len(by_id) == len(manifest) == len({p["ref"] for p in manifest})
    assert len(marks) >= 20
    assert {p["uuid"] for p in manifest} == set(by_id)
    for row in manifest:
        dot = by_id[row["uuid"]]
        ref, number = row["ref"].split(".")
        assert number == "A1B12" if ref.startswith("TYPEC") else number in {"1", "A1"}, ref  # contact A1 of a USB-C socket shares its land with B12
        part = fp[ref]
        layer = row["layer"]
        assert part.layer == layer + ".Cu", ref
        assert sx.value(sx.child(dot, "layer")) == layer + ".SilkS", ref
        xy, end = [[sx.num(sx.child(dot, key), i) for i in (1, 2)] for key in ("center", "end")]
        width = sx.num(sx.child(sx.child(dot, "stroke"), "width"))
        assert width >= 0.15 and math.dist(xy, end) <= width / 2 + 1e-6, ref
        pin = part.pad_xy[number]
        assert math.dist(pin, row["pad"]) < 0.001 and math.dist(xy, row["xy"]) < 0.001, ref
        assert math.dist(xy, pin) < 1.6, ref
        assert all(math.dist(xy, pin) + 0.02 < math.dist(xy, v)
                   for k, v in part.pad_xy.items() if k != number), ref


def test_fixed_antenna_window_and_its_contacts():
    import pytest
    from rescope import antenna
    from rescope.frame import Frame

    report = antenna.measure()
    assert report["passes"] and report["stable"] and report["window_clear"], report
    for mode in ("saved", "refill"):
        metrics = report[mode]["metrics"]["rf_path"]
        assert set(metrics["aperture"]) == {"F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu"}
        profile = metrics["profile"]
        x, y, u, v = profile["window_mm"]
        assert sorted((u - x, v - y)) == pytest.approx([3, 5])
        frame = Frame.of(antenna.BOARD, "ANT1")
        assert (x, y, u, v) == pytest.approx(frame.box((-.85, -4.05, 2.15, .95)))
        assert tuple(profile["endpoints"]) == ("UW1.2", "R10.1")
        assert profile["reference"] == {"F.Cu": "In1.Cu", "B.Cu": "In4.Cu"}[frame.layer] and profile["width_mm"] == .122
        for pin, (net, _) in profile["terminals"].items():
            assert net == ("GND" if pin in ("2", "3") else "/Wi-Fi BT AP6212/ANT_FEED")
        assert not report[mode]["findings"]
        assert 0 < metrics["length_mm"] <= 20.51 and metrics["max_bend_deg"] <= 45.001
        assert metrics["uncovered_mm2"] == 0 and metrics["centerline_gap_mm"] == 0
        assert metrics["edge_margin_mm"] >= .035
        nearby = metrics["isolation"]
        # The coils of U2 may stand on the other face, behind the planes. Then only the coil of the module is beside the feed.
        switching = [*(f"Net-(U2-LX{i})" for i in (1, 2, 3)), "/Wi-Fi BT AP6212/WL_BUCK_LX"]
        assert antenna.config()["isolation"]["nets"] == switching
        assert set(nearby) == set(antenna.beside(antenna.BOARD, switching, frame.layer)) >= {switching[-1]}
        assert profile["isolation"]["minimum_mm"] >= .15 and profile["isolation"]["review_mm"] == .5
        # Preserve the measured improvement. These are engineering regression
        # budgets on this layout, independent of the actual receiver noise floor.
        assert min(a["gap_mm"] for a in nearby.values()) >= .26
        assert sum(a["nearby_length_mm"] for a in nearby.values()) <= 2.23


def feeds():
    """This board with CW29.1 on its feed, wherever the layout has the part now."""
    from dataclasses import replace

    from rea_hardware import routing
    from rescope import antenna

    cfg, board = antenna.profile(antenna.BOARD), routing.load(antenna.BOARD)
    face = antenna.parts(antenna.BOARD)["ANT1"].layer
    at = {p.net: p for p in board.pads if f"{p.ref}.{p.num}" in ("R10.1", "R10.2")}
    pads = [replace(p, x=at[p.net].x, y=at[p.net].y, layers=[face]) if f"{p.ref}.{p.num}" in ("CW28.1", "CW29.1") else p
            for p in board.pads]
    return cfg, replace(board, pads=pads), face


def test_tuning_pads_must_sit_on_the_feed(monkeypatch):
    """CW28 (not fitted) and CW29 (fitted) may stay on their feeds only without a stub. A 6 mm stub to CW29 used to pass."""
    from dataclasses import replace

    from rea_hardware.gates import GateResult
    from rescope import antenna

    cfg, board, face = feeds()
    real = antenna.parts(antenna.BOARD)
    empty, placed = replace(real["CW28"], ref="CW29"), replace(real["CW29"], attrs=[], fields={})
    assert empty.dnp and not placed.dnp
    monkeypatch.setattr(antenna, "parts", lambda pcb: {**real, "CW29": placed})

    def messages(changed):
        result = GateResult("rf", "electrical", "shunt")
        out = antenna.without_shunts(changed, antenna.BOARD, cfg, result)
        return [(f.message, f.where) for f in result.findings], out

    def with_pad(pin, **change):
        return replace(board, pads=[replace(p, **change) if f"{p.ref}.{p.num}" == pin else p for p in board.pads])

    found, out = messages(board)
    assert not found, found
    assert {f"{p.ref}.{p.num}" for p in board.pads} - {f"{p.ref}.{p.num}" for p in out.pads} == {"CW28.1", "CW29.1"}
    for pin in ("CW28.1", "CW29.1"):
        pad, = [p for p in board.pads if f"{p.ref}.{p.num}" == pin]
        away = with_pad(pin, x=pad.x - 6)
        assert messages(away)[0] == [(f"[RF] Tuning pad is not on the {pad.net} feed", pin)]
        like = next(t for t in board.tracks if t.net == pad.net)
        stub = replace(like, a=(pad.x, pad.y), b=(pad.x - 6, pad.y), layer=face)
        assert any("mm of stub on the feed" in m for m, _ in messages(replace(away, tracks=[*board.tracks, stub]))[0]), pin
        assert messages(with_pad(pin, net="GND"))[0]
    for change in ({"CW29": empty}, {"CW29": placed, "CW28": replace(placed, ref="CW28")}):  # the coil left out, the empty place filled
        monkeypatch.setattr(antenna, "parts", lambda pcb, change=change: {**real, **change})
        (message, where), = messages(board)[0]
        assert where == ("CW29.1" if len(change) == 1 else "CW28.1") and "Expected one" in message


def test_antenna_turned_by_180_degrees(monkeypatch):
    """The clearance window is symmetrical enough to reach the edge with its feed side. rf_path accepts that."""
    from dataclasses import replace

    from rea_hardware import routing
    from rea_hardware.gates import GateResult
    from rescope import antenna, frame

    board, real = routing.load(antenna.BOARD), antenna.parts(antenna.BOARD)

    def findings(feet):
        monkeypatch.setattr(frame, "parts", lambda pcb: feet)
        result = GateResult("rf", "electrical", "orientation")
        antenna.orientation(board, antenna.BOARD, "ANT1", result)
        return [f.message for f in result.findings]

    ant = real["ANT1"]
    assert not findings(real)
    x, y, u, v = antenna.profile(antenna.BOARD).window_mm
    edge = frame.Frame.of(antenna.BOARD, "ANT1").board((-.85, 0))
    inward = (edge[0] - ant.x, edge[1] - ant.y)
    step = 1.3 / math.hypot(*inward)
    turned = replace(ant, rot=ant.rot + 180, x=ant.x - inward[0] * step, y=ant.y - inward[1] * step)
    window = frame.Frame.part(turned).box((-.85, -4.05, 2.15, .95))
    assert min(abs(window[1] - y), abs(window[3] - v)) < 1e-6  # the other long side is on the edge now
    assert findings({**real, "ANT1": turned}) == ["[RF] The GND side of the antenna window is not on the board edge"]
    assert findings({**real, "ANT1": replace(ant, rot=ant.rot + 180)})
