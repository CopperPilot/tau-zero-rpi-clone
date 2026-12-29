"""Run KiCad with one thread, so that a zone refill of one board always gives the same bytes.

    python tools/one_thread.py kicad-cli pcb drc --refill-zones --save-board -o drc.rpt hardware/tau-zero-rpi-clone.kicad_pcb

With several threads KiCad 10.0.4 fills touching zones of one net in one of two shapes, up to 0.0003 mm2 apart, at random: 3 of 618 zones changed
at each refill of one board. With one thread six refills gave one file. release.py and review_package.py work this way, so the
board has to be saved this way too before the commit. The user's own KiCad settings are copied and stay as they are.
"""
import atexit
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

SETTING = "MaximumThreads=1\n"  # KiCad's advanced setting, file kicad_advanced beside its other settings


def use():
    """Every KiCad started from here on uses one thread. A second call changes nothing."""
    home = Path(os.environ.get("KICAD_CONFIG_HOME") or Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "kicad")
    if (home / "10.0/kicad_advanced").is_file() and (home / "10.0/kicad_advanced").read_text() == SETTING:
        return home
    ours = Path(tempfile.mkdtemp(prefix="kicad-one-thread-"))
    atexit.register(shutil.rmtree, ours, ignore_errors=True)
    if (home / "10.0").is_dir():
        shutil.copytree(home / "10.0", ours / "10.0")
    (ours / "10.0").mkdir(exist_ok=True)
    (ours / "10.0/kicad_advanced").write_text(SETTING)
    os.environ["KICAD_CONFIG_HOME"] = str(ours)
    return ours


if __name__ == "__main__":
    use()
    sys.exit(subprocess.run(sys.argv[1:]).returncode)
