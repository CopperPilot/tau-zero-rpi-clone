"""Refill and pad-specific routing checks for the resistor moves."""
import json
from pathlib import Path
import re
import shutil
from types import SimpleNamespace

from rea_hardware.gates import run_gates
from rescope.control_paths import (CONTACTS, FEEDS, MATCH, NET_PF, OUTLINE_MM, ROUTES, SERIES, SIGNAL_PATHS, STORAGE_MM, capacitance,
                                   clock_totals, crossed, ends, inspect, matched, track_totals, unlisted)

ROOT = Path(__file__).resolve().parents[1]


def test_every_line_with_a_series_resistor_has_its_two_legs():
    """Needs no board: a stale list here once hid behind an earlier failure of the test below."""
    legs = {f"{a}-{b}" for a, b, _ in ROUTES} | {f"{a}-{b}" for a, b in SIGNAL_PATHS}
    # 119 until the ten series resistors of 30 Dec, RS10 to RS14 and RW11 to RW15: ten legs became twenty.
    assert len(legs) == len(ROUTES) + len(SIGNAL_PATHS) == 129
    assert len(FEEDS) == 5 and sum(map(len, CONTACTS.values())) == 94 and len(SERIES) == 10
    for far, a, b, u1 in SERIES:
        assert {f"{far}-{a}", f"{b}-{u1}"} <= legs and not {f"{far}-{u1}", f"{u1}-{far}"} & legs


def test_controls_survive_refill_and_have_explicit_copper_paths():
    report = inspect()
    # 121 routes less the five LINEOUT and three TV_OUT legs the PCM clock and the three branches to RW3 and RW4. The contacts gained the new parts and FPC pins, the routes 15 header and J1 legs. The ten series resistors of 30 Dec brought ten more.
    # Five of them were supply ends of pull-ups: joined is all they need, and they are among the connections as before.
    assert len(report["routes"]) == len(ROUTES) + len(SIGNAL_PATHS) == 129
    assert len(FEEDS) == 5
    assert sum(map(len, CONTACTS.values())) == 94
    assert len(report["refill"]["connections"]) == 129 + 5 + 94
    assert {"RW13.2-U1.C5", "UW1.14-RW13.1", "RW14.2-U1.B7", "UW1.15-RW14.1"} <= report["routes"].keys()
    assert {"U1.A6-R33.2", "R33.1-UW1.17", "U1.A8-UW1.13",
            "RW15.2-U1.C7", "UW1.16-RW15.1", "RW11.2-U1.C6", "UW1.18-RW11.1"} <= report["routes"].keys()
    assert {"U1.B17-RS9.2", "U1.B17-TP1.1", "U2.13-RS1.2",
            "U1.A16-RS1.1", "RS1.1-CS3.1"} <= report["routes"].keys()
    assert {"U1.B1-U61.6", "U1.C1-U61.5", "U1.D1-U61.1", "U61.1-R38.2",
            "U1.D2-U61.2", "U61.2-R23.2"} <= report["routes"].keys()
    assert report["routes"]["U1.D1-R38.2"]["through_pad"] == "U61.1"
    pairs = [tuple(link["pads"]) for link in report["refill"]["connections"]]
    assert ("U1.D1", "R38.2") in pairs and {("L2.2", "R38.1"), *FEEDS} <= set(pairs)
    assert ("U1.K14", "R19.1") in pairs and ("L2.2", "R20.1") in pairs
    assert {"U1.D3-R19.2", "U1.E2-R20.2", "U1.F1-R42.1", "U1.K1-RS4.2",
            "RS4.1-ED10.1", "ED10.1-TF1.5",
            "U1.C2-J1.16", "U1.F2-DP40.31", "U1.B12-DP40.19", "U1.D5-DP40.28"} <= report["routes"].keys()
    assert ("L2.2", "R5.1") in pairs
    assert {"U1.B3-UW1.41", "U1.B3-R5.2", "UW1.41-R5.2", "RW12.2-U1.B5", "UW1.19-RW12.1", "U1.A2-UW1.12",
            "U1.B14-DP40.24", "U1.A12-DP40.26", "J1.3-ED15.1", "J1.4-ED15.2",
            "ED17.1-J1.18"} <= report["routes"].keys()
    assert {"U1.B4-UW1.42", "U1.B8-UW1.7"} <= report["routes"].keys()
    # The 1.8 V pins must see 1.8 V pull-ups, and the FEL strap must stay on VCC_IO.
    assert {("U2.15", "RS7.1"), ("U2.15", "RP5.1"), ("U2.15", "RP7.1"), ("RS9.1", "U2.12")} <= set(pairs)
    assert {("U8.6", "U9.B1"), ("U9.B2", "J1.1"), ("U9.B2", "J1.12"), ("U9.B2", "J1.23"), ("L2.2", "J1.9")} <= set(pairs)
    assert {("U1.A16", "SW1.1"), ("U1.B17", "SW2.1"), ("U6.7", "CE1.1")} <= set(pairs)
    for start, end, budget in [("U1.L18", "ED17.2", OUTLINE_MM), ("U1.L18", "J1.14", OUTLINE_MM), ("U1.G17", "RH6.1", OUTLINE_MM),
                               ("ED17.2", "J1.14", 11.), ("U6.1", "RE1.1", 9.)]:
        assert (start, end) in pairs
        path = report["routes"][start + "-" + end]
        assert path["passed"] and path["max_mm"] == budget and 0 < path["mm"] <= budget
    assert ("U1.A4", "UW1.43") in pairs
    for source, limit in [("U1.C4", OUTLINE_MM), ("R6.2", OUTLINE_MM)]:
        assert (source, "UW1.44") in pairs
        assert report["routes"][source + "-UW1.44"]["max_mm"] == limit
    for pair in [("U1.L6", "DP40.16"), ("U1.F2", "DP40.31"), ("U1.K6", "DP40.29"), ("U1.A14", "DP40.37"), ("U1.L5", "DP40.27"),
                 ("U1.E5", "DP40.32"), ("U1.K4", "DP40.7"), ("U1.E4", "DP40.40"), ("U1.D4", "DP40.12")]:
        assert pair in pairs
        leg = report["routes"]["-".join(pair)]
        assert leg["header_face"] == "F.Cu" and leg["max_mm"] == OUTLINE_MM
    assert report["routes"]["U1.A4-UW1.43"]["max_mm"] == OUTLINE_MM
    assert ("U1.K14", "D2.1") in pairs
    for pair, budget in [(("U1.G3", "R7.1"), OUTLINE_MM), (("D2.2", "R7.2"), OUTLINE_MM), (("U1.H4", "DP40.15"), OUTLINE_MM),
                         (("U1.G4", "DP40.5"), OUTLINE_MM), (("RC4.2", "DP40.5"), OUTLINE_MM), (("C12.1", "U1.D7"), 3.),
                         (("RS14.2", "U1.K3"), STORAGE_MM), (("TF1.3", "RS14.1"), 7.), (("RW15.2", "U1.C7"), STORAGE_MM), (("UW1.16", "RW15.1"), 7.), (("U1.A6", "R33.2"), 7.62), (("U1.A16", "CS3.1"), 8.)]:
        assert pair in pairs
        assert report["routes"]["-".join(pair)]["max_mm"] == budget
    assert report["nets"].keys() == NET_PF.keys()
    assert ("L2.2", "Q2.2") in pairs
    assert {"U1.F19-Q4.1", "Q4.1-RH13.2", "U1.G18-RH3.1", "U1.G18-RH15.1",
            "RH15.1-RH3.1", "U7.9-Q2.1", "Q2.1-RP3.2", "Q2.3-U4.A1",
            "Q2.3-R44.1", "R44.1-U4.A1"} <= report["routes"].keys()
    assert report["routes"]["U1.F19-RH13.2"]["through_pad"] == "Q4.1"
    assert report["routes"]["U1.G18-RH3.1"]["max_mm"] == OUTLINE_MM
    assert len(set(map(frozenset, pairs))) == len(pairs)
    assert {ends(line) for _, data, _ in MATCH.values() for line in data} == report["matched"].keys()
    assert report["passed"], report["failures"]


def copper(**tracks):
    """Pads of the named contacts, one net each, and one straight track per net with the given length."""
    legs = [(a, b) for a, b, _ in ROUTES] + list(SIGNAL_PATHS)
    group = {}
    for a, b in legs:  # contacts joined by a leg share a net
        nets = [group.get(a, {a}), group.get(b, {b})]
        both = nets[0] | nets[1]
        group.update(dict.fromkeys(both, both))
    pins = {pin: min(both) for pin, both in group.items()} | {"RH6.2": "HDMI_CEC"}
    net = {**{pins[p]: 1. for p in pins}, **{pins[p.replace("_", ".")]: mm for p, mm in tracks.items()}}
    return SimpleNamespace(tracks=[SimpleNamespace(net=n, a=(0., 0.), b=(mm, 0.)) for n, mm in net.items()], vias=[]), pins


def failed(rows):
    return [key for key, row in rows.items() if not row["passed"]]


def test_an_open_or_wandering_branch_still_fails(tmp_path):
    """The wider limits measure length only: a cut line, a missing supply joint and a long stub are found as before."""
    from rescope.control_paths import BOARD

    text = BOARD.read_text()
    items = re.findall(r"^\t\((?:segment|via|arc)\n.*?^\t\)\n", text, re.M | re.S)
    mine = [i for i in items if '(net "BT_WAKE_AP")' in i]
    assert mine
    for item in mine:
        text = text.replace(item, "")
    # 160 mm of stub on the status line of the card, which leaves both ends joined
    x, y = map(float, re.search(r"\(at ([\d.]+) ([\d.]+)\)", next(i for i in items if i.startswith("\t(via") and '(net "SDC0_CMD")' in i)).groups())
    stub = "".join(f'\t(segment\n\t\t(start {x} {y})\n\t\t(end {x + 1} {y})\n\t\t(width 0.1)\n\t\t(layer "In2.Cu")\n\t\t(net "SDC0_CMD")\n\t)\n' for _ in range(160))
    board = tmp_path / BOARD.name
    board.write_text(text.rstrip().removesuffix(")") + stub + ")\n")
    for end in ("kicad_pro", "kicad_dru"):
        shutil.copy(BOARD.with_suffix(f".{end}"), tmp_path)
    report = inspect(board)
    joined = {tuple(row["pads"]): row["connected"] for row in report["refill"]["connections"]}
    assert not report["passed"]
    assert joined["U1.B8", "UW1.7"] is False and not report["routes"]["U1.B8-UW1.7"]["passed"]
    assert set(FEEDS) <= joined.keys()
    assert report["nets"]["U1.K3"]["pf"] > 32 and not report["nets"]["U1.K3"]["passed"]


def test_stubs_are_found_by_the_track_of_the_whole_net():
    board, pins = copper()
    assert not failed(track_totals(board, pins)) and not failed(capacitance(board, pins))
    # Stubs the review of 29 Dec put on board D, beside the track the line has there. The capacitance finds none of the first two.
    for pin, line, stub in [("U1.K3", 35.4, 60.), ("U1.D1", 7.2, 100.), ("U2.14", 28.3, 300.), ("U2.13", 6.2, 300.), ("U1.F1", 59.6, 300.)]:
        board, pins = copper(**{pin.replace(".", "_"): line})
        assert not failed(track_totals(board, pins)), pin
        board, pins = copper(**{pin.replace(".", "_"): line + stub})
        assert failed(track_totals(board, pins)) == [pins[pin]]
    for pin in ("U1.K3", "U1.D1"):
        board, pins = copper(**{pin.replace(".", "_"): 100.})
        assert not failed(capacitance(board, pins))
    # Two contacts: no more track than the leg may have
    board, pins = copper(U2_13=8.)
    assert failed(track_totals(board, pins)) == [pins["U2.13"]]
    # Vias count in the capacitance, 0.5 pF each
    board, pins = copper(U1_K5=70.)
    assert not failed(capacitance(board, pins))
    board.vias = [SimpleNamespace(net=pins["U1.K5"])] * 3
    assert failed(capacitance(board, pins)) == ["DP40.33"]


def test_data_lines_stay_within_reach_of_their_clock():
    assert {port: limit for port, (_, _, limit) in MATCH.items()} == {"SDIO": 12.7, "SD card": 12.7, "SD card CMD": 17.5}
    good = {leg: {"mm": 50. / len(clock)} for clock, _, _ in MATCH.values() for leg in clock} | {leg: {"mm": 22.5} for _, data, _ in MATCH.values() for line in data for leg in line}
    assert not failed(matched(good))
    for clock, data, limit in MATCH.values():
        for line in data:
            for leg in line:      # both sides of the resistor count
                for mm in (27.5 + limit + .1, 27.5 - limit - .1, None):
                    assert failed(matched({**good, leg: {"mm": mm}})) == [ends(line)]
        for leg in clock:  # an open clock proves nothing
            assert set(map(ends, data)) <= set(failed(matched({**good, leg: {}})))
            assert set(map(ends, data)) <= set(failed(matched({**good, leg: {"mm": good[leg]["mm"] + limit}})))


def test_the_whole_clock_has_a_limit():
    lines = [line for clock, data, _ in MATCH.values() for line in (clock, *data)]
    legs = lambda mm: {leg: {"mm": mm / len(line)} for line in lines for leg in line}  # noqa: E731
    assert clock_totals(legs(50.7)).keys() == {"U1.K1-TF1.5", "U1.A6-UW1.17", *(f"{far}-{u1}" for far, _, _, u1 in SERIES)}
    assert not failed(clock_totals(legs(50.7))) and len(failed(clock_totals(legs(50.9)))) == 12
    assert failed(clock_totals({**legs(40.), "TF1.3-RS14.1": {"mm": 31.}})) == ["TF1.3-U1.K3"]
    assert failed(clock_totals({**legs(40.), "ED10.1-TF1.5": {}})) == ["U1.K1-TF1.5"]


def test_every_header_and_flex_signal_has_a_limit():
    _, pins = copper()
    for number, gpio in {3: "U1.E6", 11: "U1.B15", 13: "U1.C15", 21: "U1.C13", 23: "U1.C14", 33: "U1.K5", 36: "U1.G2", 18: "U1.H1"}.items():
        assert pins[f"DP40.{number}"] == pins[gpio] and f"DP40.{number}" in NET_PF
    assert not unlisted(pins)
    assert unlisted({**pins, "U1.Z1": "NEW", "DP40.99": "NEW"}) == ["NEW"]


def test_places_and_reset_keep_their_sources():
    limit = {(a, b): mm for a, b, mm in ROUTES}
    assert limit["U2.14", "CP13.1"] == 19 and limit["U2.14", "CP14.1"] == 21.5 and limit["U1.A16", "CS3.1"] == 8
    assert (limit["U1.A16", "RS1.1"], limit["U1.A16", "RS7.2"], limit["RS1.1", "CS3.1"], limit["U2.13", "RS1.2"]) == (37.4, 11.1, 30.8, 7)


def test_capacitors_stay_next_to_the_pin_they_serve():
    """Their nets were checked, their places were not. Every capacitor is moved away once, and one onto another."""
    from dataclasses import replace

    from rea_hardware import routing
    from rescope.control_paths import BOARD, NEAR, near

    real = routing.load(BOARD).pads
    at = {f"{p.ref}.{p.num}": p for p in real}
    spots = {cap: pin for pins, caps in NEAR.values() for pin, cap in zip(pins, caps, strict=True)}
    assert set(spots) == {"CS16.1", "CS17.1", "CS18.1", "CS19.1", "C52.1", "CE1.1", "CW27.1",
                          "C55.1", "C56.1", "C57.1", "CS13.1", "CS21.1", "C58.1", "C59.1", "ED16.1"}
    # A board from before a part was drawn: the row fails. Here the part is put in to test the distances
    assert not near([p for p in real if p.ref != "C57"])["AVCC capacitor at U1.H17"]["passed"]
    real += [replace(real[0], ref=(ref := cap.split(".")[0]), num=cap.split(".")[1]) for cap in spots if cap not in at]

    def failed(places):
        named = ((p, places.get(f"{p.ref}.{p.num}")) for p in real)
        moved = [replace(p, x=spot[0], y=spot[1]) if spot else p for p, spot in named]
        return [k for k, row in near(moved).items() if not row["passed"]]

    # C57 serves two balls. Between them it is near enough to both.
    a, b = at["U1.H17"], at["U1.D18"]
    good = {cap: (at[pin].x + 1, at[pin].y) for cap, pin in spots.items()} | {"C57.1": ((a.x + b.x) / 2, (a.y + b.y) / 2)}
    assert not failed(good)
    for cap, pin in spots.items():
        groups = [k for k, (_, caps) in NEAR.items() if cap in caps]
        assert len(groups) == (2 if cap == "C57.1" else 1)
        assert failed({**good, cap: (at[pin].x + 30, at[pin].y)}) == groups
    # At one ball, but too far from the other.
    assert failed({**good, "C57.1": (a.x + (a.x - b.x), a.y + (a.y - b.y))}) == ["AVCC capacitor at U1.D18"]
    assert failed({**good, "C57.1": (b.x + (b.x - a.x), b.y + (b.y - a.y))}) == ["AVCC capacitor at U1.H17"]
    assert failed({**good, "CS16.1": good["CS17.1"]}) == [next(iter(NEAR))]
    assert ("UD1.M8", "TP9.1") in [(a, b) for a, ends in CONTACTS.items() for b in ends]


def test_the_capacitor_at_vcc_pll_is_the_100_nf_one(tmp_path):
    """The place is measured by near(). This holds what stands there: 100 nF on the net of the PLL ball."""
    import subprocess
    from xml.etree import ElementTree

    from rescope.control_paths import BOARD, NEAR

    assert NEAR["100 nF at VCC_PLL"] == (("U1.D12",), ("CS13.1",))
    out = tmp_path / "net.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, BOARD.with_suffix(".kicad_sch")], check=True, capture_output=True)
    tree = ElementTree.parse(out)
    pins = {f"{n.get('ref')}.{n.get('pin')}": (net.get("name"), n.get("pinfunction") or "") for net in tree.iter("net") for n in net.iter("node")}
    assert pins["U1.D12"][0] == pins["CS13.1"][0] == "+1V8" and "PLL" in pins["U1.D12"][1]
    assert next(c.findtext("value") for c in tree.iter("comp") if c.get("ref") == "CS13").startswith("100nF")


def test_parts_that_the_makers_drawings_ask_for(tmp_path):
    """H616 guide p9 (10 uF at VCC-DRAM) and p8 (D1 at RESET), TI SLVSFC9C p62 (0.1 uF at IN) and p63 (1 uF at OUT). near() measures the places."""
    import subprocess
    from xml.etree import ElementTree

    from rescope.control_paths import BOARD, NEAR

    out = tmp_path / "net.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, BOARD.with_suffix(".kicad_sch")], check=True, capture_output=True)
    tree = ElementTree.parse(out)
    nets = {f"{n.get('ref')}.{n.get('pin')}": net.get("name") for net in tree.iter("net") for n in net.iter("node")}
    codes = {c.get("ref"): next((f.text for f in c.iter("field") if f.get("name") == "LCSC"), None) for c in tree.iter("comp")}
    # 10 uF as CP10; 100 nF 50 V, the plug can bring more than the 16 V of the other 100 nF; 10 uF 10 V; the 5 V clamp of HDMI_5V
    for ref, code, pin in (("CS21", "C15525", "U1.L11"), ("C58", "C307331", "U6.5"), ("C59", "C315248", "U6.6"), ("ED16", "C2905641", "SW1.1")):
        assert codes.get(ref) == code, ref
        assert nets[f"{ref}.1"] == nets[pin] and nets[f"{ref}.2"] == "GND"
        assert ((pin,), (f"{ref}.1",)) in NEAR.values()


def test_capacitors_of_this_board():
    from rea_hardware import routing
    from rescope.control_paths import BOARD, near

    rows = near(routing.load(BOARD).pads)
    assert all(row["passed"] for row in rows.values()), rows


def test_parts_beside_plated_lands_are_in_the_record():
    """2.03 mm is the step of JLCDFM's screen, no published limit: each part under it is named with joint, process and distance."""
    from rescope import tht_smd

    check, = run_gates(ROOT, only=["board.tht_smd"], offline=True)["results"]
    assert check["status"] in {"PASS", "WARN"}
    m = check["metrics"]["tht_smd"]
    assert m["min_mm"] >= 2.03 and m["review_mm"] >= 3.05
    found = tht_smd.measured(m["rows"])
    assert found == tht_smd.read(tht_smd.BOARD)[0]
    bad, _ = tht_smd.compare(found, json.loads(tht_smd.RECORD.read_text()), m["min_mm"])
    assert not bad, bad


def test_no_pair_joins_two_nets_and_a_pin_swap_is_an_error(monkeypatch):
    """After the pin swap seven header legs of the old list started at a ball of another net and counted only as not measured."""
    import pytest
    from rea_hardware import routing
    from rescope import control_paths as cp

    pins = {f"{p.ref}.{p.num}": p.net for p in routing.load(cp.BOARD).pads}
    assert crossed(pins) == {}
    old, = crossed(pins | {"U1.C2": pins["U1.H3"], "U1.H3": pins["U1.C2"]}).items()
    assert old[0] == "U1.C2-J1.16" and pins["U1.C2"] in old[1] and "does not fit this netlist" in old[1]
    assert "TP1.1 on no net" in crossed({k: v for k, v in pins.items() if k != "TP1.1"})["U1.B17-TP1.1"]
    monkeypatch.setattr(cp, "ROUTES", [*ROUTES, ("U1.H3", "J1.16", OUTLINE_MM)])
    with pytest.raises(ValueError, match="1 pairs on two nets. U1.H3 is on .*, J1.16 on "):
        inspect()


def test_lradc_and_hcec_are_held_by_capacitance_and_a_guard_length():
    import pytest
    from rescope import control_paths as cp

    # 0.5 ms / (47k x ln 256) = 1918 pF, less 1.1 nF, 100 pF and 5.8 pF. A 100k ladder has no room beside the 1 nF within one clock
    assert NET_PF["U1.L18"] == pytest.approx(712.7, abs=.5) and cp.lradc_pf(ohm=100e3) < 0
    assert NET_PF["U1.G17"] == pytest.approx(72.2)
    # Both end at 95 mm, whatever the capacitance would allow
    for pin in ("U1.L18", "U1.G17"):
        name, most = pin.replace(".", "_"), NET_PF[pin]
        board, pins = copper(**{name: 94.9})
        assert not failed(track_totals(board, pins)) and not failed(capacitance(board, pins))
        board, pins = copper(**{name: 95.1})
        assert failed(track_totals(board, pins)) == [pins[pin]]
        for mm, wrong in ((most / .2 - 1, []), (most / .2 + 1, [pin])):
            board, pins = copper(**{name: mm})
            assert failed(capacitance(board, pins)) == wrong
    # The line behind RH6 belongs to the same device
    board, pins = copper(U1_G17=100.)
    board.tracks.append(SimpleNamespace(net="HDMI_CEC", a=(0., 0.), b=(270., 0.)))
    assert failed(capacitance(board, pins)) == ["U1.G17"]
    assert {(a, b): mm for a, b, mm in ROUTES}["U1.G17", "RH6.1"] == OUTLINE_MM == 95 and cp.SIGNAL_PATHS["U1.L18", "J1.14"] == 95
    assert NET_PF["DP40.5"] == 15 and {(a, b): mm for a, b, mm in ROUTES}["U1.G4", "DP40.5"] == OUTLINE_MM


def test_cs20_must_be_joined_to_lradc():
    """1 nF at KEYADC as the guide draws it. It names no distance, so none is asked: only the net and the joint."""
    from rescope import control_paths as cp

    assert CONTACTS["U1.L18"] == ["CS20.1"] and "CS20.2" in CONTACTS["U1.K14"]
    assert ("U1.L18", "CS20.1") not in cp.SIGNAL_PATHS and not any("CS20.1" in caps for _, caps in cp.NEAR.values())
    pairs = [(a, b) for a, b, _ in ROUTES] + list(SIGNAL_PATHS) + FEEDS + [(a, b) for a, ends in CONTACTS.items() for b in ends]
    pins = {pad: "LRADC" if pad in ("U1.L18", "CS20.1", "ED17.2", "J1.14") else "N" for pair in pairs for pad in pair}
    assert crossed(pins) == {}
    assert list(crossed(pins | {"CS20.1": "GND"})) == ["U1.L18-CS20.1"]
    assert list(crossed({k: v for k, v in pins.items() if k != "CS20.1"})) == ["U1.L18-CS20.1"]
