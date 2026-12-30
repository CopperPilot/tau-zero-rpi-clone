"""Every row in force in docs/WAIVERS.md names the board it was measured on, and that is the one in the repository (decided on 30 Dec)."""
import hashlib
import re

import pytest
from rescope import waiver_rows as w

HEAD = "# x\n\n| # | Limit | Old | New | Source | Measured | Risk |\n|---|---|---|---|---|---|---|\n"


def row(measured, number="1 ACCEPTED", limit="Length (`groups.A.tolerance_mm`)"):
    return f"| {number} | {limit} | 1 | `2` | s | {measured} | r |\n"


def test_the_rows_in_force_were_measured_on_this_board():
    found = w.rows((w.ROOT / "docs/WAIVERS.md").read_text())
    assert len(found) >= 25
    bad = list(w.unmarked(found, hashlib.md5((w.ROOT / w.BOARD).read_bytes()).hexdigest()[:8]))
    assert not bad, "\n".join(bad)


def test_only_rows_in_force_count_and_none_is_lost():
    text = HEAD + row("1.2 mm") + row("9", "B15 DRAFT") + row("3", "2 ACCEPTED", "`tools/test_x.py` and `a.b`") + row("4", "3 ACCEPTED", "Level, no name") + "\n" + HEAD + row("5", "4 ACCEPTED")
    assert w.rows(text) == [("1", "groups.A.tolerance_mm", "1.2 mm"), ("2", "a.b", "3"), ("3", None, "4")]
    with pytest.raises(ValueError, match="6 cells"):
        w.rows(HEAD + "| 1 ACCEPTED | a | b | c | d | e |\n")


@pytest.mark.parametrize("cell, good", [("1.2 mm (md5 21bb0089)", True), ("1.2 mm, md5 `21bb008936498e82611d0d6eb059ec6c`", True), ("1.2 mm", False), ("1.2 mm on h14 (md5 43e7134c)", False),
                                        ("1.2 mm (md5 21bb0089), before 1.3 (md5 43e7134c)", False), ("1.2 mm (21bb0089)", False)])
def test_a_row_needs_the_mark_of_this_board_and_no_other(cell, good):
    assert (not list(w.unmarked([("1", None, cell)], "21bb0089"))) == good


def test_the_figure_is_compared_at_its_last_digit():
    found = [(str(i), "a", cell) for i, cell in enumerate(("1.37 mm (md5 x)", "**1.371** mm", "1.4 mm", "1.35 mm", "on this board 1.37 mm", "TO BE FILLED IN"))] + [("9", "b", "7"), ("10", None, "8")]
    bad, same, read = w.differences(found, {"a": 1.3707})
    assert same == ["0", "1", "2"] and read == ["9", "10"] and [b.split()[1].rstrip(":") for b in bad] == ["3", "4", "5"]


def test_a_row_does_not_become_a_row_to_be_read_by_hand_silently():
    bad, _, read = w.differences([("13", "local_routes.x.max_mm", "1.37 mm"), ("2", "ddr.supply_ref_ok", "none")], {})
    assert read == ["13", "2"] and len(bad) == 1 and bad[0].startswith("row 13: no check printed")
    assert w.BY_HAND == set("2 3 4 5 6 8 9 10 12 21 25 26 38 39".split())


def test_the_figure_nearest_to_its_limit_is_taken():
    text = "a: docs/WAIVERS.md accepts x.gap 0.2, measured 0.31\nb: docs/WAIVERS.md accepts x.gap 0.2, measured 0.203; docs/WAIVERS.md accepts y 10, measured 9.66"
    assert w.said(text) == {"x.gap": .203, "y": 9.66}


def of_board(text, heading):
    """The boards that a section names in lines "Board md5 `xxxxxxxx`.", up to the next heading of its level."""
    start = re.search(rf"^(#+) {re.escape(heading)}", text, re.M)
    assert start, heading
    rest = text[start.end():]
    end = re.search(rf"^#{{1,{len(start[1])}}} ", rest, re.M)
    return re.findall(r"^Board md5 `([0-9a-f]{8})`\.$", rest[:end.start()] if end else rest, re.M)


@pytest.mark.parametrize("name, heading", [("TABLES.md", "1d."), ("TABLES.md", "5d."), ("TABLES.md", "5e."), ("TABLES.md", "6b."), ("TABLES.md", "9."), ("TABLES.md", "10."), ("STARTUP.md", "")])
def test_the_tables_of_the_copper_were_calculated_on_this_board(name, heading):
    """Voltages in copper, heat, memory timing and start-up change with the layout. Whoever calculates them writes the mark."""
    mark = hashlib.md5((w.ROOT / w.BOARD).read_bytes()).hexdigest()[:8]
    named = of_board((w.ROOT / "docs/fab/electrical" / name).read_text(), heading)
    assert named and set(named) == {mark}, f"{name} {heading} names {', '.join(named) or 'no board'}, the board in the repository is {mark}"


def test_a_mark_counts_only_in_its_own_section():
    text = "# T\n\n### 1d. V\n\nBoard md5 `21bb0089`.\n\n#### part\nBoard md5 `43e7134c`.\n### 1e. W\nBoard md5 `00000000`.\n## 9. X\nBoard md5 21bb0089.\n"
    assert of_board(text, "1d.") == ["21bb0089", "43e7134c"] and of_board(text, "9.") == []
