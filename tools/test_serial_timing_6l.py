"""tools/rescope/serial_timing/run.sh ends well only if every script did and the board stayed the same. The calculation itself takes minutes and is not run here."""
import os
from pathlib import Path
import subprocess

import pytest

RUN = Path(__file__).resolve().parent / "rescope/serial_timing"
STUB = """#!/bin/bash
case "$1" in *{bad}) exit 1;; esac
case "$1" in *timing.py) echo "WORST 1 %: set-up 6.28 D2"; {also};; *) echo "{{}}" > "$4";; esac
"""


@pytest.fixture
def go(tmp_path):
    board = tmp_path / "b.kicad_pcb"
    board.write_text("board")
    board.with_suffix(".kicad_pro").write_text("{}")

    def run(bad="none", also=":", out="out"):
        stub = tmp_path / "py"
        stub.write_text(STUB.format(bad=bad, also=also))
        stub.chmod(0o755)
        done = subprocess.run([RUN / "run.sh", board, tmp_path / out], capture_output=True, text=True, env=dict(os.environ, PYTHON=str(stub)))
        return done.returncode, done.stdout.splitlines()[-1]
    run.board = board
    return run


def test_a_good_run_names_the_board(go):
    code, last = go()
    assert code == 0 and last.startswith("SERIAL TIMING DONE, board md5 ") and len(last.split()[-1]) == 32


@pytest.mark.parametrize("bad", ["clock_crosstalk.py", "line_crosstalk.py", "timing.py"])
def test_a_script_that_fails_stops_the_run(go, bad):
    code, last = go(bad)
    assert code == 1 and last.startswith("SERIAL TIMING FAIL")


def test_a_board_that_changes_stops_the_run(go):
    code, last = go(also='echo x >> "$2"')
    assert code == 1 and "the board changed" in last


def test_old_results_are_not_used(go):
    assert go()[0] == 0
    code, last = go()
    assert code == 1 and "must be new" in last


def test_a_missing_board_stops_the_run(go):
    go.board.unlink()
    assert go()[0] == 1


def test_no_script_reads_a_file_outside_the_repository():
    assert not [p.name for p in RUN.iterdir() if p.is_file() and "/media/" in p.read_text()]
