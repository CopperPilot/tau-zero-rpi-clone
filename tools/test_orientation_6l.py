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
        assert number in {"1", "A1"}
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
        assert set(nearby) == {*(f"Net-(U2-LX{i})" for i in (1, 2, 3)), "/Wi-Fi BT AP6212/WL_BUCK_LX"}
        assert profile["isolation"]["minimum_mm"] >= .15 and profile["isolation"]["review_mm"] == .5
        # Preserve the measured improvement. These are engineering regression
        # budgets on this layout, independent of the actual receiver noise floor.
        assert min(a["gap_mm"] for a in nearby.values()) >= .26
        assert sum(a["nearby_length_mm"] for a in nearby.values()) <= 2.23


def test_tuning_pad_must_sit_on_the_feed(monkeypatch):
    """CW28 is the only extra RF_LINE land, and only while it is unfitted and has no stub."""
    from dataclasses import replace

    from rea_hardware import routing
    from rea_hardware.gates import GateResult
    from rescope import antenna

    cfg, board = antenna.profile(antenna.BOARD), routing.load(antenna.BOARD)
    pad, = [p for p in board.pads if f"{p.ref}.{p.num}" == "CW28.1"]
    track = next(t for t in board.tracks if t.net == cfg.line and t.a != t.b)

    def messages(moved):
        result = GateResult("rf", "electrical", "shunt")
        rest = [p for p in board.pads if p is not pad]
        out = antenna.without_shunts(replace(board, pads=[*rest, moved]), antenna.BOARD, cfg, result)
        assert out.pads == rest
        return [f.message for f in result.findings]

    layer = antenna.parts(antenna.BOARD)["ANT1"].layer
    on = replace(pad, x=track.a[0], y=track.a[1], layers=[layer])
    assert not messages(on)
    assert messages(replace(on, x=track.a[0] + 50)) and messages(replace(on, net="GND"))
    fitted = {ref: replace(f, attrs=[], fields={}) if ref == "CW28" else f for ref, f in antenna.parts(antenna.BOARD).items()}
    monkeypatch.setattr(antenna, "parts", lambda pcb: fitted)
    assert messages(on)
