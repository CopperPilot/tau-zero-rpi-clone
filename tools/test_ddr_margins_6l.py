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
    row = lambda v=100.: {"DDR_X": dict(setup=v, hold=200.)}
    for ret in dm.RETURNS:
        chosen = [dict(group=g, kind="write", c=dict(zs=z, rise=e, rtt=t), rows=row()) for g in ("byte 0", "byte 1") for z in (29., 40.) for e in (114., 400.) for t in (54., 99.)]
        chosen += [dict(group="commands", kind="command", c=dict(zs=15., rise=114., rtt=None), rows=row(None)), dict(group="byte 0", kind="read", c=dict(zs=46., rise=114., rtt=128.), rows=row(-5.))]
        odt = [dict(group=g, kind="read", c=dict(zs=z, rise=e, rtt=t), rows=row()) for g in ("byte 0", "byte 1") for z in (30.9, 46.) for e in (114., 327.) for t in (36., 48., 60., 75.)]
        odt += [dict(group="commands", kind="command", c=dict(zs=z, rise=e, rtt=None), rows=row()) for z in (29., 34., 40.) for e in (114., 400.)]
        near = [dict(group="byte 0", kind="write", c=dict(zs=60., rise=114., rtt=54.), rows=row(None))]
        for name, cases in dict(chosen=chosen, odt08=odt, near=near).items():
            cases = [r for r in (change(ret, name, r) for r in cases) if r]
            (folder / f"ddr-{ret}-{name}.json").write_text(json.dumps(cases))
    return folder


def test_other_settings_are_printed_and_not_judged(tmp_path, capsys):
    assert list(dm.problems(files(tmp_path))) == []
    out = capsys.readouterr().out
    assert "driver 60 ohm, edge 114 ps" in out and "driver 15 ohm, edge 114 ps" in out and "termination 128 ohm" in out and out.count("100 ps left at DDR_X") == 10
    assert "DRAM_CLK=480" in out and "100 ps skew" in out


@pytest.mark.parametrize("value, words", [(0., "0 ps left"), (-3., "-3 ps left"), (None, "no eye left"), ("never", "no eye left")])
def test_a_margin_that_is_not_positive(tmp_path, value, words):
    def spoil(ret, name, r):
        if (ret, r["kind"], r["group"], r["c"]["rtt"]) == ("planes", "read", "byte 1", 75.):
            r["rows"] = {"DDR_X": dict(setup=100., hold=value)}
        return r
    bad = list(dm.problems(files(tmp_path, spoil)))
    assert len(bad) == 1 and bad[0].startswith("planes, byte 1, read: ") and words in bad[0]


def test_a_case_that_is_missing(tmp_path):
    bad = list(dm.problems(files(tmp_path, lambda ret, name, r: None if ret == "capacitors" and r["c"]["zs"] == 34. else r)))
    assert len(bad) == 1 and bad[0].startswith("capacitors, commands, command: not calculated for")
    (tmp_path / "none").mkdir()
    assert len(list(dm.problems(tmp_path / "none"))) == 10


def test_another_setting_of_the_firmware(tmp_path, monkeypatch):
    text = dm.DEFCONFIG.read_text().replace("CONFIG_DRAM_SUNXI_DX_ODT=0x08080808", "CONFIG_DRAM_SUNXI_DX_ODT=0x07070707")
    (tmp_path / "x_defconfig").write_text(text)
    monkeypatch.setattr(dm, "DEFCONFIG", tmp_path / "x_defconfig")
    assert list(dm.problems(files(tmp_path))) == ["CONFIG_DRAM_SUNXI_DX_ODT is 0x07070707, the cases stand for 0x08080808"]
