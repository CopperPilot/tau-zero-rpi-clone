"""Both ends of the card data nets and their two-plane return must be present."""
import json
from pathlib import Path

import pytest

from rescope.frame import layer
from rescope.sd_protection import measure

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def test_sd_protection_leads_and_return():
    result = measure(BOARD)
    assert result.status == "PASS", result.findings
    cfg = result.metrics["profile"]
    assert cfg["ground_net"] == "GND" and set(cfg["planes"]) == {layer("In1.Cu"), layer("In3.Cu")}
    assert cfg["max_contact_transitions"] == 1
    assert cfg["max_contact_mm"] <= 8 and cfg["max_return_mm"] <= .25
    for row in result.metrics["clamps"].values():
        assert row["return_mm"] == 0
        assert len(row["contact_transitions"]) == 1
        assert row["load_mm"] > row["contact_mm"]


def test_sd_protection_requires_exact_assignment(tmp_path):
    cfg = json.loads((ROOT / "rea/clamps-sd-6l.json").read_text())
    cfg["branches"]["SDC0_D1"]["load"] = "U1.J3"
    (tmp_path / "rea").mkdir()
    (tmp_path / "rea/clamps-sd-6l.json").write_text(json.dumps(cfg))
    with pytest.raises(ValueError):
        measure(BOARD, tmp_path)


def test_sd_board_flight_includes_both_clock_legs_and_all_card_data():
    """Project limits, 120 ps to the clock and STORAGE_MM of clock, 35 mm until 29 Dec (draft C3 of BRANCHES.md). These omit the card, drivers and series R delay."""
    from rea_hardware import route_paths
    from rescope.control_paths import STORAGE_MM

    ref = ("U1.K1", "RS4.2", "RS4.1", "TF1.5")
    group = [ref, ("U1.K3", "TF1.3"), ("U1.J3", "TF1.7"), ("U1.J2", "TF1.8"),
             ("U1.L3", "TF1.1"), ("U1.L2", "TF1.2")]
    timing = route_paths.measure(BOARD, group, reference_path=ref, max_skew_ps=120., max_mm={ref: STORAGE_MM})
    assert timing["passed"], timing
    names = ("CLK", "CMD", "D0", "D1", "D2", "D3")
    assert not layer_changes({n: row["transitions"] for n, row in zip(names, timing["paths"], strict=True)})


def layer_changes(count):
    """Lines of the card with too many layer changes. CLK: 2, our own figure of 24 Dec (draft row B22 asks 3). CMD and data: 4, NVIDIA Jetson AGX Orin
    Design Guide DG-10653-001 v1.6 p93, table 11-3, SD card and SDIO, "Max Via Count PTH 4". The H616 guide names no number for the card."""
    return {name: n for name, n in count.items() if n > (2 if name == "CLK" else 4)}


def test_every_line_of_the_card_is_counted():
    h12b = dict(CLK=3, CMD=4, D0=4, D1=2, D2=2, D3=3)
    assert layer_changes(h12b) == {"CLK": 3}
    for name in h12b:
        assert name in layer_changes({**h12b, name: 5})
    assert not layer_changes(dict(CLK=2, CMD=4, D0=4, D1=4, D2=4, D3=4))


def test_sd_lengths_of_the_soc_layout_guide():
    """Allwinner H616 Hardware Design Guide V1.0 section 2.9 (PDF p18): D0-D3 within 500 mil of CLK, and at most
    300 mil from the CLK ball to its series resistor. CMD has no limit there, the 120 ps above holds it."""
    from rea_hardware import route_paths, routing

    ref = ("U1.K1", "RS4.2", "RS4.1", "TF1.5")
    data = [("U1.J3", "TF1.7"), ("U1.J2", "TF1.8"), ("U1.L3", "TF1.1"), ("U1.L2", "TF1.2")]
    clock, *rows = route_paths.measure(BOARD, [ref, *data], reference_path=ref, max_skew_ps=1e4, max_mm={ref: 1e3})["paths"]
    off = {pads: round(row["board_mm"] - clock["board_mm"], 2) for pads, row in zip(data, rows, strict=True)}
    assert max(map(abs, off.values())) < 12.7, off
    board = routing.load(BOARD)
    net = next(p.net for p in board.pads if (p.ref, p.num) == ("U1", "K1"))
    assert sum(t.length for t in board.tracks if t.net == net) <= 7.62
