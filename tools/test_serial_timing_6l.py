"""tools/rescope/serial_timing/run.sh ends well only if every script did and the board stayed the same. The calculation itself takes minutes and is not run here."""
import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

RUN = Path(__file__).resolve().parent / "rescope/serial_timing"
sys.path.insert(0, str(RUN))
import rules  # noqa: E402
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


GROUND = {"In1.Cu": 1578, "In3.Cu": 1477}


def test_a_filled_board_goes_on():
    rules.fills(GROUND, 1942, [])


@pytest.mark.parametrize("areas, empty", [({}, []), ({"In1.Cu": 1578}, []), (GROUND | {"In3.Cu": 900}, []), (GROUND, ["+3V3"])])
def test_a_board_without_its_fills_stops(areas, empty):
    with pytest.raises(rules.Stop):
        rules.fills(areas, 1942, empty)


def broken():
    raise ValueError("not joined")


def test_only_direct_voltages_may_be_left_out(capsys):
    assert rules.way("ACC_5V", broken) is None
    assert "ACC_5V" in capsys.readouterr().out
    for net in ("BT_UART_RTS_N", "SPI1_MOSI", "ACC_5V_EN"):
        with pytest.raises(rules.Stop, match=net):
            rules.way(net, broken)
    assert rules.way("BT_UART_RTS_N", lambda: "line") == "line"


def test_an_unreadable_case_is_the_worst():
    assert rules.worst([3, 5, 4], max) == 5
    assert rules.worst([3, None, 4], max) is None and rules.worst([], max) is None
    lines = {"D2": dict(su=None), "D3": dict(su=6.4)}
    assert rules.least(lines, "su") == ("UNREADABLE on D2", False)
    assert rules.least(lines | {"D2": dict(su=6.28)}, "su") == ("6.28 D2", True)
    assert rules.figure(None, 6) == "UNREADABLE"


def test_a_stop_is_an_error_for_the_shell():
    done = subprocess.run([sys.executable, "-c", "import rules; raise rules.Stop('x')"], cwd=RUN, capture_output=True, text=True)
    assert done.returncode == 1 and "STOP: x" in done.stderr


def test_the_scripts_drop_no_error_in_silence():
    """Errors are caught in two places: rules.way, and times() of timing.py, whose None rules.worst takes as the worst case."""
    caught = {p.name: re.findall(r"except.*", p.read_text()) for p in RUN.glob("*.py")}
    assert {k: v for k, v in caught.items() if v} == {"rules.py": ["except Exception as error:"], "timing.py": ["except StopIteration: return None"]}
    for name in ("clock_crosstalk.py", "line_crosstalk.py"):
        assert (RUN / name).read_text().count("rules.way(net,") == 1
    assert "\nrules.fills(" in (RUN / "clocklink.py").read_text()


def test_how_the_return_is_shared():
    """In3 over a supply on In4, 0.300 mm away, with GND on In1, 0.407 mm away behind the empty In2."""
    assert rules.carried("A", .3, .407, 1.) == (1., rules.OHM_ALONE)
    assert rules.carried("B", .3, .407, 0.) == (1., rules.OHM_ALONE)
    part, ohm = rules.carried("B", .3, .407, 1.)
    assert part == pytest.approx(.576, abs=.001) and ohm == rules.OHM_SHARED
    half, between = rules.carried("B", .3, .407, .5)
    assert half == pytest.approx((1 + part) / 2) and rules.OHM_SHARED < between < rules.OHM_ALONE
    assert rules.carried("B", .3, .3, 1.)[0] == pytest.approx(.5)
    assert rules.carried("B", .3, .2, 1.)[0] < part < rules.carried("B", .3, .8, 1.)[0]      # nearer GND takes more
