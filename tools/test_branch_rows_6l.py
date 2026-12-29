"""tools/rescope/branch_rows.py: a row is printed only with values of a board that meets it, and WAIVERS.md can take it as it is."""
import copy

import pytest

from rescope import branch_rows as br
from rescope import control_paths as cp
from rescope import limits


@pytest.fixture
def report():
    legs = [(f"{a}-{b}", mm) for a, b, mm in cp.ROUTES] + [("-".join(pair), mm) for pair, mm in cp.SIGNAL_PATHS.items()]
    return dict(board_sha256="0123456789abcdef", routes={name: dict(max_mm=mm, mm=mm / 2, passed=True) for name, mm in legs},
                tracks={"SDC0_CMD": dict(mm=20., max_mm=cp.STORAGE_MM), "LRADC": dict(mm=60., max_mm=cp.OUTLINE_MM), "Net-(U1B-PG0)": dict(mm=5., max_mm=cp.SERIES_MM)},
                nets={"DP40.3": dict(net="I2C1_SDA_PI8", pf=11.8, max_pf=15.), "U1.J3": dict(net="SDC0_D0", pf=12., max_pf=24.)}, clocks={"U1.K1-TF1.5": dict(mm=45.3, max_mm=cp.STORAGE_MM)},
                matched={leg: dict(port=port, off_mm=-10.8, max_mm=mm) for port, (_, data, mm) in cp.MATCH.items() for leg in data},
                refill=dict(connections=[dict(pads=pair, connected=True) for pair in cp.FEEDS]))


def test_six_rows_that_the_table_can_take(report, tmp_path, capsys):
    rows, wrong = br.table(report, 25)
    assert not wrong and [row.split()[1] for row in rows] == [str(n) for n in range(25, 31)]
    assert "45.3 mm" in rows[2] and "10.8 mm" in rows[5] and all("0123456789ab" in row and row.count("|") == 8 for row in rows)
    text = (cp.BOARD.parents[1] / "docs/WAIVERS.md").read_text().splitlines()
    last = max(i for i, line in enumerate(text) if line.startswith("| ") and " ACCEPTED |" in line)
    (tmp_path / "docs").mkdir()
    assert all(" DRAFT |" in row and "ACCEPTED" not in row for row in rows)
    (tmp_path / "docs/WAIVERS.md").write_text("\n".join(text[:last + 1] + [row.replace(" DRAFT |", " ACCEPTED |", 1) for row in rows] + text[last + 1:]))
    before, said = limits.waived(), capsys.readouterr().err
    assert limits.waived(tmp_path) == before and capsys.readouterr().err == said      # limits of a test: nothing for the gates to take over


@pytest.mark.parametrize("row, where, name, key, value", [
    ("C1", "routes", "U1.G17-RH6.1", "mm", None), ("C1", "nets", "DP40.3", "pf", 15.1), ("C1", "tracks", "LRADC", "mm", 95.1), ("C1", "routes", "U1.L18-J1.14", "mm", None), ("C1", "routes", "U1.L18-CS20.1", "mm", 10.1), ("C2", "routes", "RS1.1-CS3.1", "mm", 30.9),
    ("C3", "clocks", "U1.K1-TF1.5", "mm", 50.9), ("C3", "tracks", "SDC0_CMD", "mm", 51.), ("C4", "routes", "U1.A6-R33.2", "mm", 7.7),
    *(("C3", "routes", leg, "mm", mm) for leg in ("TF1.7-U1.J3", "TF1.8-U1.J2", "TF1.1-U1.L3", "TF1.2-U1.L2", "U61.1-R38.2") for mm in (60., None)),
    ("C3", "nets", "U1.J3", "pf", 24.1), ("C4", "tracks", "Net-(U1B-PG0)", "mm", 7.7),
    ("C6", "matched", "U1.B5-UW1.19", "off_mm", -12.8), ("C6", "matched", "U1.B5-UW1.19", "off_mm", None)])
def test_a_row_the_board_does_not_meet_is_left_out(report, row, where, name, key, value):
    bad = copy.deepcopy(report)
    bad[where][name][key] = value
    rows, wrong = br.table(bad, 25)
    assert len(rows) == 5 and len(wrong) == 1 and wrong[0].startswith(f"{row}: ")
    assert str(25 + list(br.ROWS).index(row)) not in [r.split()[1] for r in rows]


def test_an_open_supply_end(report):
    report["refill"]["connections"][0]["connected"] = False
    rows, wrong = br.table(report, 25)
    assert len(rows) == 5 and wrong[0].startswith("C5: ")


def test_the_next_number_is_free():
    text = (cp.BOARD.parents[1] / "docs/WAIVERS.md").read_text()
    assert f"| {br.next_number(text)} ACCEPTED" not in text and f"| {br.next_number(text) - 1} ACCEPTED" in text
