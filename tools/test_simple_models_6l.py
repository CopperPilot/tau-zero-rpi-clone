"""tools/simple_models.py: committed files are what it makes, valid and of the data sheet's size, and --check finds what is not."""
import re
import shutil

import pytest

import simple_models as sm


def test_committed_models_are_current_and_two_runs_are_equal(tmp_path):
    assert not list(sm.stale())
    sm.make(tmp_path / "a")
    sm.make(tmp_path / "b")
    a, b = ({p.relative_to(tmp_path / d): p.read_bytes() for p in (tmp_path / d).rglob("*") if p.is_file()} for d in "ab")
    assert a and a == b


@pytest.fixture
def library(tmp_path, monkeypatch):
    for name in ("LIB", "SHAPES"):
        shutil.copytree(getattr(sm, name), tmp_path / getattr(sm, name).name)
        monkeypatch.setattr(sm, name, tmp_path / getattr(sm, name).name)
    return tmp_path


def test_check_finds_a_changed_a_lost_and_an_unreferenced_model(library):
    assert not list(sm.stale())
    model = next(iter(sorted(sm.SHAPES.glob("*.step"))))
    text = model.read_text()
    model.write_text(text.replace("1.", "2.", 1))
    assert list(sm.stale())
    model.unlink()
    assert list(sm.stale())
    model.write_text(text)
    assert not list(sm.stale())
    foot = sm.LIB / f"{next(iter(sm.PARTS))}.kicad_mod"
    foot.write_text(re.sub(r"\n\t\(model .*?\n\t\)", "", foot.read_text(), flags=re.S))
    assert list(sm.stale())


def test_solids_have_the_size_of_the_table():
    pytest.importorskip("OCP")
    import mechanical_check as mc

    for name, row in sm.PARTS.items():
        path = next(p for p in sm.SHAPES.glob("*.step") if name.startswith(p.stem) or p.stem.startswith(name))
        x0, y0, z0, x1, y1, z1 = mc.solid_box(path)
        want = row[0]
        assert abs(z0) < 1e-6 and abs(z1 - want[2]) < .001
        assert x1 - x0 >= want[0] - .001 and y1 - y0 >= want[1] - .001 and x1 - x0 < want[0] + .8 and y1 - y0 < want[1] + .8, name
