"""tools/rescope/ddr_gate.sh lets a board through only if all four runs are there and every judged margin is above 0.

tools/data/ddr_gate_cases.json: real results of board h15a (md5 fb736464), 30 Dec 2026, [setup, hold] in ps of every net in every judged case. "h15a" as shipped,
"h15a_write_45_ohm" the write cases with 45 ohm in place of 40 ohm. The gate runs with these in place of the 7 minutes of ddrset.py; the verdict is that of the real ddr_margins.py.
"""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
STORED = json.loads((ROOT / "tools/data/ddr_gate_cases.json").read_text())


def results(write=None, change=None):
    """{file: cases} as ddrset.py writes them"""
    out = {}
    for name, cases in (STORED["h15a"] | (STORED[write] if write else {})).items():
        out[name] = [r | dict(c=dict(r["c"]), rows={n: dict(setup=a, hold=b) for n, (a, b) in r["rows"].items()}) for r in cases]
        for r in out[name] if change else ():
            change(name, r)
    return out


STAND_IN = """import json, sys
from pathlib import Path
here = Path(__file__).parent
name = "ddr-%s-%s.json" % tuple(sys.argv[3:5])
todo = json.loads((here / "todo.json").read_text())
if name == todo.get("broken"):
    sys.exit("something broke")
if name == todo.get("cut"):
    Path(sys.argv[5]).write_text('[{"group"')
elif name != todo.get("missing"):
    Path(sys.argv[5]).write_text(json.dumps(todo["results"][name]))
if todo.get("touch"):
    Path(sys.argv[1]).write_text("another board")
"""


@pytest.fixture
def gate(tmp_path):
    """run(which results, what goes wrong) -> (exit code, output). A copy of the scripts with a stand-in for ddrset.py."""
    here = tmp_path / "repo/tools/rescope"
    here.mkdir(parents=True)
    for name in ("ddr_gate.sh", "ddr_margins.py"):
        shutil.copy(ROOT / "tools/rescope" / name, here)
    config = "firmware/u-boot/configs/tau-zero_defconfig"
    (tmp_path / "repo" / config).parent.mkdir(parents=True)
    shutil.copy(ROOT / config, tmp_path / "repo" / config)
    (here / "ddrset.py").write_text(STAND_IN)
    board = tmp_path / "b.kicad_pcb"
    board.write_text("a board")
    board.with_suffix(".kicad_pro").write_text("{}")

    def run(cases=None, change=None, **wrong):
        (here / "todo.json").write_text(json.dumps(dict(wrong, results=cases or results())))
        if change:
            path = tmp_path / "repo" / config
            path.write_text(path.read_text().replace(*change))
        done = subprocess.run([here / "ddr_gate.sh", board, tmp_path / "out"], capture_output=True, text=True, env=dict(os.environ, PYTHON=sys.executable))
        return done.returncode, done.stdout
    run.board, run.md5 = board, hashlib.md5(b"a board").hexdigest()
    return run


def test_the_shipped_settings_pass_and_the_output_names_board_and_settings(gate):
    code, out = gate()
    assert code == 0 and out.splitlines()[-2:] == ["Calculated margins only: the memory timing is accepted by the owner, not proven.", f"DDR GATE PASS, board md5 {gate.md5}"]
    assert out.startswith(f"Board {gate.board}, md5 {gate.md5}\n")
    for text in ("DRAM_CLK=480", "DRAM_SUNXI_DX_DRI=0x0e0e0e0e", "driver 29 to 40 ohm", "118 ps left at", "91 ps left at", "113 ps left at"):
        assert text in out


def test_45_ohm_in_the_results_is_no_complete_set(gate):
    """The judge takes 29 to 40 ohm, so a set without 40 ohm is not complete."""
    code, out = gate(results("h15a_write_45_ohm"))
    assert code == 1 and "DDR GATE FAIL" in out.splitlines()[-1] and "capacitors, byte 0, write: 8 of 16 cases not calculated, first zs=40.0" in out


def test_a_margin_below_zero_fails_and_is_named(gate):
    """The same figures judged as if 45 ohm were our drive, as on 30 Dec with the full calculation: -229 ps at DDR_DQ6."""
    def as_ours(name, r):
        r["c"]["zs"] = 40. if r["c"]["zs"] == 45. else r["c"]["zs"]
    code, out = gate(results("h15a_write_45_ohm", as_ours))
    assert code == 1 and "NOT POSITIVE capacitors, byte 0, write: -229 ps left at DDR_DQ6\n1 finding(s)" in out
    assert out.splitlines()[-1].startswith("DDR GATE FAIL: a margin is not positive or a case is missing") and gate.md5 in out.splitlines()[-1]


def test_not_a_number_and_a_lost_net_fail(gate):
    def spoil(name, r):
        if name == "ddr-capacitors-chosen.json" and r["group"] == "byte 0":
            r["rows"]["DDR_DQ6"]["setup"] = float("nan")
        if name == "ddr-planes-odt08.json" and r["group"] == "commands":
            del r["rows"]["DDR_CS_N"]
    code, out = gate(results(change=spoil))
    assert code == 1 and "capacitors, byte 0, write: no eye left at DDR_DQ6" in out and "planes, commands, command: DDR_CS_N missing in 12 cases\n2 finding(s)" in out


@pytest.mark.parametrize("name", ["ddr-capacitors-chosen.json", "ddr-capacitors-odt08.json", "ddr-planes-chosen.json", "ddr-planes-odt08.json"])
@pytest.mark.parametrize("wrong, words", [("broken", "ended with exit code 1"), ("missing", "left no readable result"), ("cut", "left no readable result")])
def test_one_run_that_is_broken_or_missing(gate, name, wrong, words):
    code, out = gate(**{wrong: name})
    _, ret, which = name.removesuffix(".json").split("-")
    assert code == 1 and out.splitlines()[-1] == f"DDR GATE FAIL: run {ret} {which} {words}"


def test_an_old_folder_is_refused(gate):
    assert gate()[0] == 0
    code, out = gate()
    assert code == 1 and "must be new" in out.splitlines()[-1]


def test_other_settings_of_the_firmware(gate):
    code, out = gate(change=("CONFIG_DRAM_SUNXI_DX_DRI=0x0e0e0e0e", "CONFIG_DRAM_SUNXI_DX_DRI=0x0a0a0a0a"))
    assert code == 1 and "CONFIG_DRAM_SUNXI_DX_DRI is 0x0a0a0a0a, the cases stand for 0x0e0e0e0e" in out


def test_a_board_that_changes_on_the_way(gate):
    code, out = gate(touch=True)
    assert code == 1 and "the board changed" in out.splitlines()[-1]


def test_no_board_or_no_project_file(gate):
    gate.board.with_suffix(".kicad_pro").unlink()
    code, out = gate()
    assert code == 1 and "no .kicad_pro" in out
    gate.board.unlink()
    code, out = gate()
    assert code == 1 and "no board" in out
