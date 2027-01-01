"""tools/jlc_preview.py: no part that may not be turned is left out, pin 1 is where the board has it, and nothing is proven without a record."""
import hashlib
import json
from types import SimpleNamespace

import pytest

import jlc_angles
import jlc_preview as jp
from rea_hardware import kicad

PCB = jp.ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


@pytest.fixture(scope="module")
def parts():
    board = jp.routing.load(PCB)
    x0, y0, *_ = board.outline.bounds
    unfitted = {f.ref for f in kicad.load_board(PCB).footprints if f.dnp}  # CW28: not in the CPL
    fitted = {ref for ref in jp.pin_names(PCB.with_suffix(".kicad_sch")) if ref in board.footprints and ref not in unfitted and not ref.startswith(("H", "TP", "FID")) or ref == "HDMI1"}
    cpl = [dict(Designator=ref, Layer="Top" if board.footprints[ref][3] == "F.Cu" else "Bottom", Rotation=str(board.footprints[ref][2] % 360)) for ref in sorted(fitted & set(board.footprints))]
    return jp.directed(PCB, cpl, PCB.with_suffix(".kicad_sch")), cpl


def test_every_part_with_a_direction_is_listed(parts):
    found, cpl = parts
    refs = {p.ref for p in found}
    assert {"U1", "UD1", "UW1", "U61", "D1", "D2", "D17", "ED8", "ED16", "HDMI1", "J1", "TYPEC1", "XS1", "YW1", "Y3", "ANT1"} <= refs
    assert {p.ref for p in found if p.pads == 2} == {"CP26", "D1", "D2", "D17", "ED8", "ED16", *(f"ED{n}" for n in range(20, 28))}
    assert next(p for p in found if p.ref == "CP26").name == "+"
    left = {r["Designator"] for r in cpl} - refs
    names = jp.pin_names(PCB.with_suffix(".kicad_sch"))
    assert left and all(names[ref][2] in jp.SYMMETRIC for ref in left)


def test_a_new_code_is_listed_until_its_sheet_was_read(parts, monkeypatch):
    """A tantalum in place of a ceramic capacitor keeps its reference letter."""
    real = jp.pin_names(PCB.with_suffix(".kicad_sch"))
    cpl = [r for r in parts[1] if r["Designator"] in ("C41", "R7", "LW1")]
    for code in ("C600583", "C999", ""):
        monkeypatch.setattr(jp, "pin_names", lambda sch, code=code: {ref: (v, n, code) for ref, (v, n, _) in real.items()})  # noqa: B023
        assert {p.ref for p in jp.directed(PCB, cpl, None)} == {"C41", "R7", "LW1"}
    monkeypatch.setattr(jp, "pin_names", lambda sch: real)
    assert not jp.directed(PCB, cpl, None)


def test_every_symmetric_code_has_a_source_and_is_used():
    used = {code for _, _, code in jp.pin_names(PCB.with_suffix(".kicad_sch")).values()}
    assert set(jp.SYMMETRIC) <= used and all(len(source) > 30 for source in jp.SYMMETRIC.values())


@pytest.mark.parametrize("code,names,lands,same", [
    ("C15525", {"1": "~", "2": "~"}, 2, True), ("C15525", {"1": "", "2": ""}, 2, True), ("C2443373", {"1": "K1", "2": "K2"}, 2, True), ("C231329", {"1": "1", "2": "2"}, 2, True),
    ("C600583", {"1": "~", "2": "~"}, 2, False), ("C22624", {"1": "K", "2": "A"}, 2, False), ("", {"1": "~", "2": "~"}, 2, False),
    ("C15525", {"1": "+", "2": "-"}, 2, False), ("C15525", {"1": "K", "2": "A"}, 2, False), ("C15525", {}, 2, False), ("C15525", {"1": "~", "2": "~"}, 4, False)])
def test_symmetric_only_when_known(code, names, lands, same):
    assert jp.symmetric(code, names, {str(n + 1) for n in range(lands)}) is same


def land(num, x, y, ref="U9"):
    box = SimpleNamespace(bounds=(x - .1, y - .1, x + .1, y + .1))
    return SimpleNamespace(ref=ref, num=num, x=x, y=y, geom=lambda: box)


@pytest.mark.parametrize("face,place", [("Top", "upper left"), ("Bottom", "upper right")])
def test_the_bottom_is_seen_mirrored(monkeypatch, face, place):
    """Pin 1 nearest to the connector edge and to the left in the board file: on the left seen from the top, on the right from the bottom."""
    board = SimpleNamespace(footprints={"U9": (0, 0, 0, "")}, outline=SimpleNamespace(bounds=(0, 0, 65, 30)), pads=[land("1", 9, 9), land("2", 9, 11), land("3", 11, 11), land("4", 11, 9)])
    monkeypatch.setattr(jp.routing, "load", lambda pcb: board)
    monkeypatch.setattr(jp, "pin_names", lambda sch: {"U9": ("x", {"1": "IN"}, "C1")})
    p, = jp.directed(None, [dict(Designator="U9", Layer=face, Rotation="0")], None)
    assert p.place == place and p.x == (10 if face == "Top" else 55) and "U9" in jp.table([p]) and 'fill="red"' in jp.picture([p], face, (65, 30))
    with pytest.raises(ValueError):
        jp.directed(None, [dict(Designator="U8", Layer=face, Rotation="0")], None)


def test_open_until_the_record_fits(tmp_path):
    parts = [SimpleNamespace(ref="U1", face="Bottom", code="C5365289"), SimpleNamespace(ref="U2", face="Top", code="C5365290")]
    cpl, bom, record, shot = tmp_path / "c.csv", tmp_path / "b.csv", tmp_path / "r.json", tmp_path / "shot.png"
    cpl.write_text("a")
    bom.write_text("b")
    shot.write_text("p")
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    good = dict(cpl_sha256=sha(cpl), bom_sha256=sha(bom), date="2026-12-31", pictures={"shot.png": sha(shot)}, correct=["U1", "U2"])
    check = lambda: jp.open_points(parts, cpl, bom, record, tmp_path)  # noqa: E731
    assert "OPEN" in check()[0] and "U1" in check()[0] and "U2" in check()[0]
    record.write_text(json.dumps(good))
    assert check() == []
    for change in (dict(cpl_sha256="0"), dict(bom_sha256="0"), dict(bom_sha256=None), dict(correct=["U2"]), dict(correct=["U1"]), dict(pictures={}), dict(pictures={"shot.png": "0"}), dict(pictures={"no.png": "0"})):
        record.write_text(json.dumps(good | change))
        assert len(check()) == 1, change
    record.write_text(json.dumps(good))
    bom.write_text("another part on the same land")
    assert check() == ["OPEN: the preview record is of another BOM"]


# Seen with pin 1 in its place in JLCPCB's assembly preview of 29 Dec 2026: board, part, code, face, KiCad's angle, angle of the CPL
SEEN = """M U1 C5365289 Bottom 90 90
M U8 C2845237 Bottom 270 270
M Y3 C1987384 Bottom 0 180
M U61 C190862 Bottom 0 180
M ED12 C15999 Bottom 180 0
M U10 C2870458 Bottom 90 0
D U10 C2870458 Bottom 0 90
D Q2 C15127 Bottom 0 180
D Q4 C113315 Bottom 180 0"""


@pytest.mark.parametrize("line", SEEN.splitlines())
def test_the_angles_seen_in_the_preview(line):
    _, _, code, face, kicad, cpl = line.split()
    assert jlc_angles.turned(float(kicad), face, code) == float(cpl)


def test_the_rule_of_the_cpl():
    turns = 0, 90, 180, 270
    assert [jlc_angles.turned(k, "Top", "C1") for k in turns] == [0, 90, 180, 270]
    assert [jlc_angles.turned(k, "Bottom", "C1") for k in turns] == [180, 90, 0, 270]
    assert [jlc_angles.cpl_angle(k, "Bottom", "C2870458") for k in turns] == [90, 0, 270, 180]
    assert jlc_angles.turned(22.5, "Bottom", "C1") == 157.5
    for k in turns:  # what the supplier's own drawing must be turned by
        assert jlc_angles.drawing_angle(jlc_angles.turned(k, "Bottom", "C1"), "Bottom") == k == jlc_angles.drawing_angle(k, "Top")


def test_the_half_turn_of_the_antenna():
    """ANT1, Abracon C50311081: JLCPCB's library footprint has the feed where ours has GND. The other angle would connect the feed to GND."""
    from pathlib import Path

    from rea_hardware import sexpr as sx

    # EasyEDA / JLCPCB library, C50311081, ANT-SMD_4P-L1.0-W0.5-P0.50-BL, mm, y down
    theirs = {"1": (-.3, .221), "2": (.299, .221), "3": (.299, -.221), "4": (-.3, -.221)}
    land = sx.load(Path(jlc_angles.__file__).resolve().parents[1] / "hardware/lcsc.pretty/ANT-SMD_4P-L1.0-W0.5_2450AT07A0100001T.kicad_mod")
    ours = {sx.value(p): (sx.num(sx.child(p, "at"), 1), sx.num(sx.child(p, "at"), 2)) for p in sx.children(land, "pad")}
    assert ours.keys() == theirs.keys()
    for face, k in ((f, k) for f in ("Top", "Bottom") for k in (0, 90, 180, 270)):
        flip = -1 if face == "Bottom" else 1

        def off(cpl):
            at = lambda pads, n, angle: complex(pads[n][0], flip * pads[n][1]) * (-1j) ** (angle // 90)  # noqa: E731
            return max(abs(at(ours, n, k) - at(theirs, n, int(jlc_angles.drawing_angle(cpl, face)))) for n in theirs)  # noqa: B023
        right = jlc_angles.cpl_angle(k, face, "C50311081")
        assert right == (jlc_angles.turned(k, face, "C17531353") + 180) % 360 and off(right) < .05
        assert all(off(other) > .5 for other in (0, 90, 180, 270) if other != right)


def test_the_half_turn_of_the_polymer_capacitor():
    """CP26, KEMET T520 C600583: JLCPCB's library footprint has + on the right, ours on the left. The other angle would reverse it on +5V."""
    from pathlib import Path

    from rea_hardware import sexpr as sx

    theirs = {"1": 1.804, "2": -1.804}  # EasyEDA / JLCPCB library, C600583, CAP-SMD_L3.5-W2.8, x in mm; the symbol's plus is at pin 1
    land = sx.load(Path(jlc_angles.__file__).resolve().parents[1] / "hardware/libs/tau_zero.pretty/KEMET_T490_B_3528_21_DensityB.kicad_mod")
    ours = {sx.value(p): sx.num(sx.child(p, "at"), 1) for p in sx.children(land, "pad")}
    assert ours.keys() == theirs.keys() and ours["1"] < 0 < ours["2"]
    for face in ("Top", "Bottom"):
        for k in (0, 90, 180, 270):
            turn = (jlc_angles.drawing_angle(jlc_angles.cpl_angle(k, face, "C600583"), face) - k) % 360
            assert turn == 180 and all(abs(ours[n] + theirs[n]) < .4 for n in ours)
            assert jlc_angles.cpl_angle(k, face, "C600583") == (jlc_angles.turned(k, face, "C696794") + 180) % 360


@pytest.mark.parametrize("face,code", [("Top", "C2870458"), ("bottom", "C5365289"), ("", "C5365289"), ("Bottom", ""), ("Bottom", None)])
def test_no_angle_without_evidence(face, code):
    with pytest.raises(ValueError):
        jlc_angles.cpl_angle(0, face, code)


@pytest.mark.parametrize("ref,code", [("ED11", "C461221"), ("ED30", "C436349")])
def test_a_new_clamp_has_no_angle_until_the_preview_was_seen(ref, code, tmp_path):
    """New codes on h15g. Nobody has seen JLCPCB's drawing of them, so neither the rule nor the preview table nor the export may make up an angle."""
    import review_package

    for face in ("Top", "Bottom"):
        with pytest.raises(ValueError, match=f"{code}.*not proven"):
            jlc_angles.cpl_angle(0, face, code)
        assert "not proven" in next(jp.wrong_angles([SimpleNamespace(ref=ref, face=face, code=code, kicad=0, angle=0)]))
    cpl = tmp_path / "cpl.csv"
    cpl.write_text(f"Designator,Mid X,Mid Y,Layer,Rotation\n{ref},1mm,1mm,Top,0\n")
    with pytest.raises(ValueError, match=f"{ref}.*not proven"):
        review_package.jlc_rule(cpl, [{"Designator": ref, "LCSC Part #": code}])
    assert not cpl.exists()


@pytest.mark.parametrize("code", ["C43716014", "C17531353"])
def test_another_antenna_has_no_angle(code, tmp_path):
    """The written fallback and the antenna before it. ANT1's land looks the same after half a turn, and then the feed is on GND."""
    for face in ("Top", "Bottom"):
        for kicad in (0, 90, 180, 270):
            assert all("not proven" in (said or "") for said in refusals(tmp_path, "ANT1", face, code, kicad)), (face, kicad)
    assert jlc_angles.cpl_angle(270, "Top", "C50311081", "ANT1") == 90


NEW = "C99999999"  # no such part on the board


@pytest.mark.parametrize("ref", ["R7", "C41", "U1", "ANT1"])
def test_a_new_code_has_no_angle_in_rule_check_or_export(ref, tmp_path):
    """A code planted in the BOM, polar or not. JLCPCB's drawings differ from code to code, so one that nobody has proven stops the export."""
    import review_package

    for face in ("Top", "Bottom"):
        with pytest.raises(ValueError, match=f"{NEW}.*not proven"):
            jlc_angles.cpl_angle(0, face, NEW)
        assert "not proven" in next(jp.wrong_angles([SimpleNamespace(ref=ref, face=face, code=NEW, kicad=0, angle=0)]))
    row = {"Designator": ref, "Mid X": "1mm", "Mid Y": "1mm", "Layer": "Top", "Rotation": "0"}
    assert "not proven" in next(review_package.cpl_errors([row], {ref: ("", "", NEW)}, {ref: (1, 1, 0, "Top")}, {}))
    cpl = tmp_path / "cpl.csv"
    cpl.write_text(f"Designator,Mid X,Mid Y,Layer,Rotation\nY3,1mm,1mm,Bottom,0\n{ref},1mm,1mm,Top,0\n")
    with pytest.raises(ValueError, match=f"{ref}.*not proven"):
        review_package.jlc_rule(cpl, [{"Designator": "Y3", "LCSC Part #": "C1987384"}, {"Designator": ref, "LCSC Part #": NEW}])
    assert not cpl.exists()


def test_every_code_of_the_bom_is_proven_or_refused():
    """One list each, and no code of the board beside them. The lists name no code that is not on the board."""
    names = jp.pin_names(PCB.with_suffix(".kicad_sch"))
    used = {code for _, _, code in names.values()} - {""}
    seen, equal, refused, owner = set(jlc_angles.SEEN), set(jlc_angles.SYMMETRIC), set(jlc_angles.NOT_SEEN), set(jlc_angles.OWNER)
    assert seen | equal | refused | owner == used
    assert not seen & equal and not seen & refused and not owner & (seen | equal | refused)
    for code in used - owner:
        if code in refused:  # also when its two ends are equal: JLCPCB's drawing may still lie a quarter turn off
            with pytest.raises(ValueError, match="not proven"):
                jlc_angles.cpl_angle(0, "Top", code)
        else:
            jlc_angles.cpl_angle(0, "Bottom", code)
    assert refused == {"C461221", "C436349"}


TF1 = "C49260564"


def refusals(tmp_path, ref, face, code, kicad):
    """What the rule, the check of the preview and the export say to one part. None where there is an angle."""
    import review_package

    def said(call):
        try:
            return call()
        except ValueError as exc:
            return str(exc)
    angle = jlc_angles.turned(kicad, face, code)
    cpl = tmp_path / "cpl.csv"
    cpl.write_text(f"Designator,Mid X,Mid Y,Layer,Rotation\n{ref},1mm,1mm,{face},{kicad}\n")
    row = {"Designator": ref, "Mid X": "1mm", "Mid Y": "1mm", "Layer": face, "Rotation": str(angle)}
    out = [said(lambda: jlc_angles.cpl_angle(kicad, face, code, ref) and None), next(jp.wrong_angles([SimpleNamespace(ref=ref, face=face, code=code, kicad=kicad, angle=angle)]), None),
           next(review_package.cpl_errors([row], {ref: ("", "", code)}, {ref: (1, 1, kicad, face)}, {}), None), said(lambda: review_package.jlc_rule(cpl, [{"Designator": ref, "LCSC Part #": code}]))]
    assert cpl.exists() is (out[3] is None)
    return out


def test_the_owner_accepted_one_part_at_one_angle(tmp_path):
    """Question 6 of the third letter, his point C of 1 Jan: TF1 with C49260564. Nobody has seen its angle."""
    import review_package

    assert set(jlc_angles.OWNER) == {TF1}
    assert refusals(tmp_path, "TF1", "Top", TF1, 90) == [None] * 4
    assert review_package.table(tmp_path / "cpl.csv")[0]["Rotation"] == "90.0"
    for ref, face, code, kicad in (("TF2", "Top", TF1, 90), ("", "Top", TF1, 90), ("TF1", "Top", "C43716014", 90), ("TF1", "Top", TF1, 0), ("TF1", "Top", TF1, 180), ("TF1", "Top", TF1, 270),
                                   ("TF1", "Top", TF1, 91), ("TF1", "Bottom", TF1, 90), ("ED11", "Bottom", "C461221", 90), ("ED30", "Bottom", "C436349", 90)):
        assert all("not proven" in (said or "") for said in refusals(tmp_path, ref, face, code, kicad)), (ref, face, code, kicad)
    with pytest.raises(ValueError, match="not proven"):  # nobody said which part it is
        jlc_angles.cpl_angle(90, "Top", TF1)


def test_without_his_words_in_the_brief_tf1_is_refused(tmp_path, monkeypatch):
    text = jlc_angles.BRIEF.read_text()
    words = jlc_angles.OWNER[TF1].words
    head = "## Owner decisions, 1 Jan\n"
    assert text.count(words) == 1 and text.count(head) == 1 and TF1 in words and "accepted" in words
    brief = tmp_path / "BRIEF.md"
    monkeypatch.setattr(jlc_angles, "BRIEF", brief)
    for other in (text.replace(words, ""), text.replace(words, words.replace("accepted", "not accepted")), text.replace(words, "").replace(head, words + "\n\n" + head), text.replace(head, "## Ideas\n"), None):
        brief.unlink(missing_ok=True)
        if other is not None:
            brief.write_text(other)
        assert all("not proven" in (said or "") for said in refusals(tmp_path, "TF1", "Top", TF1, 90))
    brief.write_text(text)
    assert refusals(tmp_path, "TF1", "Top", TF1, 90) == [None] * 4


def test_accepted_by_the_owner_is_not_seen(tmp_path):
    """The row of the preview stays red for TF1, also if somebody enters it as seen. Then its code belongs in SEEN."""
    cpl, bom, record, shot = (tmp_path / n for n in ("c.csv", "b.csv", "r.json", "s.png"))
    for path in (cpl, bom, shot):
        path.write_text(path.name)
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()  # noqa: E731
    record.write_text(json.dumps(dict(cpl_sha256=sha(cpl), bom_sha256=sha(bom), pictures={"s.png": sha(shot)}, correct=["TF1", "U1"])))
    parts = [SimpleNamespace(ref="U1", code="C5365289"), SimpleNamespace(ref="TF1", code=TF1)]
    assert jp.open_points(parts, cpl, bom, record, tmp_path) == ["OPEN: TF1 (C49260564): accepted by the owner, not seen"]
    assert jp.open_points(parts[:1], cpl, bom, record, tmp_path) == []
    record.unlink()
    assert "OPEN: TF1 (C49260564): accepted by the owner, not seen" in jp.open_points(parts, cpl, bom, record, tmp_path)


def test_parts_without_a_drawing_are_in_the_look_after_the_order():
    """JLCPCB has no footprint for these codes, so no preview shows whether they lie a quarter turn off. Every part with one of them is named."""
    names = jp.pin_names(PCB.with_suffix(".kicad_sch"))
    refs = {ref for ref, (_, _, code) in names.items() if code in ("C5122469", "C24383011", "C851667", TF1)}
    assert refs == {"LP1", "LP2", "LP3", "L2", "RE2", "TF1"}
    read = lambda path, start, end: (t := (jp.ROOT / path).read_text())[(i := t.index(start)):t.index(end, i)]  # noqa: E731
    for text in (read("README.md", "5. Choose **Confirm Parts Placement", "\n6. "), read("docs/rescope/CHECKLIST.md", "- [ ] R9.01", "\n")):
        assert all(ref in text for ref in refs) and "end caps" in text


def test_what_was_seen_is_what_the_record_of_the_preview_says():
    """docs/fab/preview-h15f-trial.md, 1 Jan 2027, by reference. ANT1 came with a second upload. TF1 has no picture."""
    import re

    text = (jp.ROOT / "docs/fab/preview-h15f-trial.md").read_text()
    names = jp.pin_names(PCB.with_suffix(".kicad_sch"))
    row = lambda start: set(re.findall(r"\b[A-Z]+[0-9]+\b", next(line for line in text.splitlines() if line.startswith("| " + start)).split("|")[2].split(":")[0]))  # noqa: E731
    marked = {names[ref][2] for ref in row("JLCPCB's own mark agrees") - {"ED11", "ED12"}}  # other codes on h15f
    later = {names[ref][2] for ref in row("**Seen in a second upload") & names.keys()}
    oneway = {names[ref][2] for ref in row("No single pin 1 mark")}
    assert len(marked) == 22 and len(oneway) == 2 and later == {"C50311081"}
    by = lambda how: {code for code, (kind, date, _) in jlc_angles.SEEN.items() if kind == how and date == "1 Jan 2027"}  # noqa: E731
    assert by("mark") == marked | later and by("one way") == oneway
    assert by("equal ends") == {names[ref][2] for ref in ("ED20", "ED8", "DP40")}
    assert all(date == "1 Jan 2027" for _, date, _ in jlc_angles.SEEN.values())


def test_only_the_supply_clamp_has_a_direction():
    """Nexperia p2, table 2: both pins are cathodes, the diode is bidirectional. TI table 4-1: pin 1 is the line."""
    assert jp.symmetric("C461221", {"1": "1", "2": "2"}, {"1", "2"})
    assert not jp.symmetric("C436349", {"1": "IO", "2": "GND"}, {"1", "2"}) and "C436349" not in jp.SYMMETRIC


def test_a_cpl_that_does_not_follow_the_rule_is_refused():
    """The files uploaded first had KiCad's angle on the bottom."""
    part = lambda ref, face, code, kicad, angle: SimpleNamespace(ref=ref, face=face, code=code, kicad=kicad, angle=angle)  # noqa: E731
    good = [part("U1", "Top", "C5365289", 90, 90), part("Y3", "Bottom", "C1987384", 0, 180), part("U10", "Bottom", "C2870458", 0, 90),
            part("ED20", "Top", "C970028", 0, 270), part("ED21", "Bottom", "C970028", 180, 270)]
    assert not list(jp.wrong_angles(good))
    for at in range(1, 5):
        rows = [SimpleNamespace(**vars(p)) for p in good]
        rows[at].angle = rows[at].kicad
        assert [e.split(":")[0] for e in jp.wrong_angles(rows)] == [rows[at].ref]
    assert len(list(jp.wrong_angles([part("U10", "Top", "C2870458", 0, 0)]))) == 1


def test_the_table_of_the_parts_without_a_mark_follows_the_rule():
    text = (jp.ROOT / "docs/fab/jlc-orientation.md").read_text()
    rows = [line.strip("| ").split(" | ") for line in text.splitlines() if line[:4] in ("| M ", "| D ")]
    assert {(r[0], ref) for r in rows for ref in r[1].split(", ")} == {(b, ref) for b in "MD" for ref in ("TF1", "DP40", "HDMI1", *(f"ED{n}" for n in range(20, 28)))}
    for _, _, code, face, k, best, off, other, _ in rows:
        assert jlc_angles.turned(int(k), face, code) == int(best) and float(off) < .02 < .2 < float(other)
    assert "docs/fab/jlc-orientation.md" in jlc_angles.__doc__
