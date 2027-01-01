"""tools/release.py: each way a check can fail to be a pass, planted once."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

import pytest

import release as r


@pytest.fixture
def rel(tmp_path):
    (tmp_path / "repo/tools").mkdir(parents=True)
    return r.Release(tmp_path / "repo", tmp_path / "out", "/some/rea")


@pytest.mark.parametrize("body,ok,code", [
    ("print('fine')", True, 0), ("print('bad'); raise SystemExit(1)", False, 1), ("1/0", False, 1), ("", False, 0),
    ("import os; print('x', flush=True); os.abort()", False, -6), ("import time; print('x', flush=True); time.sleep(9)", False, "timeout")])
def test_a_tool_passes_only_with_exit_0_and_output(rel, body, ok, code):
    (rel.root / "tools/a.py").write_text(body)
    rel.tool("tools/a.py", timeout=1 if "sleep" in body else 60)
    row, = rel.rows
    assert (row.ok, row.code) == (ok, code) and row.result


def test_a_missing_tool_or_program_fails(rel):
    rel.tool("tools/none.py")
    rel.run("X", ["/no/such/program"])
    assert [(x.ok, x.code) for x in rel.rows] == [(False, "missing")] * 2


def test_a_reader_that_breaks_fails(rel):
    rel.run("X", [sys.executable, "-c", "print(1)"], judge=lambda c, t: json.loads("{"))
    rel.run("Y", [sys.executable, "-c", "print(1)"], judge=r.erc(rel.out / "none.json"))
    assert [x.ok for x in rel.rows] == [False, False]


def test_result_file_and_exit(rel):
    assert not rel.write([])                       # nothing measured
    rel.add("a", "c", 0, True, "good")
    rel.add("b", "c", "-", None, "left out")
    assert rel.write([]) and json.loads((rel.out / "release.json").read_text())["passed"]
    rel.add("c", f"/some/rea/x {rel.out}/y", 1, False, "a|b")
    assert not rel.write([])
    text = (rel.out / "RELEASE.md").read_text()
    assert "1 of 2 rows fail" in text and "| c | `<rea>/x <out>/y` | 1 | **FAIL** | a/b |" in text


DRC = dict(violations=[], schematic_parity=[], unconnected_items=[], ignored_checks=[])


@pytest.mark.parametrize("change,code,bad", [
    ({}, 0, []), ({"violations": [dict(type="clearance", severity="warning")]}, 0, [0]), ({"schematic_parity": [dict(type="missing")]}, 0, [1]),
    ({"unconnected_items": [dict(type="unconnected_items")]}, 0, [2]), ({"ignored_checks": [dict(key="courtyards_overlap")]}, 0, [3]), ({}, 3, [0, 1, 2, 3])])
def test_drc_report(tmp_path, change, code, bad):
    path = tmp_path / "d.json"
    path.write_text(json.dumps(DRC | change))
    assert [i for i, row in enumerate(r.drc(path, "x")(code, "")) if not row[1]] == bad


def test_drc_and_erc_reports_without_a_section_are_no_result(rel):
    path = rel.out / "d.json"
    for gone in DRC:
        path.write_text(json.dumps({k: v for k, v in DRC.items() if k != gone}))
        rel.run("DRC", [sys.executable, "-c", "print(1)"], judge=r.drc(path, "x"))
    assert [x.ok for x in rel.rows] == [False] * 4


@pytest.mark.parametrize("sheets,found,ignored,want", [(r.SHEETS, [], [], [True, True]), (r.SHEETS - 1, [], [], [False, True]),
                                                     (r.SHEETS, [{}], [], [False, True]), (r.SHEETS, [], [dict(key="x")], [True, False])])
def test_erc_report(tmp_path, sheets, found, ignored, want):
    path = tmp_path / "e.json"
    path.write_text(json.dumps(dict(sheets=[dict(violations=found)] + [dict(violations=[])] * (sheets - 1), ignored_checks=ignored)))
    assert [row[1] for row in r.erc(path)(0, "")] == want


def gate(name, status, *errors):
    return dict(id=name, status=status, findings=[dict(severity="error", message=m) for m in errors])


def test_gates():
    seen = [gate("a", "PASS"), gate("b", "FAIL", "x"), gate("c", "SKIP"), gate("d", "ERROR"), gate("e", "PASS", "hidden"), gate("w", "WARN"), gate("mech.dfm", "FAIL", "y")]
    rows = {name.split()[1]: ok for name, ok, *_ in r.gates(["a", "b", "c", "d", "e", "lost", "w", "mech.dfm", "sourcing.bom", "board.critical"], False)(0, json.dumps(dict(results=seen)))}
    assert rows == {"a": True, "b": False, "c": False, "d": False, "e": False, "w": True, "lost": False, "mech.dfm": None}
    assert r.gates([], False)(0, '{"results": []}') == [("Gates", False, "no gate ran")]


def test_the_shop_may_be_empty_when_jlcpcb_has_the_part(tmp_path):
    """Figures of 29 Dec 2026: C106226 is at 0 in LCSC's shop only, C114218 at JLCPCB too."""
    from rescope.answers import jlc_stock
    shop, tf1 = "C106226 LCSC stock 0, need 10", ["C114218 LCSC stock 4, need 5", "C114218 JLCPCB assembly stock 0, need 5"]
    parts = {"C106226": dict(required=10, lcsc_stock=0, jlc_stock=101152, jlc_planned=34), "C114218": dict(required=5, lcsc_stock=4, jlc_stock=0, jlc_planned=5)}

    def row(messages, change=None):
        path = tmp_path / "parts.json"
        path.write_text(json.dumps(parts | {"C106226": parts["C106226"] | (change or {})}))
        (_, ok, text), = r.gates(["sourcing.bom"], True, jlc_stock(path))(1, json.dumps(dict(results=[gate("sourcing.bom", "FAIL", *messages)])))
        return ok, text
    ok, text = row([shop])
    assert ok and "JLCPCB has 101152 for assembly, needs 34" in text
    ok, text = row([shop, *tf1])
    assert not ok and "2 errors left, 1 answered" in text and all(m in text for m in tf1)
    for change in (dict(jlc_stock=33), dict(jlc_stock=None), dict(jlc_planned=None)):  # attrition not covered, not known
        assert not row([shop], change)[0], change
    assert not row(["C106226 could not be checked: lookup failed"])[0]
    (tmp_path / "parts.json").unlink()
    assert jlc_stock(tmp_path / "parts.json")("sourcing.bom", "", shop) is None


def test_information_is_shown_apart_and_never_as_a_pass(rel):
    names = sorted(r.INFORMATION)
    assert names == ["board.routing_plan", "brand.clean", "schematic.drawing", "schematic.plan"]
    seen = [gate(names[0], "FAIL", "a", "b"), gate(names[1], "PASS"), gate(names[2], "ERROR"), gate("board.contract", "FAIL", "moved")]
    (rel.root / "g.py").write_text(f"print({json.dumps(dict(results=seen))!r})")
    rel.run("Gates", [sys.executable, rel.root / "g.py"], judge=r.gates([*names, "board.contract"], False))
    assert {x.item[5:]: (x.ok, bool(x.why)) for x in rel.rows} == {names[0]: (None, True), names[1]: (None, True), names[2]: (False, False), names[3]: (False, False),
                                                                  "board.contract": (False, False)}
    rel.write([])
    table, info = (rel.out / "RELEASE.md").read_text().split("## For information")
    assert names[0] not in table and "| Gate board.routing_plan | FAIL, 2 errors. a; b | order of the routing steps; neither" in info
    assert "**FAIL: 3 of 3 rows fail.**" in table and "PASS" not in info and "nothing found" in info


def test_gates_that_count_are_not_excused():
    counting = {"board.contract", "board.decoupling", "board.edge_clearance", "board.route_quality", "board.routability", "kicad.models", "review.design",
                "schematic.review", "kicad.parts", "sourcing.bom", "board.critical"}
    assert not counting & (set(r.NOT_OURS) | set(r.INFORMATION))
    assert "fab.mask_web" in (r.ROOT / "tools/review_package.py").read_text()


@pytest.mark.parametrize("line,code,ok", [("5 passed in 1s", 0, True), ("5 passed, 1 skipped in 1s", 0, False), ("4 passed, 1 xfailed in 1s", 0, False),
                                          ("1 failed, 5 passed in 1s", 1, False), ("5 passed, 1 error in 1s", 1, False), ("5 passed in 1s", 3, False),
                                          ("no tests ran in 0.1s", 5, False), ("", 0, False)])
def test_suite(line, code, ok):
    assert r.suite(code, line)[0] is ok


def test_package_report_has_to_be_complete():
    good = "".join(f"PASS  row {i}: fine\n" for i in range(r.PACKAGE_ROWS))
    ok = lambda code, text: all(row[1] for row in r.packaged(code, text))  # noqa: E731
    assert ok(0, good) and not ok(1, good) and not ok(0, good[:-20]) and not ok(0, "")
    assert not ok(1, good.replace("PASS  row 3", "FAIL  row 3"))


def test_only_the_step_file_may_be_published_elsewhere(tmp_path):
    fab, ours = tmp_path / "new", tmp_path / "repo/fab"
    for folder in (fab, ours):
        folder.mkdir(parents=True)
        for name in ("a.zip", "b.csv", "c.step"):
            (folder / name).write_text(name)
        (folder / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(n.encode()).hexdigest()}  {n}\n" for n in ("a.zip", "b.csv", "c.step")))
    found = lambda: list(r.published(tmp_path / "repo", fab))  # noqa: E731
    assert not found()
    (ours / "c.step").unlink()
    assert not found()
    (ours / "b.csv").write_text("old")
    assert found() == ["fab/b.csv is another file"]
    (ours / "b.csv").unlink()
    (ours / "x.zip").write_text("")
    assert len(found()) == 2
    (ours / "SHA256SUMS").unlink()
    assert len(found()) == 3


def sh(folder, *args):
    return subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], check=True, capture_output=True, text=True).stdout.strip()


def commit(folder, **files):
    for name, text in files.items():
        path = folder / name.replace("__", "/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    sh(folder, "add", "-A")
    sh(folder, "commit", "-qm", "x")
    return sh(folder, "rev-parse", "HEAD")


@pytest.mark.parametrize("bytecode", [True, False])
def test_the_pipeline_pin(bytecode, tmp_path, monkeypatch):
    monkeypatch.delenv("PYTHONPYCACHEPREFIX", raising=False)
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False) if bytecode else monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    rea = tmp_path / "rea"
    rea.mkdir()
    sh(rea, "init", "-q")
    (rea / "src/rea_hardware").mkdir(parents=True)
    (rea / "src/rea_hardware/__init__.py").write_text("")
    (rea / "EXPERIMENTS.md").write_text("## v410 x\n## v411 y\n")
    (rea / ".gitignore").write_text("__pycache__/\n*.pyc\n")       # as in the real one: pipeline() imports the package, which may write bytecode
    head = commit(rea)
    assert ["cannot pass" in p for p in r.pipeline(rea, "v411", head)] == [True]      # another commit than the project's pin
    monkeypatch.setattr(r, "PIN", ("v411", head))
    assert not list(r.pipeline(rea, "v411", head))
    assert (rea / "src/rea_hardware/__pycache__").exists() is bytecode
    assert not list(r.pipeline(rea, "v411", head))
    (rea / "part").mkdir()
    assert "not a git checkout" in list(r.pipeline(rea / "part", "v411", head))[0]    # inside another checkout is not one
    assert any("pinned is" in p for p in r.pipeline(rea, "v411", "0" * 40))
    assert any("full commit" in p for p in r.pipeline(rea, "v411", head[:7]))
    assert any("v410" in p for p in r.pipeline(rea, "v410", head))
    (rea / "src/rea_hardware/new.py").write_text("")
    assert any("local changes" in p for p in r.pipeline(rea, "v411", head))
    (rea / "src/rea_hardware/new.py").unlink()
    (rea / "src/rea_hardware/__init__.py").write_text("x = 1\n")
    assert any("local changes" in p for p in r.pipeline(rea, "v411", head))
    sh(rea, "checkout", "-q", "--", "src")
    assert not list(r.pipeline(rea, "v411", head))
    assert list(r.pipeline(tmp_path, "v411", head)) == [f"{tmp_path} is not a git checkout"]


def test_firmware_outputs_have_to_be_the_recorded_ones(tmp_path):
    repo, out = tmp_path / "repo", tmp_path / "fw"
    repo.mkdir(), out.mkdir()
    sh(repo, "init", "-q")
    (repo / "firmware").mkdir()
    (repo / "firmware/build.sh").write_text("1")
    commit(repo)
    (out / "a.bin").write_text("a")
    line = f"{hashlib.sha256(b'a').hexdigest()}  a.bin\n{'0' * 64}  sunxi-fel\n"
    (repo / "firmware/SHA256SUMS").write_text(line)
    commit(repo)
    assert not list(r.other_image(repo, out))
    (out / "a.bin").write_text("b")
    assert list(r.other_image(repo, out)) == ["a.bin is not the recorded one"]
    (out / "a.bin").unlink()
    assert list(r.other_image(repo, out)) == ["a.bin is missing"]
    (out / "a.bin").write_text("a")
    (repo / "firmware/check_pins.py").write_text("")     # does not go into the image
    commit(repo)
    assert not list(r.other_image(repo, out))
    (repo / "firmware/build.sh").write_text("2")
    commit(repo)
    assert "firmware sources changed" in list(r.other_image(repo, out))[0]


def test_no_firmware_directory_fails(rel):
    r.firmware(rel, None, False, None)
    assert rel.failed == ["Firmware pin check"]
    r.firmware(rel, rel.out, False, None)
    assert rel.failed[1:] == ["Firmware is the recorded one"]
    r.firmware(rel, rel.out, False, rel.out)
    assert len(rel.failed) == 7 and "Firmware limits in the built image" in rel.failed
    assert {"The SD image holds the built files", "Kernel and root file system start in QEMU"} <= set(rel.failed)


def test_firmware_tests_and_heat_table_need_a_whole_result(tmp_path):
    assert r.firmware_test(0, "PASS  a\nPASS  b\n") == (True, "2 passed, 0 failed")
    for code, text in ((0, ""), (1, "PASS  a"), (0, "PASS  a\nFAIL  b")):
        assert not r.firmware_test(code, text)[0], (code, text)
    page = tmp_path / "docs/fab/electrical/TABLES.md"
    page.parent.mkdir(parents=True)
    said = "x, md5 1\n| Load | C |\n|---|---|\n| idle | 43 |\n\nAbove a limit at the hot end of the range, for the list in README:\n- busy: U1 106\n"
    page.write_text("### 5d. Heat\n| Load | C |\n|---|---|\n| idle | 43 |\n\n- busy: U1 106\n### 5e. x\n")
    assert r.heat_table(tmp_path, said, 3, lists=True)[0] and r.heat_table(tmp_path, said.replace("106", "107"), 2)[0]
    for text in (said.replace("43", "44"), said.replace("106", "107"), said.replace("| idle | 43 |\n", ""), ""):
        assert not r.heat_table(tmp_path, text, 3, lists=True)[0], text
    page.write_text("### 5d. Heat\n### 5e. x\n| Load | C |\n| idle | 43 |\n- busy: U1 106\n### 6. y\n")     # in another section
    assert not r.heat_table(tmp_path, said, 3, lists=True)[0]


def test_the_calculations_fail_on_a_broken_run_and_on_another_board(rel, monkeypatch):
    board = rel.root / r.PCB
    board.parent.mkdir(parents=True, exist_ok=True)
    board.write_text("board")
    mark = hashlib.md5(b"board").hexdigest()
    page = rel.root / "docs/fab/electrical/TABLES.md"
    page.parent.mkdir(parents=True)
    page.write_text("### 5d. Heat\n" + "".join(f"| {h} |\n" for h in r.COOLING) + "| row |\n- line\n### 5e. x\n")
    said = {"ddr_gate.sh": f"md5 {mark}\nDDR GATE PASS, board md5 {mark}\n", "run.sh": f"md5 {mark}\nSERIAL TIMING DONE, board md5 {mark}\n",
            "owner_bounds.py": f"OWNER BOUNDS kept, board md5 {mark}\n", "necks.py": f"md5 {mark[:8]}\nPASS all copper at most 10 K\n",
            "field.py": f"md5 {mark[:8]}\n" + "| row |\n" * 14 + "- line\n", "cooling.py": f"md5 {mark[:8]}\n" + "".join(f"| {h} |\n" for h in r.COOLING) + "| row |\n" * 22, "heat_list.py": "PASS README names every condition"}
    monkeypatch.setattr(r, "ROOT", rel.root)
    monkeypatch.setattr(r, "x5r_parts", lambda sch: ["C1", "C2"])

    def run(**change):
        out = {k: v for k, v in said.items()} | {k.replace("_py", ".py").replace("_sh", ".sh"): v for k, v in change.items()}
        monkeypatch.setattr(rel, "launch", lambda item, cmd, *a, **k: next((0, t, "") if isinstance(t, str) else t for n, t in out.items() if any(str(c).endswith(n) for c in cmd)))
        for script in said:
            (rel.root / "tools/rescope").mkdir(parents=True, exist_ok=True)
            (rel.root / "tools/rescope" / script).write_text("")
        shutil.rmtree(rel.out / "heat", ignore_errors=True)
        rel.rows.clear()
        r.calculations(rel)
        return rel.failed

    assert run() == [] and len(rel.rows) == 9
    assert run(run_sh=(1, f"SERIAL TIMING FAIL: x, md5 {mark}", "")) == ["SD card and radio bus, timing"]
    assert run(owner_bounds_py=(1, f"OWNER BOUNDS FAIL: farthest, board md5 {mark}", "")) == ["Not worse than the owner accepted on 1 Jan"]
    assert run(owner_bounds_py=said["owner_bounds.py"].replace(mark, "0" * 32)) == ["Not worse than the owner accepted on 1 Jan"]
    assert run(ddr_gate_sh=(1, f"md5 {mark}\nDDR GATE FAIL: x", "")) == ["Memory timing, time left"]
    assert run(ddr_gate_sh=said["ddr_gate.sh"].replace(mark, "0" * 32)) == ["Memory timing, time left"]
    assert run(necks_py=f"md5 {mark[:8]}\n") == ["Temperature of the supply copper"]
    assert run(necks_py="md5 00000000\nPASS all copper at most 10 K") == ["Temperature of the supply copper"]
    assert run(cooling_py=said["cooling.py"] + "| other |") == ["Temperature with heatsinks and other air"]
    for head in r.COOLING:          # it exits 0 without the last table when it got no list of capacitors
        assert run(cooling_py=said["cooling.py"].replace(f"| {head} |", "| row |")) == ["Temperature with heatsinks and other air"]
    assert run(cooling_py=said["cooling.py"].replace("| row |\n", "", 1)) == ["Temperature with heatsinks and other air"]
    assert run(field_py=said["field.py"] + "- other") == ["Temperature map"]
    assert run(heat_list_py=(1, "FAIL", "")) == ["README names every condition above a limit"]
    monkeypatch.setattr(r, "x5r_parts", lambda sch: 1 / 0)
    assert run() == ["Temperature of the X5R capacitors"] and not any("cooling.py" in x.command and x.ok for x in rel.rows)


# Tools a Proof line names that are no check of the finished board
NOT_A_CHECK = {"tools/check_design.py": "its audits, its gate and its judge are run one by one", "tools/rescope/availability.py": "needs the JLCPCB login",
               "tools/rescope/ddr3_map.py": "a table", "tools/rescope/gen_ddr3_sheet.py": "wrote the sheet once", "tools/release.py": "itself"}


def test_every_tool_of_the_checklist_is_run():
    text = (r.ROOT / "docs/rescope/CHECKLIST.md").read_text()
    source = Path(r.__file__).read_text()
    named = {t for t in re.findall(r"tools/[a-z0-9_/]+\.py", text) if not Path(t).name.startswith("test_")}
    assert len(named) > 15
    audits = {f"tools/{a.split()[0]}" for a in r.AUDITS + r.STUDIES}
    assert not [t for t in sorted(named - audits - NOT_A_CHECK.keys()) if f'rel.tool("{t}"' not in source]


def test_every_named_script_exists_and_every_gate_left_out_has_a_reason():
    from rea_hardware.gates import select

    for line in r.AUDITS + r.STUDIES:
        assert (r.ROOT / "tools" / line.split()[0]).is_file(), line
    known = set(select())
    assert not (set(r.NOT_OURS) | r.JUDGED | r.ONLINE) - known
    assert all(r.NOT_OURS.values())


NOISE = "\x1b[31;1m**** ERR StepReaderData : Unresolved Reference    ****\n\x1b[0m\n"


def test_a_table_tool_needs_its_verdict(rel):
    assert r.verdict(0, "| a |\nPASS\n") == (True, "PASS") == r.verdict(0, NOISE + "| a |\nPASS\n" + NOISE)
    assert r.verdict(1, "x\nFAIL A: b\n" + NOISE) == (False, "FAIL A: b")
    for code, text in ((0, "| a |\n" + NOISE), (0, ""), (1, "PASS"), (-11, "PASS\n" + NOISE), (0, "FAIL A: b"), (0, "PASS\nPASS"), (0, "FAIL a: b\nPASS"), (0, "| x | PASS |"),
                       (0, "3 of 4 PASS")):
        assert not r.verdict(code, text)[0], (code, text)
    rel.run("X", [sys.executable, "-c", ""], judge=r.verdict)
    assert rel.failed == ["X"]


# Found in review: open items nobody mentioned
REVIEWED = "R1.05 R1.07 R3.06 R4.04 R4.05 R4.07 R4.08 R4.10 R5.07 R6.15 R7.01 R7.02 R7.03 R7.04 R8.13 R9.01 R9.02 R9.03 R9.08 R9.12 R9.13".split()


def test_every_open_item_is_proven_or_named(rel):
    text = (r.ROOT / "docs/rescope/CHECKLIST.md").read_text()
    items = {i: box for box, i, _ in r.ITEM.findall(text)}
    assert not set(r.PROVES) - set(items) and not set(r.PROVES) & set(REVIEWED)
    r.checklist(rel, text)
    assert not rel.failed and set(rel.open) == {i for i, box in items.items() if box != "x"} and set(REVIEWED) <= set(rel.open)
    rel.add("a", "c", 0, True, "good")
    rel.write([])
    written = (rel.out / "RELEASE.md").read_text()
    assert "Not ready to order" in written and all(f"- {i} " in written for i in REVIEWED)


@pytest.mark.parametrize("ok,result,where", [(True, "good", "proven"), (False, "bad", "fail"), (None, "not asked for", "open")])
def test_an_item_is_proven_only_by_passed_rows(rel, monkeypatch, ok, result, where):
    monkeypatch.setitem(r.PROVES, "R6.14", (r.text_sum("gaps"), ["assembly.py"]))
    rel.add("assembly.py", "c", 0, ok, result)
    r.checklist(rel, "- [ ] R6.14 gaps\n- [ ] R99.01 new item\n- [x] R0.01 done\n")
    lines = "\n".join(rel.checklist)
    assert ("- R6.14 gaps" in lines, "Proven by rows of this run: R6.14" in lines, "Their rows fail: R6.14" in lines) == (where == "open", where == "proven", where == "fail")
    assert "R99.01" in rel.open and "R0.01" not in rel.open


@pytest.mark.parametrize("old,new,held", [("both faces", "both faces and under every connector", False), ("- [ ] R6.14", "- [~] R6.14", True), ("- [ ] R6.14 ", "- [ ] R6.14  ", True)])
def test_a_reworded_item_loses_its_proof(rel, old, new, held):
    """Found in review: R6.14 with another text was still proven."""
    line = next(x for x in (r.ROOT / "docs/rescope/CHECKLIST.md").read_text().splitlines() if x.startswith("- [ ] R6.14"))
    assert old in line
    rel.add("assembly.py", "c", 0, True, "good")
    r.checklist(rel, line.replace(old, new) + "\n")
    text = "\n".join(rel.checklist)
    assert ("Proven by rows of this run: R6.14" in text, "proof to be confirmed" in text, "R6.14" in rel.open) == (held, not held, not held)


@pytest.mark.parametrize("text", ["", "- [ ] R1.01 a\n- [ ] R1.01 b\n", "- [ ] R1.01 a\n- [ ] an item without number\n"])
def test_a_checklist_that_cannot_be_read_fails(rel, text):
    r.checklist(rel, text)
    assert rel.failed == ["Checklist read"]


def test_last_lines_of_a_log():
    assert r.tail("FAIL  one\nok\n{\n}\nx\ny\nz\n]") == "FAIL  one / x / y / z"
    assert r.tail('{"passed": false, "inputs_sha": "a", "rows": []}') == "passed False"


def test_the_output_has_to_be_outside_and_new(tmp_path):
    def run(out):
        return subprocess.run([sys.executable, r.__file__, "--rea", str(tmp_path), "--out", str(out)], capture_output=True, text=True).returncode
    assert run(r.ROOT / "build/x") == 2
    assert run(tmp_path) not in (0, 2)


@pytest.mark.parametrize("parts, ok", [({"CP26": "C696794"}, False), ({"CP26": "C212682"}, True), ({}, None), (None, None)])
def test_a_known_fault_fails_as_long_as_the_part_is_fitted(rel, parts, ok):
    """T490B157M010ATE500 on +5V; the row passes by itself once another part is in the schematic. A list that cannot be read is no pass."""
    text = "" if parts is None else "<export><components>" + "".join(
        f'<comp ref="{k}"><fields><field name="LCSC">{v}</field></fields></comp>' for k, v in parts.items()) + "</components></export>"
    path = rel.out / "parts.xml"
    path.write_text(text)
    r.known_faults(rel, path)
    row, = [x for x in rel.rows if x.item == "Known fault: CP26"]
    assert row.ok is (ok is True)
    if ok is False:
        assert "C696794" in row.result and "50 %" in row.result


LEFT = [("ramp-io", "[sequence] unproven UW1.22@rise to UW1.22@full"), ("reset-dram", "[sequence] unproven U1.L10@valid to U1.A16@release"),
        ("reset-io", "[sequence] unproven U1.D10@valid to U1.A16@release"), ("WL_LPO", "[evidence] Missing bounded period jitter"),
        ("DP40/UW1", "[heuristic] Body gap 0.140000 mm below design allowance 0.2 mm"),
        ("rea/margins.json", "Missing or stale channel evidence for ddr3l-read-setup, ddr3l-ca-hold, usb0-eye, hdmi-eye, pdn-impedance"),
        ("", "[ddr] 52 DDR signal vias have no GND via within 25 mil"), ("DDR_BYTE0", "[high_speed] DDR_BYTE0: lengths spread 2.96 mm")]


def test_what_the_owner_accepted_is_named_apart():
    """docs/BRIEF.md, Owner decisions, 30 Dec, second set. Only the points A to D that the owner names, a finding with several names in parts."""
    known, rest = r.owner_accepted(LEFT)
    assert [(point, where, text.split(" (")[0]) for point, where, text in known] == [
        ("A, Q1", "ramp-io", LEFT[0][1]), ("A, Q7", "reset-dram", LEFT[1][1]), ("A, Q2", "WL_LPO", LEFT[3][1]), ("B, Q8", "DP40/UW1", LEFT[4][1]),
        ("D, Q12", "rea/margins.json", "no evidence for ddr3l-read-setup, ddr3l-ca-hold"), ("1 Jan, F", "rea/margins.json", "no evidence for usb0-eye")]
    assert rest == [LEFT[2], ("rea/margins.json", "no evidence for hdmi-eye, pdn-impedance"), LEFT[6], LEFT[7]]        # 52 vias are more than the 50 of 1 Jan


@pytest.mark.parametrize("text, point", [
    ("[ddr] 50 DDR signal vias have no GND via within 25 mil", "1 Jan, B, Q2"), ("[ddr] 51 DDR signal vias have no GND via within 25 mil", None),
    ("Missing or stale channel evidence for usb1-eye", "1 Jan, F"), ("Missing or stale channel evidence for usb2-eye", "A, Q3"), ("Missing or stale channel evidence for usb4-eye", None)])
def test_the_points_of_1_jan_are_named_within_their_bounds(text, point):
    known, rest = r.owner_accepted([("x", text)])
    assert [k[0] for k in known] == [point] * bool(point) and len(rest) == (not point)


@pytest.mark.parametrize("where, text", [
    ("DP40/UW1", "[heuristic] Body gap 0.139000 mm below design allowance 0.2 mm"), ("DP40/U1", "[heuristic] Body gap 0.140000 mm below design allowance 0.2 mm"),
    ("ramp-io", "[sequence] wrong order"), ("oscillator2", "[sequence] unproven x"), ("WL_LPO", "[evidence] jitter 300 ns over the limit")])
def test_a_worse_or_another_finding_is_not_accepted(where, text):
    assert r.owner_accepted([(where, text)]) == ([], [(where, text)])


def test_the_accepted_group_changes_no_verdict(rel):
    rel.add("Gate board.critical", "x", 1, False, "1 open errors")
    rel.accepted = [("A, Q1", "ramp-io", "unproven")]
    assert not rel.write([])
    text, data = (rel.out / "RELEASE.md").read_text(), json.loads((rel.out / "release.json").read_text())
    assert "## Red, accepted by the owner, not proven" in text and "ramp-io" in text and "**FAIL: 1 of 1 rows fail.**" in text
    assert data["passed"] is False and data["failed"] == ["Gate board.critical"] and data["accepted_by_owner"] == [["A, Q1", "ramp-io", "unproven"]]


@pytest.mark.parametrize("ok", [True, False, None])
def test_a_point_with_a_bound_is_accepted_only_if_the_bounds_row_passed(rel, ok):
    """1 Jan, B, Q2 and F: more or farther vias, or a USB port over 800 ps, were not accepted"""
    rel.accepted = [("1 Jan, B, Q2", "", "50 vias"), ("1 Jan, F", "rea/margins.json", "no evidence for usb0-eye"), ("A, Q1", "ramp-io", "unproven")]
    if ok is not None:
        rel.add("Not worse than the owner accepted on 1 Jan", "owner_bounds.py", 0, ok, "x")
    rel.write([])
    data = json.loads((rel.out / "release.json").read_text())
    assert [a[0] for a in data["accepted_by_owner"]] == (["1 Jan, B, Q2", "1 Jan, F", "A, Q1"] if ok else ["A, Q1"])
    assert [w[1] for w in data["other_open"]] == ([] if ok else ["50 vias (1 Jan, B, Q2: not accepted, the row of its bounds did not pass)", "no evidence for usb0-eye (1 Jan, F: not accepted, the row of its bounds did not pass)"])


def test_without_the_list_of_the_gate_nothing_is_accepted(rel):
    r.read_left(rel, "board.critical", rel.root / "none.json")
    assert rel.accepted == [] and rel.failed == ["Open errors of board.critical"]


STEPS = {**dict.fromkeys(["io-pll"], ("29 Dec, no. 6", "R9.03", "11.2")), **dict.fromkeys(["dram-stable"], ("28 Dec, no. 4", "R9.03", "11.2")),
         **dict.fromkeys(["reset-pll", "reset-io", "reset-sys", "reset-cpu"], ("28 Dec, no. 4", "R9.11", "11.10")),
         **dict.fromkeys(["ddr3-ramp", "ddr3-reset-low", "ddr3-cke-low", "ddr3-cke-active", "ddr3-clock", "ddr3-txpr"], ("30 Dec, first set, no. 1", "R9.25", "11.24"))}


def test_the_steps_moved_to_r9_are_the_twelve_of_the_earlier_decisions():
    ids = {s["id"] for s in json.loads((r.ROOT / "rea/critical.json").read_text())["startup"]["relations"]}
    left = [(i, "[sequence] unproven x") for i in sorted(ids)] + [("", "[ddr] 52 DDR signal vias"), ("reset-io", "[sequence] wrong order")]
    moved, rest = r.moved_to_r9(left)
    assert {where: (day.split(":")[0], item, step) for day, item, step, where, _ in moved} == STEPS
    assert len(moved) == 12 and rest == [x for x in left if x[0] not in STEPS or "unproven" not in x[1]]
    guide = (r.ROOT / "firmware/BRINGUP.md").read_text()
    assert all(f"### {step} " in guide for _, _, step in STEPS.values())
    listed = (r.ROOT / "docs/rescope/CHECKLIST.md").read_text()
    assert all(f" {item} " in listed for _, item, _ in STEPS.values())


def test_the_moved_group_changes_no_verdict(rel):
    left = rel.out / "left.json"
    left.write_text(json.dumps([["io-pll", "[sequence] unproven a"], ["ramp-io", "[sequence] unproven b"], ["C54", "[decoupling] far"], ["01.01", "[checklist] missing"]]))
    rel.add("Gate board.critical", "x", 1, False, "4 open errors")
    r.read_left(rel, "board.critical", left)
    r.read_left(rel, "board.prototype", left)                                  # the same findings, listed once
    assert not rel.write([])
    text, data = (rel.out / "RELEASE.md").read_text(), json.loads((rel.out / "release.json").read_text())
    accepted, moved, still = (text.index(t) for t in ("## Red, accepted by the owner, not proven", "## Red, moved to R9 by the owner's earlier decisions (28, 29, 30 Dec first set)",
                                                     "Other open errors of the same gates: 1."))
    assert accepted < text.index("| ramp-io |") < moved < text.index("| io-pll |") < still < text.index("| C54 |")
    assert "**FAIL: 1 of 1 rows fail.**" in text and data["passed"] is False and [m[3] for m in data["moved_to_r9"]] == ["io-pll"] and data["other_open"] == [["C54", "[decoupling] far"]]


def test_both_reviews_are_taken_from_the_commit():
    """review.design and schematic.review read build/rea, which is not in git. The gates compare the digest, so an old file does not pass."""
    assert r.REVIEWS == ("schematic-review-main.json", "review-main.json")
    body = (r.ROOT / "tools/release.py").read_text()
    assert 'for name in REVIEWS:' in body and 'shutil.copy2(ROOT / "rea" / name, ROOT / "build/rea" / name)' in body
