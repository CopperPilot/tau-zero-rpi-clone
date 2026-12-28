"""The thermal table of TABLES.md section 5 must follow from the model, and the cap in the model from the device tree."""
from pathlib import Path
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


def test_the_cap_and_the_trip_of_the_model_are_those_of_the_device_tree():
    dts = (ROOT / "firmware/u-boot/dts/sun50i-h616-tau-zero.dts").read_text()
    assert "/delete-node/ opp-1032000000;" in dts and "/delete-node/ opp-1008000000;" not in dts
    assert dts.count(f"temperature = <{thermal.TRIP}000>;") == 4
