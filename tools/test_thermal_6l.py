"""The thermal table of TABLES.md section 5 must follow from the model, and the cap in the model from the device tree."""
from pathlib import Path
import re
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/rescope"))
import thermal


def test_power_and_temperature_are_inverse():
    for air in (25, 40):
        for board in thermal.BOARD_TO_AIR:
            assert thermal.temperatures(thermal.soc_power(105, air, board=board), air, board=board)[1] == pytest.approx(105)


def test_the_table_holds_the_model_numbers():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("## 5. SoC temperature"):text.index("## 6. Antenna")]
    for air in (25, 40):
        for limit in (70, 105, 110):
            assert f"{thermal.soc_power(limit, air):.2f} W" in text, (air, limit)
        for name, sys_w in (("1008 MHz", 0), ("1008 MHz", thermal.SYS_GUIDE), ("480 MHz", 0), ("480 MHz", thermal.SYS_GUIDE)):
            got = thermal.temperatures(thermal.CPU[name] + thermal.INTERFACE + sys_w, air)
            assert f"{got[0]:.0f} / {got[1]:.0f} C" in text, (air, name, sys_w)


def test_the_measured_board_rows_follow_the_model():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5a."):text.index("### 5b.")]
    assert "{:.1f} to {:.1f} C/W".format(*thermal.WHOLE_BOARD) in text and thermal.WHOLE_BOARD[0] < thermal.WHOLE_BOARD[1]
    for air in (25, 40):
        for power in (thermal.board_power(), thermal.FULL):
            assert f"{power:.2f} W" in text
            assert "{:.0f} to {:.0f} C".format(*(air + power * r for r in thermal.WHOLE_BOARD)) in text, (air, power)
            assert f"at most {thermal.sink(power, air) - thermal.JUNCTION_TO_CASE - 1:.0f} C/W" in text, (air, power)


def test_a_sink_of_the_calculated_size_holds_the_limit():
    r, board = thermal.sink(2.2, 40), thermal.WHOLE_BOARD[1]
    assert 40 + 2.2 * r * board / (r + board) == pytest.approx(70)


def test_no_temperature_row_is_a_pass():
    """Everything in section 5 rests on another board or on assumed numbers."""
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5a."):text.index("## 6. Antenna")]
    assert "PASS" not in text


def test_a_neck_warms_like_a_bar_with_both_ends_held():
    """Independent of the formula: I^2 R l / (8 k A) of a copper bar, 0.5 x 0.0152 mm, 2 mm long, k and rho tied by Wiedemann-Franz at 85 C."""
    rho, area, length, amp = 2.16e-8, .5e-3 * 15.2e-6, 2e-3, 1.
    k, ohm = thermal.LORENZ * thermal.NECK_END / rho, rho * length / area
    assert thermal.neck_rise(amp * ohm) == pytest.approx(amp ** 2 * ohm * length / (8 * k * area), rel=.01)


def test_the_neck_table_follows_the_formula_and_stays_open():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5e."):text.index("## 6. Antenna")]
    rows = re.findall(r"^\| \S+ \| [\d.]+ A \| ([\d.]+) mV \| ([\d.]+) mV \| .* \| ([\d.]+) K \| \d+ mW \|$", text, re.M)
    assert len(rows) == 4
    for whole, neck, rise in rows:
        assert float(neck) < float(whole) and thermal.neck_rise(float(neck) / 1e3) == pytest.approx(float(rise), abs=.0055) and float(rise) < thermal.NECK_RISE
    worst = max(float(neck) for _, neck, _ in rows)
    assert f"{thermal.neck_rise(2 * worst / 1e3):.1f} K at the most" in text
    assert f"**{thermal.neck_volt() * 1e3:.1f} mV across one neck**" in text and "**OPEN until" in text and "not the release board" in text


def test_the_cap_and_the_trip_of_the_model_are_those_of_the_device_tree():
    dts = (ROOT / "firmware/u-boot/dts/sun50i-h616-tau-zero.dts").read_text()
    assert "/delete-node/ opp-1032000000;" in dts and "/delete-node/ opp-1008000000;" not in dts
    assert dts.count(f"temperature = <{thermal.TRIP}000>;") == 4


def test_5e_names_the_command_that_closes_it():
    text = (ROOT / "docs/fab/electrical/TABLES.md").read_text()
    text = text[text.index("### 5e."):text.index("## 6. Antenna")]
    assert "`python tools/rescope/necks.py BOARD.kicad_pcb`" in text and (ROOT / "tools/rescope/necks.py").is_file()


def test_the_neck_of_a_strip_is_found():
    """10 mm wide, 1 mm wide for 2 mm, 10 mm wide again, 1 A along x: the neck carries it all and drops I rho l / (w t)."""
    import numpy as np
    import types
    import necks
    ohm = necks.RHO / .0152
    edges, volt, corners, index, solution = [(0, 5, 10), (5, 7, 1), (7, 12, 10)], 0., [], [], []
    for a, b, w in edges:
        end = volt + ohm * (b - a) / w
        n = len(solution)
        solution += [volt, end, end, volt]
        square = [(a, 0), (b, 0), (b, w), (a, w)]
        for t in ((0, 1, 2), (0, 2, 3)):
            corners.append([square[i] for i in t])
            index.append([n + i for i in t])
        volt = end
    mesh = types.SimpleNamespace(elements=[("In4.Cu", np.array(corners, float), np.array(index))], solution=np.array(solution))
    r = necks.neck(mesh, {"L.1": volt * 1e3}, {"L.1": 1.})
    assert r["current"] == pytest.approx(1, rel=1e-6) and r["copper"] == "In4 1.00" and 5 <= r["at"][0] <= 7
    assert r["neck"] == pytest.approx(ohm * 2 * 1e3, rel=.02) and r["rise"] == thermal.neck_rise(r["neck"] / 1e3)
