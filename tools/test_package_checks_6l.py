"""tools/review_package.py: every check of an export must find a planted fault. No export is made here."""
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

import pytest

import review_package as rp
from test_hard_constraints_6l import moved

SCH = rp.ROOT / "hardware" / f"{rp.SLUG}.kicad_sch"
WHEN = datetime(2026, 12, 28, 10, 0, tzinfo=timezone.utc)
PARTS = {"C1": ("100nF", "C_0201", "C85923"), "C2": ("100nF", "C_0201", "C85923"), "U1": ("H616", "BGA", "C5365289")}
BOM = [{"Comment": "100nF", "Designator": "C1,C2", "Footprint": "C_0201", "LCSC Part #": "C85923"},
       {"Comment": "H616", "Designator": "U1", "Footprint": "BGA", "LCSC Part #": "C5365289"}]
PLACES = {"C1": (120.0, -100.0, 90.0, "Top"), "C2": (121.0, -100.0, 0.0, "Bottom"), "U1": (140.0, -105.0, 270.0, "Top"), "TP1": (1.0, -1.0, 0.0, "Top")}


def cpl():
    return [{"Designator": r, "Mid X": f"{x:.4f}mm", "Mid Y": f"{y:.4f}mm", "Layer": f, "Rotation": f"{(180 - a) % 360 if f == 'Bottom' else a:.1f}"}
            for r, (x, y, a, f) in PLACES.items() if r != "TP1"]


def test_bom_faults():
    assert list(rp.bom_errors(BOM, PARTS)) == []

    def bad(row, key, value):
        rows = copy.deepcopy(BOM)
        rows[row][key] = value
        return list(rp.bom_errors(rows, PARTS))

    assert "C2 is missing" in bad(0, "Designator", "C1")[0]
    assert "C1 is 2 times" in bad(1, "Designator", "U1,C1")[-1]
    assert "TP1 is not a fitted" in bad(1, "Designator", "U1,TP1")[0]
    for key in ("LCSC Part #", "Footprint", "Comment"):
        assert len(bad(1, key, "other")) == 1 and bad(1, key, "")
    assert list(rp.bom_errors(BOM, {**PARTS, "U1": ("H616", "BGA", "")}))  # no code in the schematic is no match


def test_cpl_faults():
    assert list(rp.cpl_errors(cpl(), PARTS, PLACES, {})) == []
    for key, value in {"Mid X": "120.0100mm", "Mid Y": "100.0000mm", "Layer": "Bottom", "Rotation": "270.0", "Designator": "TP1"}.items():
        rows = cpl()
        rows[0][key] = value
        assert list(rp.cpl_errors(rows, PARTS, PLACES, {})), key
    assert "missing" in next(rp.cpl_errors(cpl()[1:], PARTS, PLACES, {}))
    assert "2 times" in next(rp.cpl_errors([*cpl(), cpl()[0]], PARTS, PLACES, {}))
    assert list(rp.cpl_errors(cpl(), PARTS, PLACES, {"U1": 0}))  # the supplier's angle goes before that of KiCad


def test_schematic_parts_are_those_to_fit():
    parts = rp.schematic_parts(SCH)
    assert len(parts) > 200 and parts["U1"][2] == "C5365289" and all(code for _, _, code in parts.values())
    assert not [r for r in parts if r.startswith("TP")] and "CW28" not in parts and parts["CW29"][2] == "C1329438"


def test_a_part_that_changed_its_face_or_is_unknown(tmp_path):
    """The record is for one layout. The face comes from the board, any other difference stays an error."""
    (tmp_path / "rea").mkdir()
    pcb = rp.ROOT / "hardware" / f"{rp.SLUG}.kicad_pcb"
    record = tmp_path / "rea" / f"{rp.SLUG}.jlc-pads.json"
    item = json.loads((rp.ROOT / "rea" / record.name).read_text())["C190862"]
    good = {"C190862": item}
    record.write_text(json.dumps({"C190862": {**item, "bottom_refs": []}}))
    angles, problems = rp.supplier_angles(tmp_path, pcb)
    assert set(angles) == {"U61"} and not problems
    for change in ({"lcsc": "C1"}, {"refs": ["U61", "U99"]}, {"pads": {**item["pads"], "1": [9.0, 9.0]}}):
        record.write_text(json.dumps({"C190862": {**good["C190862"], **change}}))
        angles, problems = rp.supplier_angles(tmp_path, pcb)
        assert not angles and len(problems) == 1


GERBER = b"%TF.CreationDate,2026-12-18T12:58:55+05:30*%\nG04 Created by KiCad (PCBNEW 10.0) date 2026-12-18 12:58:55*\nX1232026Y442020D01*\n" + b"X1Y1D02*\n" * 9
DRILL = b"; DRILL file KiCad 10.0 date 2026-12-28T21:24:37\n; #@! TF.CreationDate,2026-12-28T21:24:37+05:30\n; #@! TF.FileFunction,Plated,1,6,PTH\n"


@pytest.fixture
def package(tmp_path):
    gerbers = tmp_path / "gerbers"
    gerbers.mkdir()
    for name in rp.PLOTS:
        (gerbers / name).write_bytes(DRILL.replace(b"PTH", b"NPTH") if "NPTH" in name else DRILL if name.endswith("drl") else GERBER)
    rp.set_dates(gerbers, WHEN)
    (gerbers / rp.TABLE).write_text("Layer Width Impedance\n" * 5)
    archive = tmp_path / "a.zip"
    rp.pack(archive, gerbers.iterdir(), WHEN)
    return gerbers, archive


def test_zip_faults(package):
    gerbers, archive = package
    assert list(rp.zip_errors(archive, gerbers)) == []

    def bad(change):
        files = {p.name: p.read_bytes() for p in gerbers.iterdir()}
        change(files)
        with zipfile.ZipFile(archive, "w") as z:
            for name, data in files.items():
                z.writestr(name, data)
        return list(rp.zip_errors(archive, gerbers))

    name = f"{rp.SLUG}-In2_Cu.g2"
    assert "missing" in bad(lambda f: f.pop(name))[0]
    assert "missing" in bad(lambda f: f.pop(rp.TABLE))[0]
    assert "belong" in bad(lambda f: f.update({f"{rp.SLUG}-In5_Cu.g5": b"x" * 99}))[0]
    assert "differs" in bad(lambda f: f.update({name: f[name] + b"X"}))[0]
    drill = f"{rp.SLUG}-PTH.drl"
    (gerbers / drill).write_bytes((gerbers / drill).read_bytes().replace(b"1,6,PTH", b"1,2,PTH"))
    assert "through" in bad(lambda f: None)[0]
    (gerbers / name).write_bytes(b"")
    assert any("empty" in e for e in bad(lambda f: None))


def test_only_dates_are_changed(package, tmp_path):
    gerbers, _ = package
    text = (gerbers / f"{rp.SLUG}-F_Cu.gtl").read_bytes()
    assert text == GERBER.replace(b"2026-12-18T12:58:55+05:30", b"2026-12-28T10:00:00Z").replace(b"2026-12-18 12:58:55", b"2026-12-28T10:00:00Z")
    lone = tmp_path / "lone"
    lone.mkdir()
    (lone / "x.gtl").write_bytes(b"X1Y1D01*")
    with pytest.raises(ValueError):
        rp.set_dates(lone, WHEN)


def test_zips_do_not_depend_on_time_or_order(package, tmp_path):
    gerbers, archive = package
    (gerbers / f"{rp.SLUG}-F_Cu.gtl").touch()
    rp.pack(tmp_path / "b.zip", reversed(sorted(gerbers.iterdir())), WHEN)
    assert rp.sha(archive) == rp.sha(tmp_path / "b.zip")


def test_different_exports_are_named(tmp_path):
    for name in "ab":
        (tmp_path / name).mkdir()
        (tmp_path / name / "x.step").write_text("1")
    assert rp.differences(tmp_path / "a", tmp_path / "b") == []
    (tmp_path / "b/x.step").write_text("2")
    (tmp_path / "b/y").write_text("2")
    assert rp.differences(tmp_path / "a", tmp_path / "b") == ["x.step differs", "y differs"]


def test_packed_bytes_are_no_address(tmp_path):
    """Run 2 of the rehearsal stopped at 'h@gsx.eA' inside the packed Gerbers."""
    with zipfile.ZipFile(tmp_path / "g.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("a.gbr", "G04 plain*" * 9)
        z.writestr("b.gbr", "X1Y2D03*" * 9)
        spots = [i.header_offset + 30 + len(i.filename) for i in z.infolist()]
        sizes = [i.compress_size for i in z.infolist()]
    raw, frame = (tmp_path / "g.zip").read_bytes(), rp.zip_frame(tmp_path / "g.zip")
    assert len(raw) == len(frame) and frame.count(b"a.gbr") == 2
    for at, size in zip(spots, sizes):
        assert any(raw[at:at + size]) and not any(frame[at:at + size])


def test_names_and_paths_are_found(tmp_path):
    folder = tmp_path / "fab"
    folder.mkdir()
    (folder / "bom.csv").write_text("Comment\n100nF\n")
    assert list(rp.privacy_errors(folder, {"jane.doe"})) == []
    for text in ("by Jane.Doe", "/home/x/board", "see /media/disk/a", "C:\\Users\\x", "x.y@example.com"):
        (folder / "bom.csv").write_text(text)
        assert list(rp.privacy_errors(folder, {"jane.doe"})), text
        (folder / "bom.csv").write_text("")
        with zipfile.ZipFile(folder / "g.zip", "w") as z:
            z.writestr("a.gbr", text)
        assert list(rp.privacy_errors(folder, {"jane.doe"})), text
        (folder / "g.zip").unlink()
    for where in ("name", "comment", "between"):  # not only in the unpacked files
        with zipfile.ZipFile(folder / "g.zip", "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("x.y@example.com" if where == "name" else "a.gbr", "G04 plain*" * 9)
            z.comment = b"x.y@example.com" if where == "comment" else b""
        if where == "between":
            (folder / "g.zip").write_bytes(b"x.y@example.com " + (folder / "g.zip").read_bytes())
        assert list(rp.privacy_errors(folder, {"jane.doe"})), where
    words = rp.private_words()
    assert words and all(len(w) > 3 for w in words)


def test_a_stale_fill_and_moved_copper_are_told_apart(tmp_path):
    text = '(kicad_pcb (segment (width {w})) (zone (net 1) (filled_polygon (layer "F.Cu") (pts (xy 0 {y})))))'
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_text(text.format(w=1, y=1))
    for w, y, want in ((1, 1, 0), (1, 2, 1), (2, 1, 1), (2, 2, 2)):
        b.write_text(text.format(w=w, y=y))
        assert len(list(rp.refill_changes(a, b))) == want


def test_a_crash_or_a_failure_is_no_pass():
    rep = rp.Report()
    rep.run("fine", list)
    rep.run("crash", lambda: 1 / 0)
    rep.run("late crash", lambda: (1 // n for n in (1, 0)))
    rep.add("found", ["x"])
    assert rep.failed == ["crash", "late crash", "found"]


def test_the_output_may_not_go_into_the_repository(tmp_path):
    with pytest.raises(ValueError):
        rp.build(rp.ROOT / "fab")
    with pytest.raises(FileExistsError):
        rp.build(tmp_path)


STEP = """#1 = PRODUCT('a;#9','','',());
#9 = MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({items}),#2);
{records}ENDSEC;
END-ISO-10303-21;
"""


def step(faces, start=10):
    """Colour records for {face: colour} in the order given, numbered as KiCad does."""
    items, records, n = [], "", start
    for face, colour in faces:
        items.append(f"#{n}")
        records += f"#{n} = STYLED_ITEM('color',\n  (#{n + 1}),#{face});\n#{n + 1} = COLOUR_RGB('',{colour});\n"
        n += 2
    return STEP.format(items=",".join(items), records=records)


def test_the_order_of_step_colours_does_not_matter_but_their_content_does():
    faces = [(3, "1.,0.,0."), (4, "0.,1.,0."), (5, "1.,0.,0.")]
    one = rp.sort_step_styles(step(faces))
    assert one == rp.sort_step_styles(step(faces[::-1])) == rp.sort_step_styles(one)
    assert one.count("STYLED_ITEM(") == 3 and one.count("COLOUR_RGB(") == 2 and one.startswith("#1 = PRODUCT('a;#9'")
    assert one != rp.sort_step_styles(step([(3, "1.,0.,0."), (4, "0.,1.,0."), (5, "0.,1.,0.")]))
    assert one != rp.sort_step_styles(step([(3, "1.,0.,0."), (4, "0.,1.,0."), (6, "1.,0.,0.")]))
    for broken in (step(faces).replace("ENDSEC", "garbage\nENDSEC"), step(faces).replace("MECHANICAL", "OTHER")):
        with pytest.raises(ValueError):
            rp.sort_step_styles(broken)


def test_mask_webs_are_judged_on_the_zip_of_the_same_board(tmp_path):
    """With plots of the same board the gate passes. A part that moved after the plot is what it reported for the old zip in fab/."""
    for name in ("hardware", "rea"):
        shutil.copytree(rp.ROOT / name, tmp_path / name)
    pcb, plots = tmp_path / f"hardware/{rp.SLUG}.kicad_pcb", tmp_path / "plots"
    done = rp.kicad.run_cli("pcb", "export", "gerbers", "--layers", "F.Mask,B.Mask,F.Paste,B.Paste", "-o", f"{plots}/", str(pcb))
    assert done.returncode == 0, done.stderr
    (tmp_path / "fab").mkdir()
    with zipfile.ZipFile(tmp_path / f"fab/{rp.SLUG}-gerbers.zip", "w") as z:
        for path in plots.glob("*.g*"):
            z.write(path, path.name)
    assert list(rp.mask_errors(tmp_path)) == []
    pcb.write_text(moved(pcb.read_text(), "ED7", .05))
    assert any("ED7 mask differs" in e for e in rp.mask_errors(tmp_path))
    next((tmp_path / "fab").glob("*-gerbers.zip")).unlink()
    assert list(rp.mask_errors(tmp_path))


def test_a_mask_gate_that_measured_nothing_is_no_pass(tmp_path, monkeypatch):
    for status, sides in (("SKIP", {}), ("PASS", {}), ("PASS", {"F": 1})):
        monkeypatch.setattr(rp, "run_gates", lambda *a, **k: dict(results=[dict(status=status, findings=[], metrics=dict(mask_web=dict(sides=sides)))]))
        assert list(rp.mask_errors(tmp_path))


def test_the_exported_cpl_gets_the_angles_of_the_preview(tmp_path):
    path = tmp_path / "c.csv"
    head = "Designator,Mid X,Mid Y,Layer,Rotation\n"
    path.write_text(head + "U1,1.0000mm,-1.0000mm,Bottom,90.0\nUD1,1.0000mm,-1.0000mm,Bottom,0.0\nU2,1.0000mm,-1.0000mm,Top,0.0\nU99,1.0000mm,-1.0000mm,Bottom,90.0\n")
    raw = rp.table(path)
    bom = [{"Designator": "U1, UD1,U2", "LCSC Part #": "C5365289"}, {"Designator": "U99", "LCSC Part #": "C2870458"}]  # by code, not by reference
    rp.jlc_rule(path, bom)
    assert path.read_text() == head + "U1,1.0000mm,-1.0000mm,Bottom,90.0\nUD1,1.0000mm,-1.0000mm,Bottom,180.0\nU2,1.0000mm,-1.0000mm,Top,0.0\nU99,1.0000mm,-1.0000mm,Bottom,0.0\n"
    places = {r: (1, -1, a, f) for r, a, f in (("U1", 90, "Bottom"), ("UD1", 0, "Bottom"), ("U2", 0, "Top"), ("U99", 90, "Bottom"))}
    parts = {r: ("x", "y", "C2870458" if r == "U99" else "C5365289") for r in places}
    assert not list(rp.cpl_errors(rp.table(path), parts, places, {}))
    assert [e.split(":")[0] for e in rp.cpl_errors(raw, parts, places, {})] == ["UD1", "U99"]
    for row, change in ((bom, {"U99": "Top"}), (bom[:1], {})):  # no top angle is known for this code, and no angle without a code
        rows = [r | dict(Layer=change.get(r["Designator"], r["Layer"])) for r in raw]
        path.write_text(head + "".join(",".join(r.values()) + "\n" for r in rows))
        with pytest.raises(ValueError, match="U99"):
            rp.jlc_rule(path, row)
        assert not path.exists()  # no CPL with a wrong angle is left behind
    assert [e.split(":")[0] for e in rp.cpl_errors(raw[3:], {"U99": parts["U99"]}, {"U99": (1, -1, 90, "Top")}, {})] == ["U99", "U99"]


def test_a_supplier_record_turned_by_180_degrees_is_found():
    """The good angles are those of the records on layout M (ED20 on top) and D (ED21 on the bottom)."""
    places = {"UD1": (0, 0, 180, "Bottom"), "ED20": (0, 0, 0, "Top"), "ED21": (0, 0, 180, "Bottom")}
    codes = {"UD1": "C2940213", "ED20": "C970028", "ED21": "C970028"}
    good = {"UD1": 180, "ED20": 270, "ED21": 270}
    assert not list(rp.turn_errors(good, places, codes))
    for ref, angle in good.items():
        for turn in (90, 180, 270):
            assert [e.split(":")[0] for e in rp.turn_errors(good | {ref: (angle + turn) % 360}, places, codes)] == [ref]
    assert list(rp.turn_errors({"U9": 0}, places, codes))


def test_the_date_in_the_files_is_that_of_the_hardware_alone(tmp_path, monkeypatch):
    """A signature, a page or a merge after the export leaves the checksums of the Gerbers as they were. A change under hardware/ does not."""
    def commit(name, when):
        (tmp_path / name).parent.mkdir(exist_ok=True)
        (tmp_path / name).write_text(str(when))
        for args in (["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t"]):
            subprocess.run(["git", "-C", str(tmp_path), *args], check=True, env={**os.environ, "GIT_COMMITTER_DATE": f"{when} +0000", "GIT_AUTHOR_DATE": f"{when} +0000"})
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    monkeypatch.setattr(rp, "ROOT", tmp_path)
    for name, when, seen in (("hardware/b", 1700000000, 1700000000), ("rea/r", 1700000100, 1700000000), ("docs/d", 1700000200, 1700000000), ("hardware/b", 1700000300, 1700000300)):
        commit(name, when)
        assert rp.commit_time().timestamp() == seen
