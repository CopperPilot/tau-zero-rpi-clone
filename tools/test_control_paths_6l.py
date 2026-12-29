"""Refill and pad-specific routing checks for the resistor moves."""
from pathlib import Path

from rea_hardware.gates import run_gates
from rescope.control_paths import CONTACTS, ROUTES, SIGNAL_PATHS, inspect

ROOT = Path(__file__).resolve().parents[1]


def test_controls_survive_refill_and_have_explicit_copper_paths():
    report = inspect()
    # 121 routes less the five LINEOUT and three TV_OUT legs the PCM clock and the three branches to RW3 and RW4. The contacts gained the new parts and FPC pins.
    assert len(report["routes"]) == len(ROUTES) + len(SIGNAL_PATHS) == 109
    assert sum(map(len, CONTACTS.values())) == 92
    assert len(report["refill"]["connections"]) == 109 + 92
    assert {"U1.C5-UW1.14", "U1.B7-UW1.15"} <= report["routes"].keys()
    assert {"U1.A6-R33.2", "R33.1-UW1.17", "U1.A8-UW1.13",
            "U1.C7-UW1.16", "U1.C6-UW1.18"} <= report["routes"].keys()
    assert {"U1.B17-RS9.2", "U1.B17-TP1.1", "RS9.1-U2.12", "RS7.1-RP7.1", "U2.13-RS1.2",
            "U1.A16-RS1.1", "RS1.1-CS3.1"} <= report["routes"].keys()
    assert {"U1.B1-U61.6", "U1.C1-U61.5", "U1.D1-U61.1", "U61.1-R38.2",
            "R38.1-U61.3", "U1.D2-U61.2", "U61.2-R23.2"} <= report["routes"].keys()
    assert report["routes"]["U1.D1-R38.2"]["through_pad"] == "U61.1"
    pairs = [tuple(link["pads"]) for link in report["refill"]["connections"]]
    assert ("U1.D1", "R38.2") in pairs and ("L2.2", "R38.1") in pairs
    assert ("U1.K14", "R19.1") in pairs and ("L2.2", "R20.1") in pairs
    assert {"U1.D3-R19.2", "U1.E2-R20.2", "U1.F1-R42.1", "U1.K1-RS4.2",
            "RS4.1-ED10.1", "ED10.1-TF1.5",
            "U1.H3-J1.16", "U1.L4-DP40.31", "U1.B12-DP40.19", "U1.D5-DP40.28"} <= report["routes"].keys()
    assert ("L2.2", "R5.1") in pairs
    assert {"U1.B3-UW1.41", "U1.B3-R5.2", "UW1.41-R5.2", "U1.B5-UW1.19", "U1.A2-UW1.12",
            "U1.B14-DP40.24", "U1.A12-DP40.26", "J1.3-ED15.1", "J1.4-ED15.2",
            "ED17.1-J1.18"} <= report["routes"].keys()
    assert {"U1.B4-UW1.42", "U1.B8-UW1.7"} <= report["routes"].keys()
    # The 1.8 V pins must see 1.8 V pull-ups, and the FEL strap must stay on VCC_IO.
    assert {("U2.15", "RS7.1"), ("U2.15", "RP5.1"), ("U2.15", "RP7.1"), ("RS9.1", "U2.12")} <= set(pairs)
    assert {("U8.6", "U9.B1"), ("U9.B2", "J1.1"), ("U9.B2", "J1.12"), ("U9.B2", "J1.23"), ("L2.2", "J1.9")} <= set(pairs)
    assert {("U1.A16", "SW1.1"), ("U1.B17", "SW2.1"), ("U6.7", "CE1.1")} <= set(pairs)
    for start, end, budget in [("U1.L18", "ED17.2", 39.), ("U1.L18", "J1.14", 49.),
                               ("ED17.2", "J1.14", 11.), ("U6.1", "RE1.1", 9.)]:
        assert (start, end) in pairs
        path = report["routes"][start + "-" + end]
        assert path["passed"] and path["max_mm"] == budget and 0 < path["mm"] <= budget
    assert ("U1.A4", "UW1.43") in pairs
    for source, limit in [("U1.C4", 10.), ("R6.2", 11.)]:
        assert (source, "UW1.44") in pairs
        assert report["routes"][source + "-UW1.44"]["max_mm"] == limit
    for pair, budget in [(("U1.L6", "DP40.16"), 21.), (("U1.L4", "DP40.31"), 16.5),
                         (("U1.H6", "DP40.29"), 20.5), (("U1.K6", "DP40.37"), 26.5),
                         (("U1.L5", "DP40.27"), 16.), (("U1.K4", "DP40.32"), 21.5),
                         (("U1.E4", "DP40.40"), 25.), (("U1.D4", "DP40.12"), 36.)]:
        assert pair in pairs
        leg = report["routes"]["-".join(pair)]
        assert leg["header_face"] == "F.Cu" and leg["max_mm"] == budget
    assert report["routes"]["U1.A4-UW1.43"]["max_mm"] == 10.0
    assert ("U1.K14", "D2.1") in pairs
    for pair, budget in [(("U1.G3", "R7.1"), 42.), (("D2.2", "R7.2"), 6.),
                         (("U1.H4", "DP40.15"), 19.), (("U1.G4", "DP40.5"), 33.5),
                         (("RC4.2", "DP40.5"), 32.5),
                         (("C43.1", "U1.D7"), 10.), (("U1.D7", "R6.1"), 3.5)]:
        assert pair in pairs
        assert report["routes"]["-".join(pair)]["max_mm"] == budget
    assert ("L2.2", "Q2.2") in pairs
    assert {"U1.F19-Q4.1", "Q4.1-RH13.2", "U1.G18-RH3.1", "U1.G18-RH15.1",
            "RH15.1-RH3.1", "U7.9-Q2.1", "Q2.1-RP3.2", "Q2.3-U4.A1",
            "Q2.3-R44.1", "R44.1-U4.A1"} <= report["routes"].keys()
    assert report["routes"]["U1.F19-RH13.2"]["through_pad"] == "Q4.1"
    assert report["routes"]["U1.G18-RH3.1"]["max_mm"] == 73.
    assert len(set(map(frozenset, pairs))) == len(pairs)
    assert report["passed"], report


def test_capacitors_stay_next_to_the_pin_they_serve():
    """Their nets were checked, their places were not. Every capacitor is moved away once, and one onto another."""
    from dataclasses import replace

    from rea_hardware import routing
    from rescope.control_paths import BOARD, NEAR, near

    real = routing.load(BOARD).pads
    at = {f"{p.ref}.{p.num}": p for p in real}
    spots = {cap: pin for pins, caps in NEAR.values() for pin, cap in zip(pins, caps, strict=True)}
    assert set(spots) == {"CS16.1", "CS17.1", "CS18.1", "CS19.1", "C44.1", "C52.1", "CE1.1", "CW27.1",
                          "C55.1", "C56.1", "C57.1", "CS13.1"}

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


def test_capacitors_of_this_board():
    from rea_hardware import routing
    from rescope.control_paths import BOARD, near

    rows = near(routing.load(BOARD).pads)
    assert all(row["passed"] for row in rows.values()), rows


def test_moved_resistors_keep_clear_of_plated_lands():
    refs = set("RC1 RC3 R4 R6 RS7 RP5 RP7 R23 RD5 RH13 R42 R38 R19".split())
    check, = run_gates(ROOT, only=["board.tht_smd"], offline=True)["results"]
    assert check["status"] in {"PASS", "WARN"}
    m = check["metrics"]["tht_smd"]
    assert m["min_mm"] >= 2.03 and m["review_mm"] >= 3.05
    close = [r for r in m["rows"] if r["band"] == "below_min"
             and r["smd"].split(".")[0] in refs]
    assert not close, close
