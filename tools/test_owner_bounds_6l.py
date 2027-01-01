"""tools/rescope/owner_bounds.py: a board that is worse than the letter of 1 Jan is red, and a figure that is missing or of another board too."""
import json
from types import SimpleNamespace as N

import pytest
from test_ddr_gate_6l import results

import release
from rescope import owner_bounds as ob
from rescope.sd_plane import Gap

LETTER = {name: bound for name, (_, bound, *_) in ob.BOUNDS.items()}


def worse(found):
    return [name for name, *_, bad in ob.judge(found) if bad]


def test_the_figures_of_the_letter_pass_and_each_worse_one_fails():
    assert worse(LETTER) == []
    for name, (_, bound, digits, sign) in ob.BOUNDS.items():
        step = 10. ** -digits
        assert worse(LETTER | {name: bound + sign * step}) == [name]
        assert worse(LETTER | {name: bound + sign * .4 * step}) == []      # the rounding of the letter
        assert worse(LETTER | {name: bound + sign * .6 * step}) == [name]
        assert worse(LETTER | {name: bound - sign * step}) == []


@pytest.mark.parametrize("name", LETTER)
@pytest.mark.parametrize("value", [None, float("nan"), float("inf")])
def test_a_figure_that_is_missing_is_no_pass(name, value):
    assert worse(LETTER | {name: value}) == [name]


def test_the_bounds_stand_in_the_letter():
    text = (release.ROOT / "docs/fab/OWNER-LETTER-3.md").read_text()
    for words in ("50 of 55 signal vias", "2.27 mm away", "133 to", "92 to", "603 to", "cut ten small slots", "longest 0.43 mm", "4.94 and 5.17 mm in all",
                  "The other ground layer is whole there", "set-up time is 6.25 ns", "6.37 mm without ground beside it, longest 1.87 mm", "0.30 V", "0.61 V", "set-up time is inside the limit"):
        assert words in text, words


def test_another_figure_in_a_text_for_jlcpcb_is_red():
    said = {name: figure for name, (_, figure, _) in ob.TEXTS.items()}
    other = lambda found: [row[0] for row in ob.changed(found) if row[-1]]
    assert other(said) == [] and other({}) == list(said)
    for name, (_, figure, digits) in ob.TEXTS.items():
        assert all(other(said | {name: figure + step}) == [name] for step in (10. ** -digits, -10. ** -digits)) and other(said | {name: None}) == [name]
    text = (release.ROOT / "docs/fab/OWNER-LETTER-3.md").read_text()
    for words in ("Our board is 65 x 30 mm", "26 parts are closer", "a chip antenna at 0.30 mm", "an 0201 inductor at 0.73 mm", "The gap between the two bodies is only 0.14 mm"):
        assert words in text, words


def test_the_vias_are_counted():
    via = lambda net, x: N(net=net, x=x, y=0.)
    board = N(vias=[via("GND", 0.), via("DDR_A0", .635), via("DDR_A1", .64), via("DDR_ZQ", 2.), via("DDR_VREF", 9.), via("HTX0_P", 9.)])
    first, second = list(ob.BOUNDS)[:2]
    assert ob.vias(board) == {first: 2, second: 2.}
    assert ob.vias(N(vias=board.vias[1:]))[second] == float("inf")
    assert ob.vias(N(vias=board.vias[:1])) == {}


def test_the_slots_are_counted_without_the_own_vias():
    gaps = [Gap(.43, "In2.Cu", (0, 0), False, 0.), Gap(.3, "In2.Cu", (0, 0), True, .3), Gap(.3, "In2.Cu", (0, 0), False, .2)]
    got = ob.planes({"SD D0": (30., gaps), "SD D1": (0., []), "SDIO D2": (25., gaps[:1])})
    assert got["SD D0, slots apart from its own vias"] == 2 and got["SD D0, all gaps, mm"] == pytest.approx(1.03)
    assert got["SD D0, slots without GND on the other layer, mm"] == pytest.approx(.2) and got["SDIO D2, longest gap, mm"] == .43
    assert not any(name.startswith("SD D1") for name in got)


def test_the_time_left_is_read_from_the_files_of_this_board(tmp_path):
    for name, cases in results().items():
        (tmp_path / name).write_text(json.dumps(cases))
    assert ob.memory(tmp_path, "a" * 32) == {}
    (tmp_path / "board.md5").write_text("a" * 32 + "\n")
    got = ob.memory(tmp_path, "a" * 32)
    assert {k: round(v) for k, v in got.items()} == {"time left, write, ps": 118, "time left, read, ps": 91, "time left, commands, ps": 113}      # h15a, docs/rescope/FINDINGS.md 0a
    assert ob.memory(tmp_path, "b" * 32) == {}
    name = "ddr-capacitors-chosen.json"
    (tmp_path / name).write_text(json.dumps(results()[name][1:]))
    assert "time left, write, ps" not in ob.memory(tmp_path, "a" * 32)


def test_the_worst_lines_are_read(tmp_path):
    def text(peak, setup="7.06"):
        return ("b.kicad_pcb " + "a" * 32 + " WL\nWORST 1 %: set-up 7.07 D2 (B) (at least 6 ns) | hold 3.83 D2 (B) (at least 2 ns, not provable) | peak without / with crosstalk: far end 35 ohm "
                "0.12 D2 (A) / 0.29 D2 (A), 25 ohm 0.42 D2 (A) / 0.60 D2 (A) (at most 0.5 V) | U1, far side 15 ohm 0.00 D2 (A) / 0.26 D2 (A) (at most 0.3 V)\n"
                f"WORST 3 %: set-up {setup} D2 (B) (at least 6 ns) | hold 3.83 D2 (B) (at least 2 ns, not provable) | peak without / with crosstalk: far end 35 ohm -0.13 D2 (A) / 0.30 D2 (A), "
                f"25 ohm 0.44 D2 (A) / {peak} D2 (A) (at most 0.5 V) | U1, far side 15 ohm 0.01 D2 (A) / 0.26 D2 (A) (at most 0.3 V)\n")
    (tmp_path / "WL.txt").write_text(text("0.61"))
    assert ob.serial(tmp_path, "a" * 32) == {"radio, set-up, ns": 7.06, "radio, peak at 35 ohm, V": .30, "radio, peak at 25 ohm, V": .61}
    assert ob.serial(tmp_path, "b" * 32) == {}
    (tmp_path / "WL.txt").write_text(text("0.61", "UNREADABLE"))
    assert ob.serial(tmp_path, "a" * 32) == {}


def test_the_run_makes_the_comparison():
    text = (release.ROOT / "tools/release.py").read_text()
    body = text[text.index("def calculations(rel):"):text.index("def refill(")]
    assert "serial_timing/run.sh" in body and "owner_bounds.py" in body and 'f"OWNER BOUNDS kept, board md5 {mark}"' in body


def port(ps, margin):
    """One side of a port as pair_link.usb() gives it"""
    return {"tdr": {1.: {"by_shape": {"linear": 100.}}, 10.: {"by_shape": {"linear": 700., "boxcars": ps, "gaussian": 720.}}}, "send": {(40.5, 1., 300.): (50., 400.), (49.5, 10., 500.): (margin, 380.)}}


def test_point_f_is_judged_by_the_worst_side_edge_and_margin():
    rows = {"USB0 A": port(735., 40.), "USB0 B": port(799.9, 33.), "USB1 A": port(700., 38.), "USB1 B": port(759., 45.), "USB2": port(900., -5.)}
    got = ob.sockets(rows)
    names = [n for n in ob.BOUNDS if ob.BOUNDS[n][0] == "F"]
    assert [got[n] for n in names] == [799.9, 33., 759., 38.] and worse(LETTER | got) == []
    assert worse(LETTER | ob.sockets(rows | {"USB0 B": port(800.1, 33.)})) == [names[0]]
    assert worse(LETTER | ob.sockets(rows | {"USB1 A": port(700., 0.)})) == [names[3]]
    missing = {n: LETTER[n] for n in LETTER if n not in names}
    assert worse(missing | ob.sockets({k: v for k, v in rows.items() if k != "USB1 B"})) == names[2:]          # one side of the plug is not a port
    assert worse(missing | ob.sockets(rows | {"USB0 A": {"tdr": {1.: {"by_shape": {"linear": 1.}}}, "send": {}}})) == names[:2]
    assert worse(missing | ob.sockets({})) == names


def test_point_f_has_the_assumptions_of_the_owner():
    """BRIEF.md, 1 Jan, F: 10 pF in the SoC, 0.5 pF at an open contact, worst of three pulse shapes"""
    assert ob.pair_link.CONTACT == .5e-12 and ob.SOC_PF == 10. in ob.pair_link.SOC_PF_USB and len(ob.pair_link.SHAPES) == 3
    assert {n: b[1] for n, b in ob.BOUNDS.items() if b[0] == "F" and "ps" in n} == {"USB0, longest time outside 70 to 110 ohm, ps": 800, "USB1, longest time outside 70 to 110 ohm, ps": 800}
