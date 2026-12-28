"""tools/rescope/command_space.py: 2 track widths between a DDR command line and every other track, on planted boards."""
from types import SimpleNamespace

import pytest

from rea_hardware.gates import GateResult, critical
from rea_hardware.routing import Track
import check_design
import layout_report
import release
from rescope import answers as an
from rescope import command_space as cs
from rescope import limits

LINES = [*(f"DDR_A{i}" for i in range(16)), "DDR_BA0", "DDR_BA1", "DDR_BA2", "DDR_RAS_N", "DDR_CAS_N", "DDR_WE_N", "DDR_CS_N", "DDR_CKE", "DDR_ODT"]


def board(net, gap, other="DDR_A3", w=.1, layer="In2.Cu", sheet=""):
    other = "DDR_A4" if other == net else other
    y = w / 2 + gap + .1
    return SimpleNamespace(tracks=[Track(sheet + net, "In2.Cu", w, (0, 0), (10, 0)), Track(other, layer, .2, (2, y), (5, y))], vias=[], pads=[])


@pytest.mark.parametrize("net", LINES)
def test_every_command_line_is_screened(net):
    """The pipeline does not see one of them."""
    assert not critical.h616_track_gap(net, "SDC0_CLK", .1)
    for gap, ok in ((.12, False), (.199, False), (.2, True)):
        found = [r for r in cs.check(board(net, gap, "SDC0_CLK"), {})[1] if net in r]
        assert (not found) is ok


@pytest.mark.parametrize("net", ["DDR_A0", "DDR_BA2", "DDR_RAS_N", "DDR_CS_N", "DDR_CKE", "DDR_ODT"])
def test_the_gates_own_function_finds_a_line_at_one_width(net):
    """The gate itself passes the same board. With the names mapped it is found, and the answer goes through the waiver path."""
    b = board(net, .1, "SDC0_CLK")
    res = GateResult("x", "x", "x")
    critical._h616(res, b, {})
    assert not res.metrics["h616"]["track_neighbors"] and not any("[vendor]" in f.message for f in res.findings)
    assert cs.gate(b) == {net: ["SDC0_CLK"]} and b.tracks[0].net == net        # a copy is renamed, not the board
    assert cs.check(b, {})[1] and not cs.check(b, {"h616.command_gap_widths": .99})[1]


def test_the_gate_and_the_measurement_agree_on_this_board():
    b = an.Answers(an.ROOT).board
    assert cs.gate(b) == {n: r["neighbours"] for n, r in cs.flagged(b).items() if r["neighbours"]}


def test_every_line_gets_its_own_name_of_the_gate():
    named = cs.names(LINES + ["DDR_BG0", "DDR_VREF", "DDR_ZQ", "DDR_DQ0"])
    assert len(set(named.values())) == len(named) == len(LINES) + 1 and all(critical.h616_track_gap(n, "", 1.) == 2 for n in named.values())
    assert (named["DDR_A0"], named["DDR_CS_N"], named["DDR_CKE"], named["DDR_ODT"]) == ("DDR_CA0", "DDR_CS0", "DDR_CKE0", "DDR_ODT0")
    with pytest.raises(ValueError):
        cs.names(["DDR_A0", "DDR_CA0"])


def test_a_gate_that_disagrees_with_the_measurement_is_said(monkeypatch):
    monkeypatch.setattr(cs, "gate", lambda b: {"DDR_A9": ["+1V8"]})
    assert "disagree" in cs.check(board("DDR_A9", .1, "+3V3"), {})[1][0]


def test_the_lines_of_this_board_are_the_ones_that_the_pipeline_leaves_out():
    nets = {n for n in an.Answers(an.ROOT).board.nets() if n and n.startswith("DDR_")}
    seen = {n for n in nets if critical.h616_track_gap(n, "", .1)}
    assert {n for n in nets if cs.command(n)} == set(LINES) and nets - seen - set(LINES) == {"DDR_VREF", "DDR_ZQ"}
    assert "DDR_RST_N" in seen                          # reset is with the pipeline


def test_an_unknown_ddr_name_is_screened_too():
    assert cs.command("DDR_BG0") and cs.command("/DDR3/DDR_A3")
    assert not any(map(cs.command, ("DDR_DQ3", "DDR_CK_P", "DDR_VREF", "DDR_ZQ", "SDC0_CLK", "GND", "", None)))


@pytest.mark.parametrize("other, layer, found", [("GND", "In2.Cu", False), ("+1V35_VCC_DRAM", "In2.Cu", True), ("DDR_DQ1", "In2.Cu", True),
                                                 ("DDR_VREF", "In2.Cu", True), ("DDR_A3", "F.Cu", False)])
def test_the_neighbours_are_those_of_the_pipelines_screen(other, layer, found):
    assert bool(cs.check(board("DDR_A9", .1, other, layer=layer), {})[1]) is found


def test_the_width_is_that_of_the_line_and_both_lines_are_judged():
    b = board("DDR_A9", .3)                             # 3 widths of A9, 1.5 widths of A3
    rows, bad = cs.check(b, {})
    assert len(bad) == 1 and bad[0].startswith("DDR_A3") and rows["DDR_A3"]["widths"] == pytest.approx(1.5) and rows["DDR_A9"]["widths"] is None


def test_the_length_below_two_widths():
    row = cs.check(board("DDR_A9", .1, "+3V3"), {})[0]["DDR_A9"]
    assert row["mm"] == pytest.approx(3 + 2 * (.35 ** 2 - .25 ** 2) ** .5, abs=1e-3) and row["length"] == pytest.approx(10) and row["neighbours"] == ["+3V3"]


def test_two_neighbours_beside_one_place_count_once():
    """On a slanted track, where two cut pieces do not lie on exactly the same line."""
    b = SimpleNamespace(vias=[], pads=[], tracks=[Track("DDR_A9", "In2.Cu", .1, (.013, .007), (9.021, 5.293)), Track("+3V3", "In2.Cu", .1, (-.1, .2), (8.9, 5.481)),
                                                  Track("SDC0_D0", "In2.Cu", .1, (.1, -.18), (9.1, 5.106)), Track("SDC0_D1", "In2.Cu", .1, (.05, .21), (6.03, 3.72))])
    row = cs.check(b, {})[0]["DDR_A9"]
    assert row["neighbours"] == ["+3V3", "SDC0_D0", "SDC0_D1"] and 9 < row["mm"] <= row["length"] + 1e-6


def test_a_board_without_command_lines_is_no_pass():
    assert cs.check(board("SDC0_D0", .1, "+3V3"), {})[1]


def test_only_the_accepted_row_answers_and_never_beside_vref():
    b = board("DDR_A9", .15, "+3V3")
    for waived, ok in (({}, False), ({"h616.command_gap_widths": 1.4}, True), ({"h616.command_gap_widths": 1.6}, False), ({"h616.single_gap_widths": 1.}, False), ({"h616.pair_gap_widths": .5}, False), ({"ddr.ca_via_diff": .5}, False)):
        assert (not cs.check(b, waived)[1]) is ok
    assert cs.check(board("DDR_ODT", .15, "DDR_VREF"), {"h616.command_gap_widths": 1., "h616.single_gap_widths": 1.})[1]
    assert not {"h616.single_gap_widths", "h616.command_gap_widths"} & set(limits.waived())


@pytest.mark.parametrize("net", ["DDR_DQ3", "DDR_DM0", "DDR_RST_N", "DDR_DQS0_P"])
def test_the_row_of_the_command_lines_answers_no_other_line(net):
    b, text = board(net, .15, "+3V3"), "H616 DDR 2W single / 4W pair edge spacing screen flags 1 neighbors"
    for name in ("h616.command_gap_widths", "h616.single_gap_widths", "h616.pair_gap_widths"):
        answer = an.Answers(an.ROOT, waived={name: 1.})
        answer.board = b
        assert bool(answer("board.critical", net, f"[vendor] {text}")) is (name == ("h616.pair_gap_widths" if net.endswith("_P") else "h616.single_gap_widths"))


def test_the_three_runners_have_it_and_read_its_findings(capsys, monkeypatch):
    script = "rescope/command_space.py"
    assert [script] in check_design.AUDITS and script in release.AUDITS and script in layout_report.TOOLS and "command_space.py" in release.PROVES["R6.03"][1]
    monkeypatch.setattr("sys.argv", ["command_space.py"])
    with pytest.raises(SystemExit) as stop:
        cs.main()
    out = capsys.readouterr().out
    assert stop.value.code == 1 and len(layout_report.messages(1, out, "")) == out.count("ERROR ") > 10
