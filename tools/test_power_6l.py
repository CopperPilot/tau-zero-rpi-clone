"""Power regressions for both branch switches, the eFuse, buck, RTC and host controller."""
import json

import pytest

from rescope import local_power
from rescope.frame import layer, parts


def test_power_contacts_and_efuse():
    out = local_power.measure()
    assert out["status"] == "PASS", out["locations"]["findings"]
    c = out["contacts"]
    assert c["status"] == "PASS", c["findings"]
    measured = c["metrics"]["local_power"]
    assert measured["refill"]["stable"]
    assert len(measured["refill"]["connections"]) >= 29
    assert len(measured["routes"]) >= 24
    routes = measured["routes"]
    for i, (lx, fb) in enumerate(((18, 16), (19, 1), (3, 4)), 1):
        assert routes[f"U2.{lx}-LP{i}.1"]["net"] == f"Net-(U2-LX{i})"
        assert routes[f"U2.{fb}-LP{i}.2"]["net"] == ("+0V9_VDD_SYS", "+0V9_VDD_CPU", "+1V35_VCC_DRAM")[i - 1]
    assert all(row["connected"] for row in measured["refill"]["connections"])
    assert all(0 < row["mm"] <= row["max_mm"] for row in measured["routes"].values())
    sw = out["locations"]["metrics"]["protection"]["devices"]
    assert sw.keys() == {"U4", "U5", "U6", "U9"}
    for name in ("U4", "U5", "U9"):
        assert 0 < sw[name]["track_mm"] <= 1.1 and sw[name]["vias"] == 0
    assert sw["U4"]["local"]["U4.B1"]["ref"] == "CU4"
    assert sw["U4"]["local"]["U4.B1"]["nominal_uF"] == pytest.approx(10)
    u6 = sw["U6"]
    assert 0 < u6["track_mm"] <= u6["max_track_mm"] == 2.1 and u6["vias"] <= 2
    assert u6["nominal_A"] == pytest.approx(2.625, abs=.001) and u6["max_A"] < 3, u6


def test_u7_port_strap_and_controller_lands():
    db = json.loads((local_power.ROOT / "rea/parts-6l.json").read_text())
    pins = db["pin_tables"]["U7"]["pins"]
    assert pins["3"]["name"] == "PORT" and pins["3"]["net"].endswith("/PORT_DFP")
    assert pins["11"]["net"] == pins["10"]["net"] == "GND"
    assert pins["12"]["net"] == "+3V3" and pins["9"]["net"].endswith("/HOST_ID")
    assert {int(k) for k, row in pins.items() if row["net"] is None} == {4, 5, 6, 7, 8}
    drawing = db["land_patterns"]["TI TUSB320LI RWB0012A"]
    for k in pins:
        side = int(k) in (1, 2, 7, 8)
        assert drawing["lands"][k]["size"] == ([.70, .20] if side else [.20, .50])
        assert drawing["separate_paste"][k]["size"] == ([.67, .20] if side else [.20, .50])
        assert drawing["mask_margin_mm"][k] == .02


def test_straight_buck_switch_path():
    from rea_hardware import routing

    copper = routing.load(local_power.BOARD)
    lx = "Net-(U3-LX)"
    assert not [v for v in copper.vias if v.net == lx]
    tracks = [t for t in copper.tracks if t.net == lx]
    assert tracks and all(t.layer == parts(local_power.BOARD)["U3"].layer and t.w >= .50 for t in tracks)
    assert sum(t.length for t in tracks) <= 3.25


def test_3v3_plane_path_at_header_survives_refill():
    from rescope import supply_crossing

    result = supply_crossing.measure()
    assert result["stable"] and result["passes"], result
    for mode in ("saved", "refill"):
        upper = result[mode]["metrics"]["plane_paths"]["CS13_1V8"]
        assert upper["connected"] and upper["clear_width_mm"] >= .25
        bypass = result[mode]["metrics"]["plane_paths"]["DP40_15_16"]
        assert bypass["connected"] and bypass["clear_width_mm"] >= .30
        assert bypass["profile"]["layer"] == layer("In4.Cu")
        assert bypass["profile"]["net"] == "+3V3"


def test_bore_edges_on_both_faces_and_via_pair_spacing():
    from rea_hardware.gates import run_gates

    check, = run_gates(local_power.ROOT, only=["board.via_lands"], offline=True)["results"]
    assert check["status"] == "PASS", check["findings"]
    m = check["metrics"]["via_lands"]
    assert m["smd_faces"] >= 1000
    assert m["crossing_bores"] == m["crossing_lands"] == 0
    assert m["through_vias"] > 0 and m["contacts"]
    spacing = check["metrics"]["via_spacing"]
    assert spacing["min_mm"] == .10 and spacing["below_min"] == 0
    assert all(row["gap_mm"] >= .10 for row in spacing["pairs"])


def test_dram_and_io_dc_sensitivity_loads():
    from rescope import rail_study
    from rea_hardware import routing

    board = routing.load(local_power.BOARD)
    dram = rail_study.cases(board, "+1V35_VCC_DRAM")["1A"]
    assert sum(dram.values()) == pytest.approx(1)
    assert len(dram) == 23
    assert sum(p.startswith("UD1.") for p in dram) == 18
    io = rail_study.cases(board, "+3V3_VCC_IO")["20mA_each"]
    assert sum(io.values()) == pytest.approx(.106)
    for ref in ("R39.1", "RH14.1", "Q5.2"):
        assert io[ref] == .002
