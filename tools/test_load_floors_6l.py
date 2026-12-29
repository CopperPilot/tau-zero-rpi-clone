"""Every load on a 5 V net is held at its own pin to its own sourced minimum. Each planted fault must be found."""
import copy
import json

import pytest

from rescope import five_volt as fv, load_floors as lf
from rescope.make_critical import ROOT, STEM, Design

SCH = Design(ROOT / f"hardware/{STEM}.kicad_sch")
TABLE = lf.table()


def found(net=None, edit=None, volts=None):
    table = copy.deepcopy(TABLE)
    if edit:
        edit(table)
    net = {**SCH.net, **(net or {})}
    return lf.problems(net, table, {**lf.voltages(net), **(volts or {})}, SCH.capacitors)


def test_the_board_passes():
    assert not found()


def test_ports_and_parts_have_their_own_minimum():
    rows = {p: r["min_V"] for p, r in TABLE["loads"].items()}
    assert rows["TYPEC2.A4B9"] == rows["TYPEC2.B4A9"] == 4.75
    assert (rows["HDMI1.18"], TABLE["loads"]["HDMI1.18"]["max_V"]) == (4.8, 5.3)
    assert (rows["U2.2"], rows["U2.17"], rows["U2.20"], rows["U3.4"], rows["U6.5"]) == (3., 3., 3., 2.7, 2.7)
    assert rows["U4.B1"] == rows["U5.B1"] == rows["U9.B1"] == 1.8
    # The enable divider decides, not the 1.8 V start-up input of the data sheet.
    assert rows["U8.10"] >= lf.five_volt.enable()[0][1] > 1.8
    # J1 carries the host ports USB2 and USB3.
    assert {(rows[p], TABLE["loads"][p]["max_V"]) for p in ("J1.1", "J1.12", "J1.23")} == {(4.75, 5.25)}
    assert {rows[p] for p in ("DP40.2", "DP40.4")} == {4.75}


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
    # The port follows the input of its switch.
    ({"U4.B1": "+5V"}, None, None, "TYPEC2.A4B9", "below"),
    ({"U5.B1": "+5V"}, None, None, "HDMI1.18", "below"),
    ({"U9.B1": "+5V"}, None, None, "J1.1", "below"),
    # A pin on the wrong 5 V net fails even where the voltage would do.
    ({"J1.12": "+5V1"}, None, None, "J1.12", "belongs on ACC_5V"),
    ({"J1.1": "+5V1", "J1.12": "+5V1", "J1.23": "+5V1"}, None, None, "J1.23", "belongs on ACC_5V"),
    ({"J1.12": lf.USB1}, None, None, "J1.12", "belongs on ACC_5V"),
    ({"TYPEC2.B4A9": "+5V1"}, None, None, "TYPEC2.B4A9", "belongs on " + lf.USB1),
    ({"TYPEC2.A4B9": "ACC_5V"}, None, None, "TYPEC2.A4B9", "belongs on " + lf.USB1),
    ({"U5.B1": lf.USB1}, None, None, "U5.B1", "belongs on +5V1"),
    # The header behind the same switch as J1: not in front of U8, not in front of U9, not behind the switch of TYPEC2.
    ({"DP40.2": "+5V"}, None, None, "DP40.2", "belongs on ACC_5V"),
    ({"DP40.2": "+5V"}, None, None, "DP40.2", "below"),
    ({"DP40.4": "+5V"}, None, None, "DP40.4", "belongs on ACC_5V"),
    ({"DP40.2": "+5V1"}, None, None, "DP40.2", "belongs on ACC_5V"),
    ({"DP40.4": "+5V1"}, None, None, "DP40.4", "belongs on ACC_5V"),
    ({"DP40.2": lf.USB1, "DP40.4": lf.USB1}, None, None, "DP40.2", "belongs on ACC_5V"),
    ({"DP40.4": lf.USB1}, None, None, "DP40.4", "belongs on ACC_5V"),
    ({"DP40.4": "GND"}, None, None, "DP40.4", "belongs on ACC_5V"),
    ({"C3.1": "+5V"}, None, None, "C3.1", "belongs on ACC_5V"),
    ({"C52.1": "+5V1"}, None, None, "C52.1", "belongs on ACC_5V"),
    ({"U9.A1": "+3V3_VCC_IO"}, None, None, "U9.A1", "belongs on +5V1"),
    ({"U4.B1": "GND"}, None, None, lf.USB1, "no voltage"),
    ({"U4.B2": "+5V1"}, None, None, lf.USB1, "no voltage"),
    ({"U8.6": "+5V"}, None, None, "+5V1", "no voltage"),
    # A connector or an IC whose reference starts with C is not a capacitor.
    ({"CN1.1": "+5V"}, None, None, "CN1.1", "no sourced minimum"),
    ({"C99.1": "+5V"}, None, None, "C99.1", "no sourced minimum"),
    ({"J1.12": "+5V"}, None, None, "J1.12", "below"),
    ({"U9.B2": "+5V1"}, None, None, "ACC_5V", "no voltage"),
    (None, None, {"ACC_5V": (4.74, 5.2)}, "DP40.2", "below"),
    (None, None, {"+5V": (4.3, 5.5)}, "U8.10", "below"),
    (None, None, {lf.HDMI: (4.79, 5.2)}, "HDMI1.18", "below"),
    (None, None, {lf.HDMI: (4.9, 5.31)}, "HDMI1.18", "above"),
    (None, None, {lf.USB1: (4.9, 5.26)}, "TYPEC2.B4A9", "above")])
def test_a_planted_fault_is_found(net, edit, volts, where, text):
    rows = found(net, edit, volts)
    assert any(w == where and text in message for w, message in rows), rows


def switched(net=None, code=None, value=None, edit=None):
    guard = json.loads((ROOT / "rea/protection-6l.json").read_text())
    if edit:
        edit(guard["switches"])
    return lf.switch_faults({**SCH.net, **(net or {})}, {**SCH.code, **(code or {})}, {**SCH.value, **(value or {})}, guard)


def test_the_port_switches_pass():
    assert not switched()


OPEN = "unconnected-(U9-ON-PadA1)"


@pytest.mark.parametrize("args, where, text", [
    (dict(value={"R54": "4.7k"}), "R54", "expected 1500 ohm"),
    (dict(code={"R54": "C138135"}), "R54", "expected C155737"),
    (dict(code={"U9": "C55136"}), "U9", "expected C3230039"),
    (dict(net={"U9.A1": OPEN}), "U9.A1", "expected +5V1"),
    (dict(net={"U9.A1": OPEN}, edit=lambda s: s["U9"]["control"].update({"U9.A1": OPEN})), "U9.A1", "open"),
    (dict(net={"U4.A1": "GND"}), "U4.A1", "expected"),
    (dict(net={"R54.2": "+5V1"}), "R54", "ground"),
    (dict(net={"R54.1": "GND"}), "U9.C2", "only"),
    (dict(net={"R55.1": "Net-(U9-ILIM)"}), "U9.C2", "only"),
    (dict(net={"U9.C1": "unconnected-(U9-GND-PadC1)"}), "U9.C1", "not on ground"),
    (dict(net={"U9.A2": "GND"}), "U9.A2", "must be open"),
    (dict(net={"C51.2": "+5V1"}), "C51", "around"),
    (dict(net={"R99.1": "+5V1", "R99.2": "ACC_5V"}), "R99", "around"),
    (dict(net={"C50.1": "+3V3"}), "C50.1", "expected +5V1"),
    (dict(net={"C51.2": "+3V3"}), "C51.2", "not on ground"),
    (dict(code={"C50": "C15525"}), "C50", "expected C315248"),  # 10 uF 6.3 V
    (dict(edit=lambda s: s.pop("U9")), "U9", "protection"),
    # A resistor that fits in the profile and on the board, but gives the wrong limit.
    (dict(value={"R54": "2k"}, edit=lambda s: s["U9"]["resistor"].update(ohm=2000)), "U9", "below its load"),
    (dict(value={"R54": "1k"}, edit=lambda s: s["U9"]["resistor"].update(ohm=1000)), "U9", "at or above 1.2 A"),
    (dict(edit=lambda s: s["U9"].pop("ceiling_A")), "U9", "contacts")])
def test_a_planted_switch_fault_is_found(args, where, text):
    rows = switched(**args)
    assert any(w == where and text in message for w, message in rows), rows


def test_the_load_line_uses_the_strictest_load_that_is_on_the_rail():
    """A port moved back to +5V takes its 4.75 V with it. That is why no waiver is needed."""
    assert lf.rail_floor(SCH.net) == pytest.approx(4.641, abs=.0005)
    # Every pin alone would allow the start of U8 and the copper to it. The eFuse asks for more: less voltage takes more current.
    pins = max(TABLE["loads"][p]["min_V"] for p, n in SCH.net.items() if n == "+5V" and p in TABLE["loads"])
    assert pins == 4.33 and 4.373 < pins + fv.EFUSE_MIN_A * fv.TO_PMIC_OHM < 4.375 < lf.rail_floor(SCH.net)
    assert lf.rail_floor({**SCH.net, "DP40.2": "+5V"}) >= 4.75
    assert lf.rail_floor({**SCH.net, "TYPEC2.A4B9": "+5V"}) >= 4.75
    assert lf.rail_floor({**SCH.net, "HDMI1.18": "+5V"}) >= 4.8
    # The same if the input of the switch moves back, with the loss in the switch on top.
    assert lf.rail_floor({**SCH.net, "U4.B1": "+5V"}) >= 4.75 + lf.five_volt.USB_A * lf.five_volt.SWITCH_OHM
    assert lf.rail_floor({**SCH.net, "U5.B1": "+5V"}) >= 4.8 + lf.five_volt.HDMI_A * lf.five_volt.SWITCH_OHM
    assert json.loads((ROOT / "rea/critical.json").read_text())["supply"]["bus_floor_V"] == lf.rail_floor(SCH.net)


def test_j1_and_the_header_run_from_u8_and_keep_the_limit_of_a_usb_port():
    low, high = lf.voltages(SCH.net)["+5V1"]
    port = lf.voltages(SCH.net)["ACC_5V"]
    assert {SCH.net[p] for p in ("J1.1", "J1.12", "J1.23", "DP40.2", "DP40.4", "C3.1", "C52.1")} == {"ACC_5V"} and SCH.net["U9.B1"] == SCH.net["U9.A1"] == "+5V1"
    assert port == (pytest.approx(low - fv.ACC_A * fv.SWITCH_OHM), high) and port[0] - 4.75 > .16 and high < 5.25
    budgets = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"][0]["budgets"]
    rows = [b for b in budgets if b["name"].startswith(("5 V J1.", "5 V DP40."))]
    assert len(rows) == 5 and all(b["path"]["+5V1"] == ["R50.1", "U9.B1"] and b["path"]["ACC_5V"][0] == "U9.B2" and "+5V" not in b["path"] for b in rows)
    # Room for the current of J1 and the header itself, which the load case does not have.
    assert all(1000 * (low - 4.75) - b["available_mV"] > 200 * fv.budget_W(4.845) / fv.accessory_W(1.) for b in rows)


def test_the_minimum_of_the_header_says_where_it_comes_from():
    """No source sets one. 4.75 V stays as our own floor, and the text says so."""
    for pin in ("DP40.2", "DP40.4"):
        text = TABLE["loads"][pin]["source"]
        assert "No source sets a minimum" in text and "4.75 V is kept" in text and "4.63" not in text


def test_the_layout_is_judged_at_each_pin():
    """dc_drop holds the copper of the layout to what the model leaves, for every load of the table."""
    budgets = json.loads((ROOT / "rea/critical.json").read_text())["dc_drop"]["cases"][0]["budgets"]
    ends = {pads[1] for b in budgets for net, pads in b["path"].items() if net != "GND"}
    assert {p for p in TABLE["loads"] if p not in ("TYPEC2.B4A9",)} <= ends  # B4A9 is one contact with A4B9 there
    assert all(b["available_mV"] > b["fixed_mV"] for b in budgets if b["name"].startswith("5 V "))


def test_the_supply_requirement_is_written_down():
    text = " ".join((ROOT / "docs/fab/electrical/CHANGES.md").read_text().split())
    assert "at least 4.845 V at the TYPEC1 plug" in text and "only 1 mA" in text
    assert lf.PLUG_V == 4.845
    for name in ("firmware/BRINGUP.md", "docs/fab/electrical/TABLES.md"):
        assert "4.75 V" in (ROOT / name).read_text() and "4.63" not in (ROOT / name).read_text(), name


def test_no_document_allows_power_through_the_header():
    """The header is behind U9 and U8, which pass nothing on to +5V. A Raspberry Pi can be powered there, this board cannot."""
    for name in ("firmware/BRINGUP.md", "README.md"):
        text = " ".join((ROOT / name).read_text().split())
        assert "can NOT be powered through the 40-pin header" in text and "Raspberry Pi" in text and "UPS" in text and "PoE" in text, name
    for name in ("firmware/BRINGUP.md", "README.md", "docs/fab/electrical/CHANGES.md", "docs/fab/electrical/TABLES.md", "docs/WAIVERS.md"):
        text = " ".join((ROOT / name).read_text().split())
        for old in ("powers the whole board", "Allowed: 4.75 to 5.25 V", "4.75-5.25 V, 3 A", "Powers the board", "stay on +5V.**", "The header stays on +5V"):
            assert old not in text, (name, old)
