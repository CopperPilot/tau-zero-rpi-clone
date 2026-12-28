"""tools/layout_report.py and release.py --base: what is sorted as open, and that nothing of it can pass for a release."""
import json
import os
import shutil
import subprocess
import sys
from types import SimpleNamespace as Pad

import pytest

import layout_report as lr
import release as r


def item(kind, *texts, what="x"):
    return dict(type=kind, description=what, severity="error", items=[dict(description=t) for t in texts])


NET = {"U1.A1": "+1V8", "C5.1": "+1V8", "U1.B1": "GND", "C5.2": "GND", "R7.1": "/Radio/FEED", "U2.3": "/Radio/FEED", "U3.1": "SDA", "R9.1": "+5V", "U1.C1": "DDR_DQ1"}
DRC = dict(unconnected_items=[item("unconnected_items", "Pad 1 [/Radio/FEED] of R7 on F.Cu", "Pad 3 [/Radio/FEED] of U2 on F.Cu"),
                              item("unconnected_items", "Pad A1 [+1V8] of U1 on F.Cu", "Zone [+1V8] on In4.Cu"),
                              item("unconnected_items", "Pad C1 [DDR_DQ1] of U1 on F.Cu", "Via [DDR_DQ1] on F.Cu - B.Cu")],
           violations=[item("track_dangling", "Track [+1V8] on F.Cu, length 1 mm"), item("track_dangling", "Track [SDA] on F.Cu, length 1 mm"),
                       item("clearance", "Track [+1V8] on F.Cu", "Pad 1 [SDA] of U3 on F.Cu"), item("silk_overlap", "Segment of U1 on F.Silkscreen")],
           schematic_parity=[item("net_conflict", "Pad 1 [+5V] of R9 on B.Cu", what="Pad net (+5V) doesn't match net given by schematic (ACC_5V)"),
                             item("net_conflict", "Pad D9 [OLD_IO] of U1 on F.Cu", what="Pad net (OLD_IO) doesn't match net given by schematic (NEW_IO)"),
                             item("net_conflict", "Pad E9 [<no net>] of U1 on F.Cu", what="Pad missing net given by schematic (NEW_PWR)"),
                             item("net_conflict", "PTH pad E8 [<no net>] of U1", what="No corresponding pin found in schematic"),
                             item("missing_footprint", what="Missing footprint R56 (100k)")])


@pytest.fixture
def state():
    pads = [Pad(ref=k.split(".")[0], num=k.split(".")[1], net=n) for k, n in NET.items()]
    return lr.State(DRC, pads)


@pytest.mark.parametrize("text,kind", [
    ("Missing or open power connection U1.A1 to C5.1", "open"),
    ("No explicit local route found within the 4 mm search radius R7.1-U2.3", "open"),
    ("FEED has no path to the antenna", "open"),
    ("Missing or open power connection U1.E9 to C5.1", "fault"),        # the pad has no net on the board, the schematic gives it one
    ("Missing or open power connection U1.E8 to C5.1", "fault"),        # the schematic does not know the pad
    ("No measured route to U2.3 /Radio/FEED R7.1 to U2.3", "open"),
    ("No measured route to U3.1 SDA", "fault"),
    ("Missing or open power connection U3.1", "fault"),                    # SDA has no open connection: the finding is another one
    ("Missing or open connection from FEED to SDA", "fault"),
    ("missing rail or measurement terminal '+5V'", "fault"),               # board and schematic differ on this net
    ("No fitted SMD lands for R56", "fault"),
    ("missing terminal '+1V8' ALDO U1.A1", "open"),                        # another pad of U1 has a new net, this one does not
    ("Missing something", "unclear"),                                      # names no net
    ("+1V8: track on B.Cu is 0.0861 mm from via at (1, 2)", "fault"),      # an open net does not excuse copper that is there
    ("Local route 1.4354 mm exceeds 1.1 mm U1.A1-C5.1", "fault"),
    ("DDR_BYTE0: lengths spread 2.96 mm (longest DDR_DQ1 16.56)", "unclear"),
    ("DDR_BYTE0: lengths spread 2.96 mm (longest SDA 16.56)", "fault"),
    ("U1 +1V8 pad has no via contacting refilled copper within 0.7 mm (nearest 0.73 mm)", "open"),
    ("C5 GND pad has no via contacting refilled copper within 0.7 mm (nearest 0.73 mm)", "fault"),
    ("Missing reference copper, +1V8 fill leaves 0.1922 mm clearance", "unclear"),     # two things in one text
    ("+1V8 not connected (first U1.A1)", "unclear"), ("Missing copper of FEED and 3 more", "unclear"), ("Missing copper of FEED ... U2", "unclear"),
    # Found in review: a missing plane was open because some pad of the net was
    ("[plane] +1V8 on In4.Cu has no local path C5.1", "unclear"), ("+1V8 on In4.Cu has no local path C5.1", "unclear"),
    ("[reference] Missing saved reference copper +1V8", "unclear"), ("[plane] Missing copper of +1V8", "unclear"),
    (lr.WHOLE + "failure: AssertionError: Missing +1V8", "unclear"),
    ("[checklist] missing record", "other")])
def test_cause(state, text, kind):
    assert state.cause(text) == kind


def test_loose_ends_are_open_only_on_an_open_net(state):
    kinds = [k for k, _ in lr.drc_findings(DRC, state)]
    assert kinds == ["open"] * 3 + ["open", "fault", "fault", "fault"] + ["fault"] * 5


def test_messages_of_every_kind_of_tool():
    finding = dict(severity="error", message="too close", where="C1")
    assert lr.messages(0, "ERROR x", "") == []
    assert lr.messages(1, json.dumps(dict(a=[finding, dict(severity="warning", message="w")], b=finding, failures=["f"])), "") == ["too close C1", "f"]
    assert lr.messages(1, "fine\nERROR one\nFAIL two\n", "") == ["ERROR one", "FAIL two"]
    assert lr.messages(1, "| Outline | 65 | 64 | **FAIL** |\n| Holes | 4 | 4 | PASS |\nFAIL b: Outline\n", "") == ["Outline: 64, wanted 65"]
    assert lr.messages(1, "", "Traceback (most recent call last):\n  x\nValueError: no feed\n") == [lr.WHOLE + "ValueError: no feed"]
    assert lr.messages(1, '{"ok": false, "faults": ["layer changes differ"]}', "") == ["layer changes differ"]
    assert lr.messages(1, "", "") == [lr.WHOLE + "exit 1 without a message"] and lr.messages(1, '{"passed": false}', "")


@pytest.mark.parametrize("more", [["-vv"], ["-q"]])
def test_pytest_report(tmp_path, state, more):
    """Found in review: a clearance fault and missing copper in one shortened text were counted as an open track."""
    (tmp_path / "test_a.py").write_text("""import pytest
from dataclasses import dataclass
@dataclass
class Finding:
    severity: str
    message: str
    where: str
def test_good(): pass
def test_bad(): assert 1 == 2
def test_skip(): pytest.skip("x")
def test_finding(): assert not [Finding(severity='error', message="Missing or open power connection", where='U1.A1')]
CLOCK = [Finding('error', '[reference] Local +1V8 fill on F.Cu leaves 0.1922 mm projected clearance to a via ' + 'x' * 400, 'F.Cu'),
         Finding('warning', 'only a warning', ''), Finding('error', "[reference] Missing saved reference copper 'a'", '+1V8')]
def test_clock(): assert "FAIL" == "PASS", CLOCK
def test_dicts(): assert "FAIL" in ("PASS", "WARN"), [dict(severity="error", message="Missing copper", where="+1V8")]
def test_other_reason(): assert 1 > 2, [CLOCK[2]]
def test_mixed(): assert "FAIL" == "PASS", [CLOCK[2], "+1V8 too close"]
def test_connected(): assert False, [dict(pads=["U1.A1", "C5.1"], missing=[], connected=False)]
def test_missing(): raise ValueError("Missing +1V8")
""")
    subprocess.run([sys.executable, "-m", "pytest", *more, f"--junitxml={tmp_path}/x.xml", str(tmp_path / "test_a.py")], capture_output=True, cwd=tmp_path)
    found = lr.pytest_findings(tmp_path / "x.xml")
    assert found["test_a::test_good"] == [] and found["test_a::test_finding"] == ["Missing or open power connection U1.A1"]
    kinds = {name.split("::")[1]: [state.cause(t) for t in texts] for name, texts in found.items()}
    assert kinds["test_clock"] == (["fault", "unclear"] if more == ["-vv"] else ["unclear"])      # shortened by pytest: not readable
    assert kinds["test_finding"] == kinds["test_dicts"] == ["open"]
    for name in ("bad", "skip", "other_reason", "mixed", "connected", "missing"):
        assert kinds[f"test_{name}"] == ["unclear"], name
    assert "1 == 2" in found["test_a::test_bad"][0] and "skipped" in found["test_a::test_skip"][0]


def check(name, **count):
    c = lr.Check(name)
    for kind, n in count.items():
        for i in range(n):
            c.add(kind, f"{kind}{i}")
    return c


def test_all_findings_are_kept_in_full():
    c = lr.Check("a")
    for i in range(5):
        c.add("fault", f"{i}" * 300)
    assert len(c.first["fault"]) == 3 and c.all["fault"] == [f"{i}" * 300 for i in range(5)] and c.count["fault"] == 5


def test_report_and_code():
    text, total = lr.report([check("a", open=2), check("b", open=1, fault=1), check("c"), check("d", other=1), check("e", unclear=1)], {"f": "crashed"}, ["head"])
    fault, rest = text.split("## Unclear")
    unclear, rest = rest.split("## Caused only by open tracks")
    assert "| b | 1 | 0 | 1 | fault0 |" in fault and "| e |" not in fault and "| a |" not in fault and "- f: crashed" in fault
    assert "| e | 1 | unclear0 |" in unclear and "| b |" not in unclear
    assert "| a | 2 | open0; open1 |" in rest and "| b | 1 | open0 |" in rest and "| d | 1 |" in rest and "No findings: c." in rest
    assert lr.NOT_PROOF in text and total == dict(fault=1, unclear=1, open=3)
    assert [lr.code_of(dict(fault=f, unclear=u, open=9), lost) for f, u, lost in ((0, 0, {}), (1, 0, {}), (0, 1, {}), (0, 0, {"x": ""}))] == [3, 1, 1, 1]


def test_layout_m_mirrors_the_planes_of_the_committed_spec():
    old = (r.ROOT / "rea/spec.yaml").read_text()
    new = r.mirror(old)
    changed = [(a.strip(), b.strip()) for a, b in zip(old.splitlines(), new.splitlines()) if a != b]
    assert changed == [("In1.Cu: GND", "In4.Cu: GND"), ("In3.Cu: GND", "In2.Cu: GND"), ("In4.Cu: +1V35_VCC_DRAM", "In1.Cu: +1V35_VCC_DRAM")]
    with pytest.raises(SystemExit):
        r.mirror(new)


def test_the_records_follow_the_board_on_the_other_face(tmp_path, monkeypatch):
    """The committed critical.json names the planes of the committed board. On the other layout limits.py called them looser and the gates
    looked for ground on the signal layer."""
    import turned_board
    from rescope import frame, make_critical

    clone, out = tmp_path / "clone", tmp_path / "out"
    subprocess.run(["git", "clone", "-qs", str(r.ROOT), str(clone)], check=True)
    for name in ("tools", "rea"):  # as they are here, committed or not
        shutil.copytree(r.ROOT / name, clone / name, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join([str(clone / "tools"), *(p for p in os.environ["PYTHONPATH"].split(os.pathsep) if p.startswith("/"))]))
    turned_board.write(make_critical.ROOT / r.PCB, clone / r.PCB)
    (clone / "rea/spec.yaml").write_text(turned_board.spec(frame.SPEC.read_text()))
    monkeypatch.setattr(r, "ROOT", clone)
    out.mkdir()
    rel, lost = r.Release(clone, out, tmp_path), {}

    def limits():
        code, text, _ = rel.launch("limits", [sys.executable, clone / "tools/rescope/limits.py"])
        return code, "FAIL     clamps.planes" in text
    assert limits() == (1, True)
    was = r.fit_profiles(rel, lost)
    # The committed board may miss new parts of the schematic. sync_profiles.py then says so, and that is no silent pass
    assert not any("make_critical" in k for k in lost) and any("clamps" in w and "filled_reference" in w for w in was)
    assert limits() == (0, False)
    soc = frame.parts(clone / r.PCB)["U1"].layer
    planes = json.loads((clone / "rea/critical.json").read_text())["clamps"]["planes"]
    assert planes == {"F.Cu": ["In1.Cu", "In3.Cu", "In4.Cu"], "B.Cu": ["In4.Cu", "In2.Cu", "In1.Cu"]}[soc]
    # A plane order that is really worse fails on this face too
    path = clone / "rea/critical.json"
    text = json.loads(path.read_text())
    text["clamps"]["planes"] = planes[:2]
    path.write_text(json.dumps(text))
    assert limits() == (1, True)
    assert not r.fit_profiles(rel, lost) == [] and limits() == (0, False)


def run(*args):
    return subprocess.run([sys.executable, r.__file__, "--rea", "/none", *map(str, args)], capture_output=True, text=True)


def test_base_options_belong_together(tmp_path):
    board = tmp_path / "b.kicad_pcb"
    board.write_text("")
    out = ["--out", tmp_path / "o"]
    for args in (["--base"], ["--board", board], ["--layout", "m"], ["--no-tests"], ["--base", "--board", board], ["--base", "--board", board, "--layout", "x"],
                 ["--base", "--board", board, "--layout", "m", "--online"], ["--base", "--board", tmp_path / "none", "--layout", "m"]):
        assert run(*out, *args).returncode == 2, args
    assert not (tmp_path / "o").exists()


def test_a_board_that_cannot_be_read_is_no_result(tmp_path):
    board = tmp_path / "b.kicad_pcb"
    board.write_text("(kicad_pcb)")
    done = run("--out", tmp_path / "o", "--base", "--board", board, "--layout", "d")
    assert done.returncode == 2 and "NOT A RELEASE PROOF" in done.stdout
    assert not (tmp_path / "o/LAYOUT.md").exists() and not (tmp_path / "o/RELEASE.md").exists() and not (tmp_path / "o/release.json").exists()


def test_every_layout_check_is_in_both_modes():
    """A check that release.py makes on the board is made here too, or is named as left out."""
    scripts = {a.split()[0] for a in r.AUDITS + r.STUDIES}
    assert scripts - {t.split()[0] for t in lr.TOOLS} == set(lr.SCHEMATIC_ONLY)
    for t in lr.TOOLS:
        assert (r.ROOT / "tools" / t.split()[0]).is_file(), t


def test_every_test_file_is_sorted_as_layout_test_or_not():
    chosen = {t.split("::")[0] for t in lr.TESTS}
    assert not chosen & set(lr.TESTS_NOT)
    assert {p.name for p in (r.ROOT / "tools").glob("test_*.py")} == chosen | set(lr.TESTS_NOT)
    limits = (r.ROOT / "tools/test_limits_6l.py").read_text()
    assert all(f"def {name}(" in limits for name in lr.LIMITS)
