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
    assert {p.ref for p in found if p.pads == 2} == {"CP26", "D1", "D2", "D17", "ED8", *(f"ED{n}" for n in range(20, 28))}
    assert next(p for p in found if p.ref == "CP26").name == "+"
    left = {r["Designator"] for r in cpl} - refs
    names = jp.pin_names(PCB.with_suffix(".kicad_sch"))
    assert left and all(names[ref][2] in jp.SYMMETRIC for ref in left)


def test_a_new_code_is_listed_until_its_sheet_was_read(parts, monkeypatch):
    """A tantalum in place of a ceramic capacitor keeps its reference letter."""
    real = jp.pin_names(PCB.with_suffix(".kicad_sch"))
    cpl = [r for r in parts[1] if r["Designator"] in ("C41", "R7", "LW1")]
    for code in ("C696794", "C999", ""):
        monkeypatch.setattr(jp, "pin_names", lambda sch, code=code: {ref: (v, n, code) for ref, (v, n, _) in real.items()})  # noqa: B023
        assert {p.ref for p in jp.directed(PCB, cpl, None)} == {"C41", "R7", "LW1"}
    monkeypatch.setattr(jp, "pin_names", lambda sch: real)
    assert not jp.directed(PCB, cpl, None)


def test_every_symmetric_code_has_a_source_and_is_used():
    used = {code for _, _, code in jp.pin_names(PCB.with_suffix(".kicad_sch")).values()}
    assert set(jp.SYMMETRIC) <= used and all(len(source) > 30 for source in jp.SYMMETRIC.values())


@pytest.mark.parametrize("code,names,lands,same", [
    ("C15525", {"1": "~", "2": "~"}, 2, True), ("C15525", {"1": "", "2": ""}, 2, True), ("C2443373", {"1": "K1", "2": "K2"}, 2, True), ("C231329", {"1": "1", "2": "2"}, 2, True),
    ("C696794", {"1": "~", "2": "~"}, 2, False), ("C22624", {"1": "K", "2": "A"}, 2, False), ("", {"1": "~", "2": "~"}, 2, False),
    ("C15525", {"1": "+", "2": "-"}, 2, False), ("C15525", {"1": "K", "2": "A"}, 2, False), ("C15525", {}, 2, False), ("C15525", {"1": "~", "2": "~"}, 4, False)])
def test_symmetric_only_when_known(code, names, lands, same):
    assert jp.symmetric(code, names, {str(n + 1) for n in range(lands)}) is same


def land(num, x, y, ref="U9"):
    box = SimpleNamespace(bounds=(x - .1, y - .1, x + .1, y + .1))
    return SimpleNamespace(ref=ref, num=num, x=x, y=y, geom=lambda: box)


@pytest.mark.parametrize("face,place", [("Top", "upper left"), ("Bottom", "upper right")])
def test_the_bottom_is_seen_mirrored(monkeypatch, face, place):
    """Pin 1 nearest to the connector edge and to the left in the board file: on the left seen from the top, on the right from the bottom."""
    board = SimpleNamespace(outline=SimpleNamespace(bounds=(0, 0, 65, 30)), pads=[land("1", 9, 9), land("2", 9, 11), land("3", 11, 11), land("4", 11, 9)])
    monkeypatch.setattr(jp.routing, "load", lambda pcb: board)
    monkeypatch.setattr(jp, "pin_names", lambda sch: {"U9": ("x", {"1": "IN"}, "C1")})
    p, = jp.directed(None, [dict(Designator="U9", Layer=face, Rotation="0")], None)
    assert p.place == place and p.x == (10 if face == "Top" else 55) and "U9" in jp.table([p]) and 'fill="red"' in jp.picture([p], face, (65, 30))
    with pytest.raises(ValueError):
        jp.directed(None, [dict(Designator="U8", Layer=face, Rotation="0")], None)


def test_open_until_the_record_fits(tmp_path):
    parts = [SimpleNamespace(ref="U1", face="Bottom"), SimpleNamespace(ref="U2", face="Top")]
    cpl, bom, record, shot = tmp_path / "c.csv", tmp_path / "b.csv", tmp_path / "r.json", tmp_path / "shot.png"
    cpl.write_text("a")
    bom.write_text("b")
    shot.write_text("p")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    good = dict(cpl_sha256=sha(cpl), bom_sha256=sha(bom), date="2026-12-31", rule="180-K", pictures={"shot.png": sha(shot)}, correct=["U1", "U2"])
    check = lambda: jp.open_points(parts, cpl, bom, record, tmp_path)  # noqa: E731
    assert check()[0] == "K" and "OPEN" in check()[1][0] and "U1" in check()[1][0]
    record.write_text(json.dumps(good))
    assert check() == ("180-K", [])
    for change in (dict(cpl_sha256="0"), dict(bom_sha256="0"), dict(bom_sha256=None), dict(correct=["U2"]), dict(correct=["U1"]), dict(pictures={}), dict(pictures={"shot.png": "0"}), dict(pictures={"no.png": "0"})):
        record.write_text(json.dumps(good | change))
        assert len(check()[1]) == 1, change
    record.write_text(json.dumps(good))
    bom.write_text("another part on the same land")
    assert check()[1] == ["OPEN: the preview record is of another BOM"]
    record.write_text(json.dumps(good | dict(rule="?")))
    with pytest.raises(ValueError):
        check()


def test_rules():
    assert [[rule(k) for rule in jp.RULES.values()] for k in (0, 90, 180, 270)] == [[0, 180, 180], [90, 90, 270], [180, 0, 0], [270, 270, 90]]
