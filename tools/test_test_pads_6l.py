"""The test pads in docs/fab/test-pads.md, in its pictures and in BRINGUP.md are those of the board (R5.06)."""
from pathlib import Path

import pytest
from rescope import test_pads as tp
from shapely import box


def test_table_pictures_and_guide_are_those_of_this_board():
    said = list(tp.differences(tp.BOARD))
    assert not said, "\n".join(said)


def pad(ref, net, x, y, face="B.Cu"):
    return dict(ref=ref, pin=f"{ref}.1", net=net, x=x, y=y, kx=x + 116, ky=y + 90, faces=[face], shape=box(x - .5, y - .5, x + .5, y + .5))


def planted():
    test = {n: pad(n, "+3V3", 3. * i, 20., "F.Cu" if n == "TP16" else "B.Cu") for i, n in enumerate(tp.WANTED)}
    test["TP10"], test["TP13"], test["TP11"] = pad("TP10", "GND", 10, 10), pad("TP13", "PWRON", 13, 14), pad("TP11", "GND", 30, 10)
    return test


def test_the_nearest_ground_pad_is_on_the_same_face_and_the_neighbour_has_another_net():
    test = planted()
    test["TP16"] = pad("TP16", "GND", 13, 15, "F.Cu")
    near = pad("R1", "+5V", 13, 16)
    got = {r["name"]: r for r in tp.rows(test, [*test.values(), near, pad("R2", "PWRON", 13, 15)])}
    assert got["TP13"]["ground"] == (5., "TP10") and got["TP16"]["ground"] is None
    assert got["TP13"]["other"] == (pytest.approx(1.), "R1.1", "+5V")
    assert got["TP10"]["ground"] == (20., "TP11")


def test_the_words_of_the_start_step_name_both_pads():
    assert tp.touch(planted()) == ("**TP13** (back, KiCad 129.00, 104.00) to the GND pad **TP10** (back, KiCad 126.00, 100.00, 5.0 mm away)")


@pytest.mark.parametrize("change", ["table", "picture", "guide position", "guide net", "missing"])
def test_a_difference_is_seen(change, tmp_path, monkeypatch):
    test = planted()
    test.update({n: pad(n, net, test[n]["x"], 20.) for n, net in (("TP12", "GND"), ("TP16", "GND"), ("TP1", "Net-(U1C-FEL)"), ("TP14", "Net-(DP40-Pin_8)"), ("TP15", "Net-(DP40-Pin_10)"))})
    monkeypatch.setattr(tp, "files", lambda pcb: {tp.PAGE: "table", "test-pads-back.svg": "back"})
    monkeypatch.setattr(tp, "pads", lambda pcb: (None, test, []))
    fab, guide = tmp_path / "docs/fab", tmp_path / "firmware/BRINGUP.md"
    fab.mkdir(parents=True)
    guide.parent.mkdir()
    (fab / tp.PAGE).write_text("table")
    (fab / "test-pads-back.svg").write_text("back")
    words = "| TP10, TP11, TP12 GND | GND |\n" + "".join(f"| {n} | {'GND' if n == 'TP16' else 'PWRON' if n == 'TP13' else '+3V3'} |\n" for n in tp.WANTED if n not in ("TP10", "TP11", "TP12"))
    words += f"## 0.\n{tp.touch(test)}\n{tp.touch(test)}\n"
    guide.write_text(words)
    assert not list(tp.differences("b", tmp_path))
    if change == "table":
        (fab / tp.PAGE).write_text("old")
    elif change == "picture":
        (fab / "test-pads-back.svg").write_text("old")
    elif change == "guide position":
        guide.write_text(words.replace("129.00", "129.01", 1))
    elif change == "guide net":
        guide.write_text(words.replace("| TP4 | +3V3 |", "| TP4 | +5V |"))
    else:
        (fab / tp.PAGE).unlink()
    assert len(list(tp.differences("b", tmp_path))) == 1


def test_a_board_without_the_pads_is_an_error(monkeypatch):
    class Seen:
        x0 = y0 = 0.
        board = type("B", (), {"pads": []})
    monkeypatch.setattr(tp.hc, "Seen", lambda pcb: Seen)
    with pytest.raises(ValueError, match="none, wanted TP1 to TP16"):
        tp.pads(Path("b"))
