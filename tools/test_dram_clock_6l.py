"""Board-level DDR3L flight screens. Package and receiver margins need separate evidence."""
import math
from pathlib import Path

import yaml

from rea_hardware.gates import ddr

from rescope import ddr_limits


ROOT = Path(__file__).resolve().parents[1]


def test_memory_clock_and_address_flight():
    b = ddr.load(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    spec = yaml.safe_load((ROOT / "rea/spec.yaml").read_text())["electrical"]
    assert spec["ddr_rules"] == "micron-tn4113-ddr3"
    budget = ddr_limits.rules()[0]
    groups = {g["name"]: g for g in spec["high_speed"]}
    clock = groups["DDR_CK"]
    assert set(clock["nets"]) == {"DDR_CK_P", "DDR_CK_N"}
    assert clock["tolerance_mm"] <= .1 and clock["max_vias"] <= 2
    assert not b.land_errors

    def path(net):
        terminals = [p for p in b.pads if p.net == net]
        assert sum(p.dram for p in terminals) == 1, net
        assert all(p.land is not None for p in terminals), net
        measured = ddr.measure(b, net)
        assert measured and len(measured.paths) == 1, net
        return measured

    p, n = (path(net) for net in clock["nets"])
    assert len(p.vias) == len(n.vias) <= clock["max_vias"]
    assert abs(p.mm - n.mm) <= clock["tolerance_mm"]
    assert abs(p.ps - n.ps) <= budget["ck_pn"] <= .75
    reference = (p.ps + n.ps) / 2
    ca = groups["DDR_CA"]["nets"]
    assert len(set(ca)) == len(ca) == 25
    # M7 is an unconnected die pad on the fitted 4 Gb option. Retain the
    # project's A15 routing allowance for the alternate without qualifying it.
    assert "DDR_A15" in ca
    for net in ca:
        assert abs(path(net).ps - reference) <= budget["ca_ck"] <= 44, net


def test_kept_limits_on_this_board():
    """The rows of the ten-layer rule set that are stricter than the DDR3 set of board.ddr."""
    result = ddr_limits.screen(ddr.load(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"))
    assert result.status in ("PASS", "WARN"), [(f.where, f.message[:120]) for f in result.findings if f.severity == "error"]


def test_repaired_memory_tuning_gaps():
    """Keep the repaired folds clear of the spacing sites found on c30870c8 and dfcab2de."""
    from rea_hardware import route_gaps

    report = route_gaps.inspect(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb",
                                width_mm=.10, gap_mm=.10, same_net_gap_mm=.102)
    spans = report["same_net_parallel"]["spans"]
    assert not [s for s in spans if {"DDR_A1", "DDR_A15"}.intersection(s["nets"])]
    # Keep the other two legacy close pairs visible while protecting the
    # three widened DQ14 tuning gaps without tying the test to segment IDs.
    dq14 = [s for s in spans if "DDR_DQ14" in s["nets"]]
    assert len(dq14) <= 2, dq14


def test_memory_address_clearance_at_t17():
    """Retain the measured margin of the escape flagged by the eef33e34 DFM trial."""
    from rea_hardware import route_gaps, routing

    report = route_gaps.inspect(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb",
                                width_mm=.09, gap_mm=.102)
    # Look around the ball itself on every layer. The radius covers the whole window used before.
    board = routing.load(ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    ball, = [p for p in board.pads if (p.ref, p.num) == ("U1", "T17")]
    hits = [row for row in report["findings"]
            if row["category"] == "segment"
            and {row["net"], row["other_net"]} in ({"GND", "DDR_A14"}, {"GND", "DDR_A2"})
            and math.dist(row["xy_mm"], (ball.x, ball.y)) <= 1.41]
    assert not hits, hits


def test_dq7_retune_and_escape():
    """Protect flight and spacing gained at N5. This is a layout regression limit."""
    from rea_hardware import route_gaps

    board = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
    model = ddr.load(board)
    dq7, strobe_p, strobe_n = [
        ddr.measure(model, n) for n in ("DDR_DQ7", "DDR_DQS0_P", "DDR_DQS0_N")
    ]
    assert not model.land_errors
    assert all(item and len(item.paths) == 1 for item in (dq7, strobe_p, strobe_n))
    assert len(dq7.vias) <= 2
    assert abs(dq7.ps - (strobe_p.ps + strobe_n.ps) / 2) <= .5
    assert dq7.mm <= 16.
    report = route_gaps.inspect(board, width_mm=.1, gap_mm=.102, same_net_gap_mm=.102)
    hits = [row for row in report["findings"]
            if "DDR_DQ7" in (row["net"], row.get("other_net"))
            and row["category"] in ("width", "segment", "same_net_parallel")]
    assert not hits, hits
