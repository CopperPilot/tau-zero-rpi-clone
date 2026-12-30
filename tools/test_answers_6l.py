"""tools/rescope/answers.py and decap_loads.py: only an accepted waiver or a measurement answers a finding of a gate, on planted boards."""
import copy
from dataclasses import asdict
import json
import math
import re
from types import SimpleNamespace

import pytest

from rea_hardware import decap, routing
from rea_hardware.gates import GateResult
from rea_hardware.gates import routing as gates

import check_design
import release
from rescope import answers as an
from rescope import decap_loads as dl
from rescope import limits

ROOT = an.ROOT
SPREAD = "DDR_CA: lengths spread {} mm (longest DDR_CS_N 23.04, shortest DDR_A4 13.11); allowed 2.5 mm"
HEAD = "# T\n\n| # | Limit | Old | New | Source | Measured | Risk |\n|---|---|---|---|---|---|---|\n"
ROW = "| 1 ACCEPTED | Length spread (`groups.DDR_CA.tolerance_mm`) | 2.5 mm | `10.0` mm | a source | 9.93 | a risk |\n"
FINDING = dict(severity="error", where="DDR_CA", message=SPREAD.format("9.93"))


def workspace(tmp_path, text):
    for name in ("docs", "hardware"):
        (tmp_path / name).mkdir()
    (tmp_path / "docs/WAIVERS.md").write_text(text)
    (tmp_path / "hardware/x.kicad_pcb").write_text("")
    return tmp_path


# ---------------------------------------------------------------- waivers

@pytest.mark.parametrize("name,text,holds", [
    ("accepted", HEAD + ROW, True),
    ("no table", "# T\n", False),
    ("row deleted", HEAD, False),
    ("not accepted", HEAD + ROW.replace(" ACCEPTED", ""), False),
    ("draft", HEAD + ROW.replace("1 ACCEPTED", "D8"), False),
    ("only under Drafts", HEAD + "\n## Drafts, NOT applied\n\n" + HEAD[5:] + ROW, False),
    ("refused", HEAD + ROW.replace("ACCEPTED", "REFUSED"), False),
    ("without the name of the limit", HEAD + ROW.replace("(`groups.DDR_CA.tolerance_mm`)", "spec.yaml DDR_CA"), False),
    ("another group", HEAD + ROW.replace("DDR_CA", "DDR_BYTE1"), False),
    ("wildcard", HEAD + ROW.replace("groups.DDR_CA.", "groups.*."), False),
    ("tighter value", HEAD + ROW.replace("`10.0`", "`9.9`"), False),
    ("no value", HEAD + ROW.replace("`10.0` mm", "wider"), False),
    ("in a comment", HEAD + "<!--\n" + ROW + "-->\n", False)])
def test_only_the_accepted_row_reaches_the_gates(name, text, holds, tmp_path):
    answer = an.Answers(workspace(tmp_path, text))
    stand, gone = an.left("board.high_speed", [FINDING], answer)
    critical = answer("board.critical", "DDR_CA", "[high_speed] " + FINDING["message"])
    assert (not stand and len(gone) == 1 and "docs/WAIVERS.md" in gone[0]) is holds
    assert bool(critical and critical[0]) is holds
    row, = release.gates([], False, answer)(0, json.dumps(dict(results=[dict(id="board.high_speed", status="FAIL", findings=[FINDING])])))
    assert row[1] is holds and ("answered" in row[2]) is holds
    assert (check_design.uncleared(dict(status="FAIL", metrics={}, findings=[{**FINDING, "message": "[high_speed] " + FINDING["message"]}]),
                                   lambda *a: ("cleared", "") if (s := answer("board.critical", *a)) and s[0] else ("real", "")) == []) is holds


def test_a_row_covers_its_own_value_group_and_gate(tmp_path):
    answer = an.Answers(workspace(tmp_path, HEAD + ROW))
    said = lambda gate, where, text: bool((r := answer(gate, where, text)) and r[0])  # noqa: E731
    assert said("board.high_speed", "DDR_CA", SPREAD.format("9.99")) and not said("board.high_speed", "DDR_CA", SPREAD.format("10.00"))  # can be 10.004
    assert not said("board.high_speed", "DDR_CA", SPREAD.format("10.11"))
    assert not said("board.high_speed", "DDR_BYTE0", SPREAD.format("2.96").replace("DDR_CA", "DDR_BYTE0"))
    assert not said("board.high_speed", "DDR_CA", "DDR_CA: 21 nets miss 50 ohm: ['DDR_A0 58 ohm on In2.Cu at 0.1 mm']")
    assert not said("board.ddr", "DDR_CA", SPREAD.format("9.93")) and not said("board.contract", "DDR_CA", SPREAD.format("9.93"))
    assert not said("board.high_speed", "DDR_CA", SPREAD.format("9.93") + " and one more thing")


def test_the_row_of_this_board_and_the_strict_limit_beside_it():
    """The waived value stands in docs/WAIVERS.md only. The spec and the profile keep 2.5, and 2.5 is what limits.py holds them to without the row."""
    assert limits.waived()["groups.DDR_CA.tolerance_mm"] == 10.
    for group, most in {"DDR_CA": 2.5, "DDR_BYTE0": 1.25, "DDR_BYTE1": 1.25, "DDR_DQS0": .1, "DDR_DQS1": .1}.items():
        name = f"groups.{group}.tolerance_mm"
        assert limits.current()[name]["value"] == most == json.loads(limits.BASELINE.read_text())[name]["value"]


@pytest.mark.parametrize("group,value,row,fails", [("DDR_CA", 10., True, False), ("DDR_CA", 10.1, True, True), ("DDR_CA", 10., False, True), ("DDR_BYTE1", 1.3, True, True)])
def test_a_wider_spread_in_the_profile_needs_the_row(group, value, row, fails, monkeypatch):
    """The baseline had 44 and 21 mm from the ten-layer board, so 44 mm in rea/spec.yaml passed."""
    now, name = limits.current(), f"groups.{group}.tolerance_mm"
    now[name] = {**now[name], "value": value}
    real = limits.waived()
    monkeypatch.setattr(limits, "waived", lambda: real if row else {k: v for k, v in real.items() if k != name})
    assert (name in {r[0] for r in limits.failures(json.loads(limits.BASELINE.read_text()), now)}) is fails


def test_a_route_row_works_like_any_other(monkeypatch):
    """The owner's rows for eight local routes are read the same way: with the row its value holds, a longer one or a missing row fails."""
    now, name = limits.current(), "local_routes.U9.C2-R54.1.max_mm"
    now[name] = {**now[name], "value": 1.4}
    old, real = json.loads(limits.BASELINE.read_text()), {k: v for k, v in limits.waived().items() if k != name}
    failed = lambda: name in {r[0] for r in limits.failures(old, now)}  # noqa: E731
    monkeypatch.setattr(limits, "waived", lambda: real)
    assert failed()
    monkeypatch.setattr(limits, "waived", lambda: {**real, name: 1.4})
    assert not failed()
    now[name]["value"] = 1.41
    assert failed()


@pytest.mark.parametrize("gate,where,text,name,least,most", [
    ("board.ddr", "DDR_DM1", "via counts in byte - byte 1 differ by 2 (DDR_DM1 2, DDR_DQ10 0; allowed 0, x)", "ddr.data_via_diff", 1, 2),
    ("board.ddr", "DDR_A0", "via counts in the CA group differ by 2 (DDR_A0 2, DDR_A1 0; allowed 1, x)", "ddr.ca_via_diff", 1, 2),
    ("board.route_quality", "DDR_BYTE1", "via counts differ by 2 inside the group: every net", "ddr.data_via_diff", 1, 2),
    ("board.route_quality", "DDR_CA", "DDR_A11: routed length is 3.233x the shortest octilinear path (m)", "route_quality.DDR_CA.detour", 3.233, 3.24),
    ("board.decoupling", "CD2", "CD2 GND pad has no via contacting refilled copper within 0.7 mm (nearest 0.85 mm)", "decoupling.gnd_via_mm", .85, .86),
    ("board.decoupling", "C54", "C54 (47uF, +0V9_VDD_SYS) is 4.1 mm from U1.F8, the nearest ball of its rail (bulk cap)", "decoupling.C54.ball_mm", 4.1, 5)])
def test_the_other_limits_wait_for_a_row(gate, where, text, name, least, most, tmp_path):
    root = workspace(tmp_path, HEAD)
    ask = lambda **row: bool((r := an.Answers(root, waived=row).waiver(gate, where, text)) and r[0])  # noqa: E731
    assert name not in limits.waived() and not ask()
    assert not ask(**{name: least}) and ask(**{name: most})


def test_a_bulk_row_covers_its_own_capacitor_only(tmp_path):
    """Draft B17. CP7 has no row: it belongs to the output of LP2, and a small capacitor or another one is never covered."""
    answer = an.Answers(workspace(tmp_path, HEAD), waived={"decoupling.C54.ball_mm": 5, "decoupling.CP7.ball_mm": 12, "decoupling.CD9.ball_mm": 12})
    say = lambda text: answer.waiver("board.decoupling", "", text)  # noqa: E731
    assert say("C54 (47uF, +0V9_VDD_SYS) is 4.1 mm from U1.F8, the nearest ball of its rail (bulk cap)")
    for text in ("C53 (22uF, +0V9_VDD_CPU) is 3.4 mm from U1.H8, the nearest ball of its rail (bulk cap)",
                 "CP7 (10uF, +0V9_VDD_CPU) is 6.0 mm from U1.L8, the nearest ball of its rail (bulk cap)",
                 "CD9 (100nF, +1V35_VCC_DRAM) is 4.0 mm from U1.L9, the nearest ball of its rail"):
        assert not say(text)


def test_a_distance_to_a_ball_is_measured_not_read_from_the_text(tmp_path):
    """The gate prints one decimal. 4.08 mm passes a row of 4.1, 4.12 mm does not, and a text about another distance counts at its largest."""
    text = "C54 (47uF, +0V9_VDD_SYS) is 4.1 mm from U1.F8, the nearest ball of its rail (bulk cap)"
    for mm, good in ((4.08, True), (4.1, True), (4.12, False), (3.9, False), (None, False)):
        (tmp_path / str(mm)).mkdir()
        answer = an.Answers(workspace(tmp_path / str(mm), HEAD), waived={"decoupling.C54.ball_mm": 4.1})
        answer.__dict__["balls"] = {} if mm is None else {"C54": mm}
        assert bool(answer.waiver("board.decoupling", "", text)) == good, mm


def test_cp15_needs_its_own_row(tmp_path):
    """Draft B35: 1 uF for the memory lines. The rule of 3 mm stands: without the row, or as another part, value or rail it is a finding."""
    text = "CP15 (1uF, +1V35_VCC_DRAM) is 9.1 mm from U1.L13, the nearest ball of its rail"

    def say(text, **row):
        root = tmp_path / str(len(list(tmp_path.iterdir())))
        root.mkdir()
        answer = an.Answers(workspace(root, HEAD), waived={k.replace("__", "."): v for k, v in row.items()})
        answer.__dict__["balls"] = {"CP15": 9.094}
        return bool(answer.waiver("board.decoupling", "", text))
    row = {"decoupling__CP15__ball_mm": 9.1}
    assert say(text, **row) and not say(text) and not say(text, decoupling__C54__ball_mm=12)
    for other in (text.replace("CP15", "CD5"), text.replace("1uF", "100nF"), text.replace("+1V35_VCC_DRAM", "+1V8"), text.replace("9.1", "9.2")):
        assert not say(other, **row)


def test_byte_0_has_no_waiver(tmp_path):
    answer = an.Answers(workspace(tmp_path, HEAD), waived={"ddr.data_via_diff": 2})
    assert not answer.waiver("board.ddr", "DDR_DM0", "via counts in byte - byte 0 differ by 2 (DDR_DM0 2, DDR_DQ1 0; allowed 0, x)")
    assert not answer.waiver("board.route_quality", "DDR_BYTE0", "via counts differ by 2 inside the group: every net")


# ---------------------------------------------------------------- capacitors

@pytest.fixture(scope="module")
def board():
    pcb, = (ROOT / "hardware").glob("*.kicad_pcb")
    return routing.load(pcb, pcb.with_suffix(".kicad_pro")), decap.values(pcb), dl.netlist(pcb.with_suffix(".kicad_sch"))


def moved(board, cap=None, to=None, edit=None):
    """Loads of a copy of the board with a capacitor put at a point, or 0.5 mm beside a pad, and the capacitors as the gate sees them."""
    bd, values, nets = copy.deepcopy(board[0]), board[1], copy.deepcopy(board[2])
    at = {f"{p.ref}.{p.num}": p for p in bd.pads}
    for name, spot in ((cap, to),) if cap else ():
        x, y = (at[spot].x + .5, at[spot].y) if isinstance(spot, str) else spot
        dx, dy = x - at[f"{name}.1"].x, y - at[f"{name}.1"].y
        for p in bd.pads:
            if p.ref == name:
                p.x, p.y = p.x + dx, p.y + dy
    if edit:
        edit(bd, nets)
    return dl.Loads(bd, values, nets), {c.ref: c for c in decap.audit(bd).caps}


def message(caps, ref):
    c = caps[ref]
    return f"{ref} (100nF, +3V3) is {c.dist:.1f} mm from {c.ball[0]}.{c.ball[1]}, the nearest ball of its rail"


def test_the_gate_measures_the_capacitor_of_the_sd_card_to_the_card():
    """On 28 Dec CC5 stood 0.6 mm from the card socket and failed for 25.7 mm to U1.D7. Since v413 the gate reads the loads from the schematic."""
    pcb, = (ROOT / "hardware").glob("*.kicad_pcb")
    res = GateResult("x", "electrical", "x")
    gates.check_decoupling(res, "main", SimpleNamespace(pcb=pcb, pro=pcb.with_suffix(".kicad_pro"), sch=pcb.with_suffix(".kicad_sch")))
    assert res.metrics["decoupling:main"]["loads"] == "schematic"
    loads = dl.load(pcb)
    far = {f.where for f in res.findings if f.severity == "error" and "of its rail" in f.message}
    assert far.isdisjoint(ref for ref, (_, gap, most) in loads.caps.items() if gap <= most) and loads.caps["CC5"][0] == "TF1.4"
    stand, gone = an.left("board.decoupling", [asdict(f) for f in res.findings], an.Answers(ROOT))
    assert sum(f.severity == "error" for f in res.findings) == len(stand) + len(gone)


def test_a_distance_to_a_supply_pin_is_read_like_one_to_a_ball(board):
    loads, caps = moved(board, "CC5", (118., 118.))
    text = message(caps, "CC5").replace("nearest ball", "nearest supply pin")
    assert loads.answer(text, math.inf) == loads.answer(message(caps, "CC5"), math.inf) and not loads.answer(text, math.inf)[0]


def test_loads_come_from_the_schematic(board):
    kinds = board[2]["+3V3"]
    assert {p for p, k in kinds.items() if k == "load"} == {"U1.D7", "U61.8", "U7.12", "UW1.9", "UW1.22", "TF1.4"}
    assert {p for p, k in kinds.items() if k == "connector"} == {"DP40.1", "DP40.17", "J1.9"}
    assert {p for p, k in kinds.items() if k == "source"} == {"L2.2"}
    assert dl.Loads(board[0], board[1], board[2]).missing.keys() == {"+3V3"}  # the rails of the SoC and DRAM alone stay with the gate


def test_a_capacitor_far_from_its_own_load_fails(board):
    loads, caps = moved(board, "CC5", (118., 118.))
    ok, why = loads.answer(message(caps, "CC5"), math.inf)
    assert not ok and "limit 3 mm" in why
    assert any(line.startswith("TF1.4 has no +3V3 capacitor") for line in loads.failures()) and any(line.startswith("CC5 ") for line in loads.failures())


def test_a_capacitor_that_moved_to_another_load_leaves_its_own_one_open(board):
    loads, caps = moved(board, "CC5", "DP40.1")
    assert loads.answer(message(caps, "CC5"), math.inf)[0]
    assert any(line.startswith("TF1.4 has no +3V3 capacitor") for line in loads.failures())


def test_the_capacitor_of_the_soc_cannot_leave(board):
    def away(bd, _):
        for p in bd.pads:
            if p.ref in {ref for ref, c in decap_at(bd).items() if c < 4}:
                p.x, p.y = p.x + 200, p.y

    def decap_at(bd):
        ball = next(p for p in board[0].pads if (p.ref, p.num) == ("U1", "D7"))
        return {p.ref: math.dist((p.x, p.y), (ball.x, ball.y)) for p in board[0].pads if p.net == "+3V3" and p.ref.startswith("C")}
    loads, caps = moved(board, "CC5", "TF1.4", edit=away)
    assert loads.caps["CC5"][0] == "TF1.4" and loads.caps["CC5"][1] < 3
    caps["C12"] = SimpleNamespace(dist=200., ball=("U1", "D7"))
    assert not loads.answer(message(caps, "CC5"), math.inf)[0] and not loads.answer(message(caps, "C12"), math.inf)[0]
    assert any(line.startswith("U1 has no +3V3 capacitor") for line in loads.failures())


def test_a_load_that_is_missing_or_on_another_net_fails(board):
    def off(bd, _):
        for p in bd.pads:
            if (p.ref, p.num) == ("TF1", "4"):
                p.net = "+1V8"
    loads, caps = moved(board, edit=off)
    assert "TF1.4 is not on +3V3 on the board" in list(loads.failures()) and not loads.answer(message(caps, "CC5"), math.inf)[0]

    def new(_, nets):
        nets["+3V3"]["U99.1"] = "load"
    assert "U99.1 is not on +3V3 on the board" in list(moved(board, edit=new)[0].failures())


def test_small_capacitors_do_not_belong_to_the_source_and_critical_keeps_3_mm(board):
    loads, caps = moved(board, "CC6", (lambda p: (p.x + 5, p.y))(next(p for p in board[0].pads if (p.ref, p.num) == ("L2", "2"))))
    assert not loads.answer(message(caps, "CC6"), math.inf)[0]
    x, y = next((p.x, p.y) for p in board[0].pads if (p.ref, p.num) == ("L2", "2"))
    loads, caps = moved(board, "C41", (x + 5, y))
    assert loads.caps["C41"][2] == 12. and loads.caps["C41"][1] <= 5.01
    loads.caps["C41"] = ("L2.2", 5., 12.)
    assert loads.answer(message(caps, "C41"), math.inf)[0] and not loads.answer(message(caps, "C41"), 3.)[0]


def test_other_messages_are_not_answered(board):
    loads = moved(board)[0]
    for text in ("CC5 +3V3 pad has no via contacting refilled copper within 0.7 mm (nearest 1.20 mm)", "U1 +3V3: 1 balls but 0 decoupling caps within 5 mm of them",
                 "CD11 (100nF, +1V35_VCC_DRAM) is 5.1 mm from UD1.N1, the nearest ball of its rail", "CC5 is far"):
        assert loads.answer(text, math.inf) is None


# ---------------------------------------------------------------- route quality and spacing

HAIRPIN = "DDR_DQS1_N: 1 hairpins (the track turns back on itself outside a serpentine) (picture: x)"
COUPLED = "DDR_DQS1_P/DDR_DQS1_N: the halves run side by side for only 0% of their length outside the ball field (at least 50%) (picture: x)"


def with_tracks(edit):
    answer = an.Answers(ROOT)
    answer.board = copy.deepcopy(answer.board)
    edit(answer.board)
    return answer


def add(bd, net, *points):
    for a, b in zip(points, points[1:]):
        t = copy.deepcopy(next(t for t in bd.tracks if t.net == "DDR_DQS1_N"))
        t.net, t.a, t.b = net, a, b
        bd.tracks.append(t)


def test_a_turn_inside_the_ball_field_is_no_hairpin_and_one_outside_is():
    assert an.Answers(ROOT)("board.route_quality", "DDR_DQS1", HAIRPIN)[0]
    out = with_tracks(lambda bd: add(bd, "DDR_DQS1_N", (118., 100.), (121., 100.), (121., 100.3), (118., 100.3)))
    assert out("board.route_quality", "DDR_DQS1", HAIRPIN) is None
    gone = with_tracks(lambda bd: bd.tracks.__setitem__(slice(None), [t for t in bd.tracks if t.net != "DDR_DQS1_N"]))
    assert gone("board.route_quality", "DDR_DQS1", HAIRPIN) is None
    assert an.Answers(ROOT)("board.route_quality", "DDR_DQS1", HAIRPIN.replace("DQS1_N", "DQS9_N")) is None


def test_a_half_without_copper_outside_is_not_0_percent():
    said = an.Answers(ROOT)("board.route_quality", "DDR_DQS1", COUPLED)[1]
    assert 50 <= int(re.search(r"outside the ball fields\. (\d+)% of it runs beside the other", said)[1]) <= 100     # the share is the board's: 100 on the front layout, 94 on D
    # Both halves outside and apart, and one half alone but mostly away from the other
    apart = with_tracks(lambda bd: (add(bd, "DDR_DQS1_N", (118., 100.), (124., 100.)), add(bd, "DDR_DQS1_P", (118., 112.), (124., 112.))))
    alone = with_tracks(lambda bd: add(bd, "DDR_DQS1_P", (118., 112.), (130., 112.)))
    assert apart("board.route_quality", "DDR_DQS1", COUPLED) is None and alone("board.route_quality", "DDR_DQS1", COUPLED) is None
    assert an.Answers(ROOT)("board.route_quality", "DDR_DQS1", COUPLED.replace("only 0%", "only 12%")) is None


def test_a_track_between_two_ball_fields_is_outside_where_it_crosses_open_board():
    """Both ends of one segment inside, in the fields of U1 and UD1: its middle part still counts. UD1 is moved away, on this board its field joins U1's."""
    def apart(bd):
        for p in bd.pads:
            if p.ref == "UD1":
                p.x += 6
    answer = with_tracks(apart)
    zone = routing.neck_zone(routing.arrays(answer.board))
    at = {a.ref: ((a.bbox[0] + a.bbox[2]) / 2, (a.bbox[1] + a.bbox[3]) / 2) for a in routing.arrays(answer.board)}
    a, b = at["U1"], at["UD1"]
    steps = 20000
    open_mm = sum(not zone(*(p + (q - p) * (i + .5) / steps for p, q in zip(a, b))) for i in range(steps)) / steps * math.dist(a, b)
    assert zone(*a) and zone(*b) and open_mm > 3
    across = with_tracks(lambda bd: (apart(bd), add(bd, "DDR_DQS1_N", a, b)))
    assert across.outside("DDR_DQS1_N") - answer.outside("DDR_DQS1_N") == pytest.approx(open_mm, abs=.01)
    inside = [t for t in across.board.tracks if t.net != "DDR_DQS1_N"] + across.board.tracks[-1:]
    across.board.tracks[:] = inside
    assert across("board.route_quality", "DDR_DQS1", HAIRPIN) is None
    within = with_tracks(lambda bd: add(bd, "DDR_DQS1_N", a, (a[0] + 1, a[1])))
    at_u1 = within.board.tracks[-1:]
    within.board.tracks[:] = [t for t in within.board.tracks if t.net != "DDR_DQS1_N"] + at_u1
    assert within.outside("DDR_DQS1_N") == 0 and within("board.route_quality", "DDR_DQS1", HAIRPIN)[0]


def test_a_half_that_crosses_open_board_is_not_a_half_without_copper_there():
    """The pipeline looks at the middle of a segment. With the middle in a field it measures no share, though both ends are in the open."""
    box = next(a.bbox for a in routing.arrays(an.Answers(ROOT).board) if a.ref == "UD1")
    x, y, half = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2, (box[3] - box[1]) / 2 + 2.5
    across = with_tracks(lambda bd: add(bd, "DDR_DQS1_N", (x, y - half), (x, y + half)))
    assert across.pairs["DDR_DQS1_P/DDR_DQS1_N"][1][1] is None and across.outside("DDR_DQS1_N") == pytest.approx(3.)
    assert across("board.route_quality", "DDR_DQS1", COUPLED) is None


def test_spacing_needs_every_body_and_every_gap():
    texts = ["[spacing] 4 pairs below JLCPCB recommended spacing among 217 packages", "[spacing] Spacing unverified for 28 unclassified SMD footprints"]
    for good in (True, False):
        answer = an.Answers(ROOT)
        answer.assembled = ({}, good)
        assert [bool(answer("board.critical", "LP3/U2", t)) for t in texts] == [good, good]
        assert not answer("board.critical", "", "[spacing] Stale spacing profile: LP3")


def test_the_h616_screen_and_the_return_vias_wait_for_a_row():
    text = "[vendor] H616 DDR 2W single / 4W pair edge spacing screen flags 2 neighbors"
    answer = an.Answers(ROOT, waived={})
    assert not answer("board.critical", "DDR_DQ5", text) and not answer("board.critical", "", "[ddr] 55 DDR signal vias have no GND via within 25 mil (0.635 mm)")
    gap = answer.gaps["DDR_DQ5"]
    assert 0 < gap < 2
    for least, ok in ((gap + .01, False), (gap - .01, True)):
        row = an.Answers(ROOT, waived={"h616.single_gap_widths": least})
        assert bool(row("board.critical", "DDR_DQ5", text)) is ok and not row("board.critical", "DDR_DQS1_P", text)
    far = answer.returns
    for most, ok in ((far - .01, False), (far + .01, True)):
        assert bool(an.Answers(ROOT, waived={"ddr.return_via_mm": most})("board.critical", "", "[ddr] 55 DDR signal vias have no GND via within 25 mil")) is ok


def test_the_share_of_the_command_lines_on_one_layer_waits_for_a_row():
    """Draft B19, a least value. The gate prints whole percents, so the share is measured again."""
    name, text = "route_quality.DDR_CA.main_layer", "only 66% of the group's copper is on its main layer F.Cu (a byte lane or bus runs on one layer)"
    answer = an.Answers(ROOT, waived={})
    share = answer.main_layer
    assert 0 < share < 70 and not answer("board.route_quality", "DDR_CA", text)
    for least, ok in ((share + .01, False), (share - .01, True)):
        row = an.Answers(ROOT, waived={name: least})
        row.main_layer = share
        assert bool(row("board.route_quality", "DDR_CA", text)) is ok
        assert not row("board.route_quality", "DDR_BYTE1", text) and not row("board.high_speed", "DDR_CA", text)


def test_holes_in_a_ddr_plane_wait_for_a_row_and_a_hidden_one_stands():
    """Draft B20. The longest hole counts, with the last digit against it."""
    def ask(most, *mm, count=None):
        rows = [f"{x} mm on In1.Cu at (158.53, 112.05) under DDR_DQ13" for x in mm]
        text = f"{count or len(mm)} holes in the DDR reference planes join three or more via antipads: {rows}"
        judge = an.Answers(ROOT, waived={} if most is None else {"critical.ddr_plane_hole_mm": most})
        return bool(judge("board.critical", "", "[ddr] " + text)), bool(judge("board.ddr", "", text))
    assert ask(2.28, "2.27", "1.61") == (True, True)
    assert ask(None, "2.27", "1.61") == ask(2.27, "2.27", "1.61") == ask(2.28, "1.61", "2.40") == (False, False)
    assert ask(2.28, "2.27", "1.61", "1.60", "1.59", count=5) == ask(2.28, count=2) == (False, False)


def test_a_part_at_the_board_edge_needs_a_row_with_its_name():
    """The pipeline measures courtyard or lands on purpose, so a body that is farther in is no answer. The row is measured by the body. CW29 of h12b: courtyard 0.275, body 0.635 mm."""
    def ask(text, waived=None, **mm):
        judge = an.Answers(ROOT, waived=waived or {})
        judge.edge, judge.routed = mm, False                                           # with routed edges: test_edge_rails_6l.py
        return judge("board.edge_clearance", "CW29", text)
    one, two = "1 parts within 1.0 mm of the board edge: CW29 0.275 mm", "2 parts within 1.0 mm of the board edge: CW29 0.275 mm, R1 0.8 mm"
    row = {"board_edge.CW29.body_mm": .5}
    said = ask(one, CW29=.635)
    assert said[0] is False and "body of CW29 0.635 mm" in said[1]                     # 1.0 mm holds for the body, without a row it stands
    assert not ask(one, CW29=1.0)[0] and not ask(one, CW29=5.)[0]                     # nor does a body beyond it pass without a row
    assert ask(one, row, CW29=.635)[0] and ask(one, row, CW29=.5)[0] and not ask(one, row, CW29=.4999)[0]
    assert not ask(two, row, CW29=.635, R1=.9)[0] and not ask(two, row, CW29=.635, R1=1.1)[0]    # the row is for CW29 alone
    assert ask(two, row | {"board_edge.R1.body_mm": 1.}, CW29=.635, R1=1.1)[0]
    assert ask(one) is None and ask(two, row, CW29=.635) is None                      # a part without a body stands as the gate says
    assert ask(two.replace("2 parts", "16 parts"), row, CW29=.635, R1=1.1) is None    # the gate names 15 at most
    assert "board.edge_clearance" in an.GATES


def test_the_body_at_its_largest_is_measured_to_the_edge(monkeypatch):
    judge = an.Answers(ROOT)
    f = next(f for f in an.kicad.load_board(judge.pcb).footprints if f.ref == "C11")
    w, h = json.loads((ROOT / "rea/critical.json").read_text())["bodies"]["C11"]["max_size_mm"]
    outline = judge.board.outline
    top = outline.bounds[1]
    assert w > h + .2
    for rot, half in ((0, h / 2), (90, w / 2), (180, h / 2), (270, w / 2)):
        assert an.body_to_edge(outline, (f.x, top + 3), rot, (w, h)) == pytest.approx(3 - half, abs=1e-3)
    assert an.body_to_edge(outline, (f.x, top), 0, (w, h)) == 0
    assert judge.edge["C11"] == pytest.approx(an.body_to_edge(outline, (f.x, f.y), f.rot, (w, h)))
    code = an.assembly.codes(judge.pcb)
    monkeypatch.setattr(an.assembly, "codes", lambda pcb: {**code, "C11": "C1"})
    assert "C11" not in an.Answers(ROOT).edge       # another part than the declared body


@pytest.mark.parametrize("waived, peak, wrong, answered", [
    ({"vcc_pg.peak_mohm": 5208.}, 2149., [], True), ({"vcc_pg.peak_mohm": 5208.}, 5300., ["|Z| of U1.D7 is 5300 mOhm"], False),
    ({"vcc_pg.peak_mohm": 5208.}, 2149., ["C12 stands 3.10 mm from U1.D7"], False), ({"vcc_pg.peak_mohm": 2000.}, 2149., [], False), ({}, 2149., [], False)])
def test_c12_without_a_via_is_held_by_the_impedance_of_vcc_pg(waived, peak, wrong, answered):
    """Draft B16. The row answers C12 alone, and only while pdn.vcc_pg finds nothing wrong."""
    judge = an.Answers(ROOT, waived)
    judge.vcc_pg, judge.vias = (peak, wrong), ({}, {})
    text = "{} +3V3 pad has no via contacting refilled copper within 0.7 mm (nearest 6.24 mm)"
    said = judge.waiver("board.decoupling", "", text.format("C12"))
    assert bool(said and said[0]) is answered
    assert not judge.waiver("board.decoupling", "", text.format("C11")) and not judge.waiver("board.decoupling", "", text.format("C12").replace("+3V3", "GND"))

@pytest.mark.parametrize("limit,where,text,holds", [
    (.10, "DP40/UW1", "Centered bodies with DP40, UW1 at maximum size give gap 0.100000 mm below design allowance 0.2 mm", True),
    (.10, "DP40/UW1", "Centered bodies with DP40, UW1 at maximum size give gap 0.099999 mm below design allowance 0.2 mm", False),
    (None, "DP40/UW1", "Centered bodies with DP40, UW1 at maximum size give gap 0.100000 mm below design allowance 0.2 mm", False),
    (.10, "DP40/U3", "Centered bodies with DP40, U3 at maximum size give gap 0.150000 mm below design allowance 0.2 mm", False),       # another pair
    (.10, "DP40/UW1", "Centered bodies with DP40, UW1 at maximum size give overlap 0.150000 mm²", False),
    (.10, "DP40/UW1", "Body gap 0.140000 mm below design allowance 0.2 mm", False),                                                    # as drawn: no row for it
])
def test_two_bodies_at_their_largest_need_the_row_of_that_pair(limit, where, text, holds):
    judge = an.Answers(ROOT, waived={} if limit is None else {"body_gap.DP40/UW1.max_size_mm": limit})
    assert bool(judge("board.critical", where, "[heuristic] " + text)) is holds
