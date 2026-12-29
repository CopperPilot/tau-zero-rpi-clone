"""Owner decisions of 28 Dec: a row of TABLES.md section 8 may move behind the order only with a BRINGUP.md step that has a limit."""
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLES, BRINGUP, CHECKLIST, README, WAIVERS = ((ROOT / p).read_text() for p in (
    "docs/fab/electrical/TABLES.md", "firmware/BRINGUP.md", "docs/rescope/CHECKLIST.md", "README.md", "docs/WAIVERS.md"))
# docs/BRIEF.md, owner decision 4: these rows and no other
MOVED = {"2": "11.2", "3": "11.3", "6a": "11.4", "8": "11.5", "8a": "11.6", "9": "11.7", "11": "11.8", "12": "11.9", "15": "11.10", "16": "11.11"}
STEPS = {**MOVED, "U8 spikes": "11.1", "DDR_VREF": "11.14", "3.3 V at the header": "11.15"}
MARK = "**R9, first board**"
NUMBER = r"\d+(\.\d+)? ?(V|mV|A|ppm|C|dB|ms|kOhm|errors)\b"


def heading(step):
    return re.search(rf"^### {re.escape(step)} (.*)$", BRINGUP, re.M)


def step_text(step):
    start = heading(step).end()
    return BRINGUP[start:re.compile(r"^##", re.M).search(BRINGUP, start).start()]


def anchor(step):
    """GitHub's anchor of a heading."""
    return re.sub(r"[^\w\- ]", "", f"{step} {heading(step)[1]}".lower()).replace(" ", "-")


def rows_of_section_8():
    text = TABLES[TABLES.index("## 8. Open blockers"):TABLES.index("### Waivers")]
    return {line.split("|")[1].strip(): line for line in text.splitlines() if re.match(r"\| \d+a? \|", line)}


def test_exactly_the_rows_of_the_owner_moved():
    rows = rows_of_section_8()
    assert {n for n, line in rows.items() if MARK in line} == set(MOVED)
    brief = " ".join((ROOT / "docs/BRIEF.md").read_text().split())
    assert "rows 2, 3, 6a, 8, 8a, 9, 11 (LW1 only), 12, 15 and 16 can only be closed on a real board" in brief
    assert "LW1: " + MARK in rows["11"]
    assert "antenna layout (section 6) must pass before the order" in rows["12"]


@pytest.mark.parametrize("row,step", MOVED.items())
def test_a_moved_row_links_to_its_step(row, step):
    link = f"BRINGUP.md {step}](../../../firmware/BRINGUP.md#{anchor(step)})"
    assert link in rows_of_section_8()[row] and f"TABLES section 8 row {row}." in step_text(step)


# Steps that no R9 item names yet: 11.12 for C54, 11.13 is a question to the owner (TABLES.md section 8), 11.16 for the SDIO pull-ups inside U1
@pytest.mark.parametrize("step", [*STEPS.values(), "11.12", "11.13", "11.16"])
def test_a_step_has_method_instrument_limit_and_source(step):
    text = step_text(step)
    for name in ("Instrument", "Method", "Source"):
        assert len(re.findall(rf"^- \*\*{name}:\*\* \S", text, re.M)) == 1, name
    limits = re.findall(r"^- \*\*Pass[^*]*:\*\* (.*)$", text, re.M)
    assert limits and all(re.search(NUMBER, line.replace("*", "")) for line in limits)
    assert "**Stop:**" in text or "**Stop** " in text


@pytest.mark.parametrize("row,step", STEPS.items())
def test_every_step_is_an_open_r9_item(row, step):
    found = re.findall(rf"^- \[ \] (R9\.\d+) \(H\) (.*)\n  - Proof: \[BRINGUP\.md {re.escape(step)}\]\(\.\./\.\./firmware/BRINGUP\.md#{re.escape(anchor(step))}\)(.*)$", CHECKLIST, re.M)
    (_, words, proof), = found
    assert re.search(NUMBER, words) and (row not in MOVED or f"section 8 row {row}," in proof)


def test_the_limits_of_the_checklist_are_those_of_the_step():
    for step in STEPS.values():
        words = re.search(rf"^- \[ \] R9\.\d+ \(H\) (.*)\n  - Proof: \[BRINGUP\.md {re.escape(step)}\]", CHECKLIST, re.M)[1]
        text = step_text(step)
        for number in re.findall(r"(?<![\w.])-?\d+(?:\.\d+)?(?= |,|\.|$)", re.sub(r"\(waivers.*?\)|^26 MHz crystal", "", words)):
            assert number in text, (step, number)


def test_the_header_step_has_the_numbers_of_the_calculation():
    """The 30 mV reserve of U3 is not in its data sheet. Only this step proves it."""
    head = json.loads((ROOT / "rea/supply-paths-6l.json").read_text())["header"]
    reserve, = {load["reserve_mV"] for load in json.loads((ROOT / "rea/critical.json").read_text())["feedback"]["U3"]["loads"].values()}
    text = step_text("11.15")
    assert f"at least **{head['min_V']} V** at DP40.17 and at DP40.1" in text and f"**{head['load_A']} A**" in text and f"more than {reserve:.0f} mV" in text


def test_only_moved_rows_of_section_4_do_not_pass():
    """Proof of R5.04."""
    text = TABLES[TABLES.index("## 4. Clocks"):TABLES.index("## 5. SoC temperature")]
    rows = [line.strip("| ").split(" | ") for line in text.splitlines() if line.startswith("| ") and not line.startswith("| Check")]
    assert len(rows) == 17
    assert {r[0].strip("* ") for r in rows if not r[-1].startswith("PASS")} == {"24 MHz load", "26 MHz load", "26 MHz tolerance, after a year"}


def test_the_voltage_limits_of_the_pmic_step_are_those_of_the_first_article_rule():
    dcdc3 = (ROOT / "docs/fab/electrical/DCDC3.md").read_text()
    assert "Stop if TP6 exceeds 1.45 V" in dcdc3 and "**Stop:** TP6 over **1.45 V**" in step_text("11.2")


def test_temperature_items_wait_for_the_final_copper():
    for item in ("R7.01", "R7.04"):
        assert re.search(rf"^- \[[ ~]\] {re.escape(item)}.*\n  - Proof:.*\*\*waiting for the layout\*\*", CHECKLIST, re.M), item
    assert "### 5d. To do on the final copper" in TABLES


def test_readme_lists_what_is_calculated_over_a_limit():
    heat = README[README.index("### Heat"):README.index("## J1, 24-contact")]
    assert "calculated, not measured" in heat and "not merged" not in heat
    for text in ("1008 MHz", "70 °C", "105 °C", "3.9 µs", "96 to 113 °C", "111 °C", "148 / 163 °C", "128 / 143 °C", "3.68 W", "2.89 W"):
        assert text in heat, text
    # the same numbers in TABLES.md section 5, which test_thermal_6l.py holds to the model
    for text in ("96 to 113 C", "88 / 111 C", "101 / 148 C", "116 / 163 C", "91 / 128 C", "106 / 143 C", "3.68 and 2.89 W", "105 and 120 C"):
        assert text in TABLES, text


def test_readme_says_that_a_case_is_no_target():
    row, = [line for line in README.splitlines() if line.startswith("| Fit in a Raspberry Pi Zero case")]
    assert "Not a target" in row and "5.10 mm" in row and "2.7 mm" in row


def test_the_warnings_about_header_power_and_j1_stay():
    for text in (README, BRINGUP):
        assert "**The board can NOT be powered through the 40-pin header.**" in text
        assert re.search(r"not compatible with the Orange Pi Zero 2W(\*\*)?, although the connector looks alike", text)
    assert re.search(r"^- \[ \] R6\.15 .*\"NOT ORANGE PI\" at J1", CHECKLIST, re.M)


def test_the_waivers_point_to_steps_that_exist():
    for step in set(re.findall(r"BRINGUP\.md section (11\.\d+)", WAIVERS)):
        assert heading(step), step
    assert "BRINGUP.md section 11.1)" in WAIVERS or "BRINGUP.md section 11.1 " in WAIVERS


def test_the_questions_for_the_owner_are_open_and_link_to_a_step():
    text = TABLES[TABLES.index("**Asked of the owner: move to R9?**"):TABLES.index("### Waivers")]
    for step in ("11.2", "11.11", "11.13"):
        assert f"BRINGUP.md {step}](../../../firmware/BRINGUP.md#{anchor(step)})" in text
    assert f"BRINGUP.md 11.12](../../../firmware/BRINGUP.md#{anchor('11.12')})" in TABLES
    assert not re.search(r"R9\.\d+ .*11\.1[23]\]", CHECKLIST)


def test_the_step_for_vref_has_the_limits_of_the_data_sheet_and_the_drafts_point_to_it():
    text, drafts = step_text("11.14"), (ROOT / "docs/fab/COMMON_ROWS.md").read_text()
    assert all(n in text for n in ("0.490 to 0.510", "1.0 %", "13.5 mV", "0 errors", "K4B4G1646E", "Table 7", "TP6", "CD14", "CD15", "solder-in", "power-rail probe"))
    stop = re.search(r"^- \*\*Stop:\*\* (.*)$", text, re.M)[1]
    assert all(w in stop for w in ("outside 0.490 to 0.510", "memory error", "noise over the limit"))
    assert text.count("10 minutes") >= 2 and "at the same time" in text         # the floor is held as long as the noise, VREF and TP6 are read together
    assert f"BRINGUP.md 11.14](../../firmware/BRINGUP.md#{anchor('11.14')})" in drafts
