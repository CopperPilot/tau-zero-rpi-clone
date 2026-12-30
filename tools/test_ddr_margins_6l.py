"""tools/rescope/ddrset.py gives the figures of board h14 again, and ddr_margins.py judges the shipped settings only."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from rescope import ddr_margins as dm

ROOT = Path(__file__).resolve().parents[1]
H14, H14_MD5 = "fafcec934e", "43e7134c15531fd5d3220aa7164365e2"                 # commit on fab/trial-h14 that holds the board
DDRSET_MD5 = "458de66bdc0267af784e3c429eccab89"                                # the script that made the figures of h14 in TABLES.md section 9


def test_the_script_is_the_one_of_the_figures():
    assert hashlib.md5((ROOT / "tools/rescope/ddrset.py").read_bytes()).hexdigest() == DDRSET_MD5


def test_h14_gives_its_figures_again(tmp_path):
    """Takes about 3 minutes. Needs the commit with h14 (git fetch origin fab/trial-h14)."""
    for end in ("kicad_pcb", "kicad_pro"):
        got = subprocess.run(["git", "-C", ROOT, "show", f"{H14}:hardware/tau-zero-rpi-clone.{end}"], capture_output=True)
        if got.returncode:
            pytest.skip("NOT CHECKED: the commit with board h14 is not here, git fetch origin fab/trial-h14")
        (tmp_path / f"h14.{end}").write_bytes(got.stdout)
    board = tmp_path / "h14.kicad_pcb"
    assert hashlib.md5(board.read_bytes()).hexdigest() == H14_MD5
    least = {}
    for name in ("chosen", "odt08"):
        out = tmp_path / f"{name}.json"
        subprocess.run([sys.executable, ROOT / "tools/rescope/ddrset.py", board, ROOT / "tools/rescope", "capacitors", name, out], check=True)
        cases = json.loads(out.read_text())
        for group, kind in dm.WANTED:
            if dm.JUDGED[kind][0] == name:
                ps, net, _ = dm.worst([r for r in cases if (r["group"], r["kind"]) == (group, kind) and dm.JUDGED[kind][1](r["c"])])
                least[group, kind] = round(ps), net
    assert least == {("byte 0", "write"): (116, "DDR_DQ4"), ("byte 1", "write"): (198, "DDR_DM1"), ("byte 0", "read"): (91, "DDR_DQ5"), ("byte 1", "read"): (109, "DDR_DQ15"),
                     ("commands", "command"): (113, "DDR_CS_N")}


def files(folder, change=lambda ret, name, r: r):
    """What ddrset.py writes, every margin 100 ps, and one case of other settings without an eye."""
    row = lambda group, kind, v=100.: {n: dict(setup=v, hold=200.) for n in dm.NETS[group, kind]}
    case = lambda group, kind, corner, v=100.: dict(group=group, kind=kind, c=dict(zip(dm.CORNER, corner)), level=list(corner[-1]), rows=row(group, kind, v))
    for ret in dm.RETURNS:
        sets = dict(chosen=[case("commands", "command", (15., 114., 1., .75, None, (.16, .09)), None), case("byte 0", "read", (46., 114., 1.4, 1., 128., (.05, .05)), -5.)],
                    odt08=[case("byte 0", "read", (46., 114., 1.4, 1., 36., (.05, .05)))], near=[case("byte 0", "write", (60., 114., 1., 1.4, 54., (.135, .09)), None)])
        for group, kind in dm.WANTED:
            name, _, corners = dm.JUDGED[kind]
            sets[name] += [case(group, kind, c) for c in sorted(corners, key=str)]
        for name, cases in sets.items():
            cases = [r for r in (change(ret, name, r) for r in cases) if r]
            (folder / f"ddr-{ret}-{name}.json").write_text(json.dumps(cases))
    return folder


def test_other_settings_are_printed_and_not_judged(tmp_path, capsys):
    assert list(dm.problems(files(tmp_path))) == []
    out = capsys.readouterr().out
    assert "driver 60 ohm, edge 114 ps" in out and "driver 15 ohm, edge 114 ps" in out and "termination 128 ohm" in out and out.count(" 100 ps left at DDR_") == 10
    assert "DRAM_CLK=480" in out and "100 ps skew" in out


@pytest.mark.parametrize("value, words", [(0., "0 ps left"), (-3., "-3 ps left"), (None, "no eye left"), ("never", "no eye left"),
                                          (float("nan"), "no eye left"), (float("inf"), "no eye left"), (True, "no eye left")])
def test_a_margin_that_is_not_positive(tmp_path, value, words):
    def spoil(ret, name, r):
        if (ret, r["kind"], r["group"], r["c"]["rtt"]) == ("planes", "read", "byte 1", 75.):
            r["rows"]["DDR_DQ12"] = dict(setup=100., hold=value)
        return r
    bad = list(dm.problems(files(tmp_path, spoil)))
    assert len(bad) == 1 and bad[0].startswith("planes, byte 1, read: ") and words in bad[0]


def test_every_margin_not_a_number(tmp_path):
    def spoil(ret, name, r):
        if name == "chosen":
            r["rows"] = {n: dict(setup=float("nan"), hold=float("nan")) for n in r["rows"]}
        return r
    bad = list(dm.problems(files(tmp_path, spoil)))
    assert len(bad) == 4 and all("write: no eye left" in b for b in bad)


def test_a_case_that_is_missing(tmp_path):
    bad = list(dm.problems(files(tmp_path, lambda ret, name, r: None if ret == "capacitors" and r["c"]["zs"] == 34. else r)))
    assert len(bad) == 1 and bad[0].startswith("capacitors, commands, command: 4 of 12 cases not calculated, first zs=34.0")
    (tmp_path / "none").mkdir()
    assert len(list(dm.problems(tmp_path / "none"))) == 10


def test_one_corner_that_is_missing_although_each_value_is_there(tmp_path):
    gone = lambda ret, name, r: None if ret == "planes" and r["kind"] == "write" and (r["c"]["zs"], r["c"]["rise"], r["c"]["rtt"]) == (40., 114., 54.) else r
    bad = list(dm.problems(files(tmp_path, gone)))
    assert [b[:48] for b in bad] == ["planes, byte 0, write: 2 of 16 cases not calcula", "planes, byte 1, write: 2 of 16 cases not calcula"]
    one = lambda ret, name, r: None if (ret, r["group"], r["c"]["rtt"], r["c"]["zs"], r["c"]["rise"], r["c"]["cl"], r["level"][0]) == ("planes", "byte 0", 60., 46., 327., 3., .05) else r
    (tmp_path / "b").mkdir()
    bad = list(dm.problems(files(tmp_path / "b", one)))
    assert len(bad) == 1 and bad[0].startswith("planes, byte 0, read: 1 of 48 cases not calculated")


@pytest.mark.parametrize("group, kind, net, every", [("byte 0", "write", "DDR_DQ6", True), ("byte 1", "write", "DDR_DM1", False), ("byte 1", "read", "DDR_DQ15", False), ("commands", "command", "DDR_CS_N", False)])
def test_a_net_that_is_missing(tmp_path, group, kind, net, every):
    """In every case, or in one only."""
    seen = []
    def drop(ret, name, r):
        if (ret, r["group"], r["kind"]) == ("capacitors", group, kind) and name == dm.JUDGED[kind][0] and dm.JUDGED[kind][1](r["c"]) and (every or not seen):
            seen.append(r["rows"].pop(net))
        return r
    bad = list(dm.problems(files(tmp_path, drop)))
    assert bad == [f"capacitors, {group}, {kind}: {net} missing in {len(seen)} cases"]


def test_cases_without_any_net(tmp_path):
    def empty(ret, name, r):
        if (ret, name, r["group"]) == ("capacitors", "chosen", "byte 0"):
            r["rows"] = {}
        return r
    assert list(dm.problems(files(tmp_path, empty))) == [f"capacitors, byte 0, write: {n} missing in 16 cases" for n in dm.NETS["byte 0", "write"]]


def test_the_corners_and_nets_are_those_of_ddrset():
    """Counts of the real results of 30 Dec 2026."""
    assert [len(dm.JUDGED[k][2]) for k in ("write", "read", "command")] == [16, 48, 12] and [len(dm.NETS[g]) for g in dm.WANTED] == [9, 9, 8, 8, 25]
    real = json.loads((ROOT / "tools/data/ddr_gate_cases.json").read_text())["h15a"]
    for ret in dm.RETURNS:
        for group, kind in dm.WANTED:
            cases = [r for r in real[f"ddr-{ret}-{dm.JUDGED[kind][0]}.json"] if (r["group"], r["kind"]) == (group, kind)]
            assert {dm.corner(r) for r in cases} == dm.JUDGED[kind][2] and len(cases) == len(dm.JUDGED[kind][2]) and all(set(r["rows"]) == set(dm.NETS[group, kind]) for r in cases)


def test_another_setting_of_the_firmware(tmp_path, monkeypatch):
    text = dm.DEFCONFIG.read_text().replace("CONFIG_DRAM_SUNXI_DX_ODT=0x08080808", "CONFIG_DRAM_SUNXI_DX_ODT=0x07070707")
    (tmp_path / "x_defconfig").write_text(text)
    monkeypatch.setattr(dm, "DEFCONFIG", tmp_path / "x_defconfig")
    assert list(dm.problems(files(tmp_path))) == ["CONFIG_DRAM_SUNXI_DX_ODT is 0x07070707, the cases stand for 0x08080808"]
