"""tools/rescope/release_figures.sh calculates only with the rea-hardware that the release is pinned to."""
import os
from pathlib import Path
import subprocess
import sys

import release

ROOT = Path(__file__).resolve().parents[1]


def run(out, rea, part="start"):
    env = dict(os.environ, PYTHON=sys.executable, PYTHONPATH=str(rea / "src"))
    return subprocess.run([ROOT / "tools/rescope/release_figures.sh", out, part], env=env, capture_output=True, text=True)


def checkout(path):
    """A checkout with the package, at a commit of its own."""
    (path / "src/rea_hardware").mkdir(parents=True)
    (path / "src/rea_hardware/__init__.py").write_text("")
    (path / "EXPERIMENTS.md").write_text(f"## {release.PIN[0]}\n")
    git = ["git", "-C", path, "-c", "user.name=x", "-c", "user.email=x"]
    for command in (["init", "-q"], ["add", "."], ["commit", "-qm", "x"]):
        subprocess.run([*git, *command], check=True)
    return path


def test_another_commit_stops_before_the_first_calculation(tmp_path):
    r = run(tmp_path / "out", checkout(tmp_path / "rea"))
    assert r.returncode == 2 and "STOP: no calculation started" in r.stdout and release.PIN[1] in r.stderr
    assert not (tmp_path / "out").exists()


def test_an_unknown_part_is_no_pass(tmp_path):
    r = run(tmp_path / "out", tmp_path, "stat")
    assert r.returncode == 1 and "no part stat" in r.stdout
