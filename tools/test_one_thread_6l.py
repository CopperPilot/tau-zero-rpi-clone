import os
from pathlib import Path
import subprocess
import sys

import one_thread

TOOLS = Path(__file__).parent


def test_settings_are_copied_and_the_users_stay(tmp_path, monkeypatch):
    mine = tmp_path / "10.0"
    mine.mkdir()
    (mine / "fp-lib-table").write_text("(fp_lib_table)")
    monkeypatch.setenv("KICAD_CONFIG_HOME", str(tmp_path))
    ours = one_thread.use()
    assert ours != tmp_path and os.environ["KICAD_CONFIG_HOME"] == str(ours)
    assert (ours / "10.0/kicad_advanced").read_text() == "MaximumThreads=1\n"
    assert (ours / "10.0/fp-lib-table").read_text() == "(fp_lib_table)"
    assert [p.name for p in mine.iterdir()] == ["fp-lib-table"]
    assert one_thread.use() == ours


def test_the_command_sees_it_and_its_exit_code_counts(tmp_path):
    show = "import os, sys, pathlib as p; print(p.Path(os.environ['KICAD_CONFIG_HOME'], '10.0/kicad_advanced').read_text()); sys.exit(3)"
    env = {**os.environ, "KICAD_CONFIG_HOME": str(tmp_path), "TMPDIR": str(tmp_path)}
    run = subprocess.run([sys.executable, TOOLS / "one_thread.py", sys.executable, "-c", show], capture_output=True, text=True, env=env)
    assert run.returncode == 3 and run.stdout.strip() == "MaximumThreads=1"
    assert not list(tmp_path.iterdir())  # the copy is gone again


def test_the_release_and_the_package_use_it():
    for name in ("release.py", "review_package.py"):
        assert "    one_thread.use()\n" in (TOOLS / name).read_text().split("\ndef main():")[1], name
