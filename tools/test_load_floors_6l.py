"""Every load on a 5 V net is held at its own pin to its own sourced minimum. Each planted fault must be found."""
import copy
import json

import pytest

from rescope import load_floors as lf
from rescope.make_critical import ROOT, STEM, Design

SCH = Design(ROOT / f"hardware/{STEM}.kicad_sch")
TABLE = lf.table()


def found(net=None, edit=None, volts=None):
    table = copy.deepcopy(TABLE)
    if edit:
        edit(table)
    return lf.problems({**SCH.net, **(net or {})}, table, volts or lf.voltages())


def test_the_board_passes():
    assert not found()


def test_ports_and_parts_have_their_own_minimum():
    rows = {p: r["min_V"] for p, r in TABLE["loads"].items()}
    assert rows["TYPEC2.A4B9"] == rows["TYPEC2.B4A9"] == 4.75
    assert (rows["HDMI1.18"], TABLE["loads"]["HDMI1.18"]["max_V"]) == (4.8, 5.3)
    assert (rows["U2.2"], rows["U2.17"], rows["U2.20"], rows["U3.4"], rows["U6.5"]) == (3., 3., 3., 2.7, 2.7)
    assert rows["U4.B1"] == rows["U5.B1"] == 1.8
    # The enable divider decides, not the 1.8 V start-up input of the data sheet.
    assert rows["U8.10"] >= lf.five_volt.enable()[0][1] > 1.8
    assert {rows[p] for p in ("J1.1", "J1.12", "J1.23", "DP40.2", "DP40.4")} == {4.5}


@pytest.mark.parametrize("net, edit, volts, where, text", [
    ({"U99.1": "+5V"}, None, None, "U99.1", "no sourced minimum"),
    ({"R99.1": "+5V"}, None, None, "R99.1", "no sourced minimum"),
    ({"J2.1": lf.HDMI}, None, None, "J2.1", "no sourced minimum"),
    ({"U99.1": "AUX_5V"}, None, None, "AUX_5V", "no voltage"),
    (None, lambda t: t["loads"].pop("U3.4"), None, "U3.4", "no sourced minimum"),
    (None, lambda t: t["loads"].pop("DP40.2"), None, "DP40.2", "no sourced minimum"),
    (None, lambda t: t["loads"]["J1.12"].update(source=" "), None, "J1.12", "no sourced minimum"),
    (None, lambda t: t["loads"]["U2.2"].pop("min_V"), None, "U2.2", "no sourced minimum"),
    (None, lambda t: t["not_loads"].update({"R52.1": ""}), None, "R52.1", "no sourced minimum"),
    (None, lambda t: t["loads"]["U8.10"].update(min_V=1.8), None, "U8.10", "enable"),
    ({"U3.4": "GND"}, None, None, "U3.4", "not on a 5 V net"),
    ({"HDMI1.18": "+5V"}, None, None, "HDMI1.18", "below"),
    ({"TYPEC2.A4B9": "+5V"}, None, None, "TYPEC2.A4B9", "below"),
    (None, None, {"+5V": (4.49, 5.5)}, "J1.1", "below"),
    (None, None, {"+5V": (4.3, 5.5)}, "U8.10", "below"),
    (None, None, {lf.HDMI: (4.79, 5.2)}, "HDMI1.18", "below"),
    (None, None, {lf.HDMI: (4.9, 5.31)}, "HDMI1.18", "above"),
    (None, None, {lf.USB1: (4.9, 5.26)}, "TYPEC2.B4A9", "above")])
def test_a_planted_fault_is_found(net, edit, volts, where, text):
    rows = found(net, edit, volts and {**lf.voltages(), **volts})
    assert any(w == where and text in message for w, message in rows), rows


def test_the_load_line_uses_the_strictest_load_that_is_on_the_rail():
    """A port moved back to +5V takes its 4.75 V with it. That is why no waiver is needed."""
    assert 4.5 < lf.rail_floor(SCH.net) < 4.6
    assert lf.rail_floor({**SCH.net, "TYPEC2.A4B9": "+5V"}) >= 4.75
    assert lf.rail_floor({**SCH.net, "HDMI1.18": "+5V"}) >= 4.8
    assert json.loads((ROOT / "rea/critical.json").read_text())["supply"]["bus_floor_V"] == lf.rail_floor(SCH.net)


def test_the_layout_is_judged_at_each_pin():
    """dc_drop holds the copper of the layout to what the model leaves, for every load of the table."""
    budgets = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"][0]["budgets"]
    ends = {pads[1] for b in budgets for net, pads in b["path"].items() if net != "GND"}
    assert {p for p in TABLE["loads"] if p not in ("TYPEC2.B4A9",)} <= ends  # B4A9 is one contact with A4B9 there
    assert all(b["available_mV"] > b["fixed_mV"] for b in budgets if b["name"].startswith("5 V "))


def test_the_supply_requirement_is_written_down():
    text = " ".join((ROOT / "docs/fab/electrical/CHANGES.md").read_text().split())
    assert "at least 4.845 V at the TYPEC1 plug" in text and "4 mA" in text
    assert lf.PLUG_V == 4.845
    for name in ("firmware/BRINGUP.md", "docs/fab/electrical/TABLES.md"):
        assert "4.50 V" in (ROOT / name).read_text(), name
