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
    assert cs.kind(net) == "command" and cs.required(net, "SDC0_CLK", .1) == pytest.approx(.2)
    for gap, ok in ((.12, False), (.199, False), (.2, True)):
        found = [r for r in cs.check(board(net, gap, "SDC0_CLK"), {})[1] if net in r]
        assert (not found) is ok


@pytest.mark.parametrize("net", ["DDR_A0", "DDR_BA2", "DDR_RAS_N", "DDR_CS_N", "DDR_CKE", "DDR_ODT"])
def test_the_gates_own_function_finds_a_line_at_one_width(net):
    """board.critical flags the line under its own name, and the answer goes through the waiver path."""
    b = board(net, .1, "SDC0_CLK")
    res = GateResult("x", "x", "x")
    critical._h616(res, b, {})
    assert res.metrics["h616"]["track_neighbors"] == {net: ["SDC0_CLK"]} and [f.where for f in res.findings if "[vendor]" in f.message] == [net]
    assert cs.gate(b) == {net: ["SDC0_CLK"]}
    assert cs.check(b, {})[1] and not cs.check(b, {"h616.command_gap_widths": .99})[1]


def test_the_gate_and_the_measurement_agree_on_this_board():
    b = an.Answers(an.ROOT).board
    assert cs.gate(b) == {n: r["neighbours"] for n, r in cs.flagged(b).items() if r["neighbours"]}


def test_a_gate_that_disagrees_with_the_measurement_is_said(monkeypatch):
    monkeypatch.setattr(cs, "gate", lambda b: {"DDR_A9": ["+1V8"]})
    assert "disagree" in cs.check(board("DDR_A9", .1, "+3V3"), {})[1][0]


def test_every_ddr_net_of_this_board_has_its_kind_and_the_pipeline_screens_it():
    b = an.Answers(an.ROOT).board
    nets = {n for n in b.nets() if n and n.startswith("DDR_")}
    assert {n for n in nets if cs.command(n)} == set(LINES) == cs.COMMANDS and not cs.unknown(b)
    assert {n for n in nets if not cs.kind(n)} == {"DDR_VREF", "DDR_ZQ"} == {n for n in nets if not critical.h616_track_gap(n, "", .1)}
    assert cs.kind("DDR_RST_N") == "single" and {n for n in nets if cs.kind(n) == "pair"} == {f"DDR_{n}_{h}" for n in ("CK", "DQS0", "DQS1") for h in "PN"}


def test_the_kind_goes_by_our_list():
    assert cs.command("/DDR3/DDR_A3")
    assert not any(map(cs.command, ("DDR_DQ3", "DDR_CK_P", "DDR_VREF", "DDR_ZQ", "SDC0_CLK", "GND", "", None)))


@pytest.mark.parametrize("net", ["DDR_BG0", "DDR_A16", "DDR_CA0", "DDR_CS1", "DDR_ALERT_N"])
def test_a_ddr_name_that_nobody_listed_is_an_error_and_no_row_answers_it(net):
    """Also far from every neighbour, and beside listed lines that pass."""
    b = board(net, .15, "SDC0_CLK")
    b.tracks.append(Track("DDR_A9", "In2.Cu", .1, (0, 9), (10, 9)))
    rows = {"h616.command_gap_widths": .1, "h616.single_gap_widths": .1, "h616.pair_gap_widths": .1}
    assert [r for r in cs.check(b, rows)[1] if r.startswith(f"{net}: no known kind")]
    answer = an.Answers(an.ROOT, waived=rows)
    answer.board = b
    assert not answer("board.critical", net, "[vendor] H616 DDR 2W single / 4W pair edge spacing screen flags 1 neighbors")
    land = SimpleNamespace(tracks=b.tracks[1:], vias=[], pads=[SimpleNamespace(net=net)])       # not routed yet
    assert [r for r in cs.check(land, rows)[1] if r.startswith(f"{net}: no known kind")]


def test_a_line_that_the_pipeline_does_not_screen_is_an_error(monkeypatch):
    """rea-hardware before v412 knew no DDR3 names. There this tool must not pass."""
    old = critical.h616_track_gap
    monkeypatch.setattr(critical, "h616_track_gap", lambda net, other, width: 0. if net == "DDR_A9" else old(net, other, width))
    assert any(r.startswith("DDR_A9: the pipeline does not screen it") for r in cs.check(board("DDR_A9", 1., "+3V3"), {})[1])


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
    assert {k: v for k, v in limits.waived().items() if k.startswith("h616.")} == {"h616.single_gap_widths": 1.025, "h616.command_gap_widths": 1.016, "h616.pair_gap_widths": 2.}  # rows 27 to 29


@pytest.mark.parametrize("net", ["DDR_DQ3", "DDR_DM0", "DDR_RST_N", "DDR_DQS0_P", "DDR_A9", "DDR_RAS_N", "DDR_ODT"])
def test_each_kind_of_line_has_its_own_row(net):
    b, text = board(net, .15, "+3V3"), "H616 DDR 2W single / 4W pair edge spacing screen flags 1 neighbors"
    kind = "pair" if net == "DDR_DQS0_P" else "command" if net in LINES else "single"
    for name in ("h616.command_gap_widths", "h616.single_gap_widths", "h616.pair_gap_widths"):
        answer = an.Answers(an.ROOT, waived={name: 1.})
        answer.board = b
        assert bool(answer("board.critical", net, f"[vendor] {text}")) is (name == f"h616.{kind}_gap_widths")


def test_the_three_runners_have_it_and_read_its_findings(capsys, monkeypatch):
    script = "rescope/command_space.py"
    assert [script] in check_design.AUDITS and script in release.AUDITS and script in layout_report.TOOLS and "command_space.py" in release.PROVES["R6.03"][1]
    monkeypatch.setattr("sys.argv", ["command_space.py"])
    with pytest.raises(SystemExit) as stop:      # with the rows in force nothing is left on the board of the repository
        cs.main()
    assert not stop.value.code and "ERROR" not in capsys.readouterr().out
    monkeypatch.setattr(limits, "waived", lambda *_: {})      # without them it is red
    with pytest.raises(SystemExit) as stop:
        cs.main()
    out = capsys.readouterr().out
    assert stop.value.code == 1 and len(layout_report.messages(1, out, "")) == out.count("ERROR ") > 10
