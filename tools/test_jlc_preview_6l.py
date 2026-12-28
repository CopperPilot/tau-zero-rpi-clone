"""tools/jlc_preview.py: no part that may not be turned is left out, pin 1 is where the board has it, and nothing is proven without a record."""
import hashlib
import json
from types import SimpleNamespace

import pytest

import jlc_preview as jp

PCB = jp.ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


@pytest.fixture(scope="module")
def parts():
    board = jp.routing.load(PCB)
    x0, y0, *_ = board.outline.bounds
    fitted = {ref for ref in jp.pin_names(PCB.with_suffix(".kicad_sch")) if ref in board.footprints and not ref.startswith(("H", "TP", "FID")) or ref == "HDMI1"}
    cpl = [dict(Designator=ref, Layer="Top" if board.footprints[ref][3] == "F.Cu" else "Bottom", Rotation=str(board.footprints[ref][2] % 360)) for ref in sorted(fitted & set(board.footprints))]
    return jp.directed(PCB, cpl, PCB.with_suffix(".kicad_sch")), cpl


def test_every_part_with_a_direction_is_listed(parts):
    found, cpl = parts
    refs = {p.ref for p in found}
    assert {"U1", "UD1", "UW1", "U61", "D1", "D2", "D17", "ED8", "HDMI1", "J1", "TYPEC1", "XS1", "YW1", "Y3", "ANT1"} <= refs
    left = {r["Designator"] for r in cpl} - refs
    assert left and all(jp.PASSIVE.match(ref) or ref in {"SW1", "SW2", "ED2", "ED3", "ED4", "ED13", "ED14"} for ref in left), left


@pytest.mark.parametrize("ref,names,lands,same", [("R1", {}, 2, True), ("CP26", {}, 2, True), ("D1", {"1": "K", "2": "A"}, 2, False), ("ED3", {"1": "K1", "2": "K2"}, 2, True),
                                                  ("D9", {}, 2, False), ("L1", {}, 4, False), ("U1", {}, 2, False)])
def test_symmetric_only_when_known(ref, names, lands, same):
    assert jp.symmetric(ref, names, {str(n + 1) for n in range(lands)}) is same


def land(num, x, y, ref="U9"):
    box = SimpleNamespace(bounds=(x - .1, y - .1, x + .1, y + .1))
    return SimpleNamespace(ref=ref, num=num, x=x, y=y, geom=lambda: box)


@pytest.mark.parametrize("face,place", [("Top", "upper left"), ("Bottom", "upper right")])
def test_the_bottom_is_seen_mirrored(monkeypatch, face, place):
    """Pin 1 nearest to the connector edge and to the left in the board file: on the left seen from the top, on the right from the bottom."""
    board = SimpleNamespace(outline=SimpleNamespace(bounds=(0, 0, 65, 30)), pads=[land("1", 9, 9), land("2", 9, 11), land("3", 11, 11), land("4", 11, 9)])
    monkeypatch.setattr(jp.routing, "load", lambda pcb: board)
    monkeypatch.setattr(jp, "pin_names", lambda sch: {"U9": ("x", {"1": "IN"})})
    p, = jp.directed(None, [dict(Designator="U9", Layer=face, Rotation="0")], None)
    assert p.place == place and p.x == (10 if face == "Top" else 55) and "U9" in jp.table([p]) and 'fill="red"' in jp.picture([p], face, (65, 30))
    with pytest.raises(ValueError):
        jp.directed(None, [dict(Designator="U8", Layer=face, Rotation="0")], None)


def test_open_until_the_record_fits(tmp_path):
    parts = [SimpleNamespace(ref="U1", face="Bottom"), SimpleNamespace(ref="U2", face="Top")]
    cpl, record, shot = tmp_path / "c.csv", tmp_path / "r.json", tmp_path / "shot.png"
    cpl.write_text("a")
    shot.write_text("p")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    good = dict(cpl_sha256=sha(cpl), date="2026-12-31", rule="180-K", pictures={"shot.png": sha(shot)}, correct=["U1", "U2"])
    check = lambda: jp.open_points(parts, cpl, record, tmp_path)  # noqa: E731
    assert check()[0] == "K" and "OPEN" in check()[1][0] and "U1" in check()[1][0]
    record.write_text(json.dumps(good))
    assert check() == ("180-K", [])
    for change in (dict(cpl_sha256="0"), dict(correct=["U2"]), dict(correct=["U1"]), dict(pictures={}), dict(pictures={"shot.png": "0"}), dict(pictures={"no.png": "0"})):
        record.write_text(json.dumps(good | change))
        assert len(check()[1]) == 1, change
    record.write_text(json.dumps(good | dict(rule="?")))
    with pytest.raises(ValueError):
        check()


def test_rules():
    assert [[rule(k) for rule in jp.RULES.values()] for k in (0, 90, 180, 270)] == [[0, 180, 180], [90, 90, 270], [180, 0, 0], [270, 270, 90]]
