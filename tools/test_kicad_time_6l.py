import subprocess
import sys
from types import SimpleNamespace

import pytest
from rea_hardware import rail_islands
from rescope import kicad_time


@pytest.fixture
def fresh(monkeypatch):
    monkeypatch.setattr(rail_islands, "subprocess", subprocess)


def test_the_reader_of_the_pads_gets_more_time(fresh, monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr("rea_hardware.route.kicad_python", lambda: "python3")

    def run(args, timeout, **_):
        seen.append(timeout)
        with open(args[-1], "w") as f:
            f.write("{}")
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(subprocess, "run", run)
    rail_islands._read_groups([(tmp_path / "x.kicad_pcb", "refill")])
    kicad_time.use()
    kicad_time.use()
    rail_islands._read_groups([(tmp_path / "x.kicad_pcb", "refill")])
    assert seen == [120, kicad_time.SECONDS]


def test_a_process_that_hangs_or_fails_is_still_an_error(fresh, monkeypatch):
    monkeypatch.setattr(kicad_time, "SECONDS", .2)
    kicad_time.use()
    with pytest.raises(subprocess.TimeoutExpired):
        rail_islands.subprocess.run([sys.executable, "-c", "import time; time.sleep(60)"], timeout=.1, check=True)
    monkeypatch.setattr(kicad_time, "SECONDS", 60)
    with pytest.raises(rail_islands.subprocess.CalledProcessError):
        rail_islands.subprocess.run([sys.executable, "-c", "raise SystemExit(3)"], timeout=60, check=True)


@pytest.mark.parametrize("module", ["check_design", "rescope.control_paths", "rescope.local_power", "rescope.impedance_table"])
def test_every_check_that_reads_the_pads_uses_it(module):
    code = f"import {module}; from rea_hardware import rail_islands; print(type(rail_islands.subprocess).__name__)"
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert run.stdout.split()[-1] == "_Subprocess"
