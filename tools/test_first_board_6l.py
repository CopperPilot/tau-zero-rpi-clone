"""Owner decisions of 28, 29 and 30 Dec: a row of TABLES.md section 8 may move behind the order only with a BRINGUP.md step that has a limit."""
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLES, BRINGUP, CHECKLIST, README, WAIVERS = ((ROOT / p).read_text() for p in (
    "docs/fab/electrical/TABLES.md", "firmware/BRINGUP.md", "docs/rescope/CHECKLIST.md", "README.md", "docs/WAIVERS.md"))
# docs/BRIEF.md, owner decision 4 of 28 Dec, 6 of 29 Dec, "Added later on 29 Dec", 1 and 2 of 30 Dec, and Q7 of the second set: these rows and no other
MOVED = {"2": "11.2", "3": "11.3", "6a": "11.4", "8": "11.5", "8a": "11.6", "9": "11.7", "11": "11.8", "12": "11.9", "15": "11.10", "16": "11.11",
         "19": "11.2", "20": "11.11", "21": "11.13", "22": "11.18", "23": "11.19", "24": "11.24", "25": "11.26"}
ACCEPTED = {"6": "2.8 V", "13": "not required", "18": "README"}      # decisions 3, 4 and 5 of 29 Dec
STEPS = {**MOVED, "U8 spikes": "11.1", "DDR_VREF": "11.14", "3.3 V at the header": "11.15", "SDIO pull-ups": "11.16", "poweroff": "11.17",
         "+3V3 rise": "11.20", "LPO jitter": "11.21", "USB": "11.22", "ripple": "11.23", "HDMI": "11.25", "Wi-Fi": "11.27", "header": "11.28", "SD clock": "11.29", "live cable": "11.30", "AVCC": "11.31",
         "SD file": "11.32", "Wi-Fi transfer": "11.33", "noise of U2 at the Wi-Fi antenna line": "11.34", "+5V1 overshoot": "11.35"}
MARK = "**R9, first board**"
NUMBER = r"\d+(\.\d+)? ?(V|mV|A|ppm|C|dB|ms|kOhm|errors|plug-ins|dBm|Mbit/s|mm)\b|\d ?%"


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
    assert ("these three move to R9 and don't block R1–R8, if each has a BRINGUP.md step with a pass or stop limit: - VCC_IO and VCC_PLL start timing "
            "- PMIC and U3 efficiency at full load - PMIC restart after an undervoltage") in brief
    assert "VCC_IO" in rows["19"] and "VCC_PLL" in rows["19"] and "PMIC and U3" in rows["20"] and "undervoltage" in rows["21"]
    assert "LW1: " + MARK in rows["11"]
    for words in ('"DDR3L start" (TABLES.md section 2a) moves to R9', '"AVCC off while the PMIC is off" (section 2a) moves to R9', "I accept that a bad result could cost one board"):
        assert words in brief
    assert "AVCC off" in rows["23"] and "DDR3L start" in rows["24"] and "accepted by the owner, not proven (30 Dec, second set, point A, Q7)" in rows["25"]
    assert "antenna layout (section 6) must pass before the order" in rows["12"]


@pytest.mark.parametrize("row,step", MOVED.items())
def test_a_moved_row_links_to_its_step(row, step):
    link = f"BRINGUP.md {step}](../../../firmware/BRINGUP.md#{anchor(step)})"
    assert link in rows_of_section_8()[row] and f"TABLES section 8 row {row}." in step_text(step)


# 11.12, for C54, is a step that no R9 item names yet
@pytest.mark.parametrize("step", [*STEPS.values(), "11.12"])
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
    assert len(rows) == 18
    assert {r[0].strip("* ") for r in rows if not r[-1].startswith("PASS")} == {"24 MHz load", "26 MHz load", "26 MHz tolerance, after a year"}


def test_the_voltage_limits_of_the_pmic_step_are_those_of_the_first_article_rule():
    dcdc3 = (ROOT / "docs/fab/electrical/DCDC3.md").read_text()
    assert "Stop if TP6 exceeds 1.45 V" in dcdc3 and "**Stop:** TP6 over **1.45 V**" in step_text("11.2")


def test_temperature_items_wait_for_the_second_reader():
    for item in ("R7.01", "R7.04"):
        assert re.search(rf"^- \[[ ~]\] {re.escape(item)}.*\n  - Proof:.*\*\*calculated on the release board, to be read by a second person\*\*", CHECKLIST, re.M), item
    assert "### 5d. To do on the final copper" in TABLES


def test_readme_lists_what_is_calculated_over_a_limit():
    heat = README[README.index("### Heat"):README.index("## J1, 24-contact")]
    assert "calculated, not measured" in heat and "not merged" not in heat
    for text in ("1008 MHz", "70 °C", "105 °C", "3.9 µs", "96 to 113 °C", "111 °C", "148 / 163 °C", "128 / 143 °C", "or 110 °C", "or 125 °C", "or 162 / 177 °C", "or 106 °C", "or 142 / 157 °C", "3.68 W", "2.89 W"):
        assert text in heat, text
    # the same numbers in TABLES.md section 5, which test_thermal_6l.py holds to the model
    for text in ("96 to 113 C", "88 / 111 C", "101 / 148 C", "116 / 163 C", "91 / 128 C", "106 / 143 C", "81 / 110 C", "96 / 125 C", "109 / 162 C", "124 / 177 C", "85 / 106 C", "98 / 142 C", "113 / 157 C", "3.68 and 2.89 W", "105 and 120 C"):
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


def test_the_rows_that_the_owner_accepted_say_so_and_stand_in_the_readme():
    rows = rows_of_section_8()
    assert {n for n, line in rows.items() if "Accepted by the owner, 29 Dec" in line} == set(ACCEPTED)
    assert all(text in rows[n] for n, text in ACCEPTED.items())
    known = README[README.index("### Known limits of USB"):README.index("### Heat")]
    assert len(re.findall(r"^- \*\*.*You may notice", known, re.M)) == 5          # three of 29 Dec, two of 1 Jan, point G
    for start, figure in (("- **A cable that already has power must not go into TYPEC2**", "11.5 V from a 5.0 V supply, 11.8 V from 5.25 V and 12.1 V from 5.5 V"), ("- **A static discharge into the supply contact of TYPEC2", "22 to 23.5 V there, and 33 to 35 V")):
        line, = [x for x in known.splitlines() if x.startswith(start)]
        assert figure in line and "U4 takes 6 V" in line and "PASS" not in line
        assert ("the owner accepted 17 to 23 V, the higher figures are with him" if "discharge" in start else "Accepted by the owner, not proven.") in line
    for text in ("up to 0.15 ms", "The owner accepted 30 µs, he has not decided on the longer time", "plug the device into the adapter first", "picture drops out", "5.6 W", "2.9 W", "drop out or do not start", "Linux gives no reason"):
        assert text in known, text


def test_nothing_waits_for_the_owner_and_the_step_for_c54_is_linked():
    for text in (TABLES, CHECKLIST, (ROOT / "docs/fab/electrical/STARTUP.md").read_text(), WAIVERS):
        assert not re.search(r"question (for|to) the owner:?\*\*|open for the owner|move (it )?to R9\?", text, re.I)
    assert f"BRINGUP.md 11.12](../../../firmware/BRINGUP.md#{anchor('11.12')})" in TABLES


def test_what_the_owner_did_not_name_stays_open():
    """The owner's answers close only the points named (docs/BRIEF.md, end)."""
    for item, words in {"R4.04": "second reading", "R4.05": "final copper", "R4.10": "the dip of row 6 (up to 0.15 ms, accepted were 30 us)"}.items():
        line = re.search(rf"^- \[ \] {re.escape(item)} .*\n  - Proof: .*$", CHECKLIST, re.M)[0]
        assert words in line and re.search(r"\*\*(waiting for the layout|missing[^*]*)\*\*", line), item


def test_r4_06_stays_open_while_a_row_of_section_3_is_not_settled():
    section = TABLES[TABLES.index("\n## 3."):TABLES.index("\n## 4.")]
    rows = [line.strip("| ").split(" | ") for line in section.splitlines() if line.startswith("| ")][1:]
    assert len(rows) == 28
    assert "over the limit: a fault, and forbidden" in next(r[-1] for r in rows if r[0].startswith("U6 IN, slew at unplug")) and "Do not short VBUS to GND at TYPEC1" in BRINGUP
    assert "**Do not short the USB-C plug or cable at TYPEC1 while it has power.**" in README and "Plug the cable into the board first, then switch the supply on" in README
    assert re.search(r"^- \[ \] R4\.06 ", CHECKLIST, re.M), "accepted without a proof is not a tick"
    assert "accepted by the owner, not proven (30 Dec, second set, point A, Q11)" in re.search(r"^- \[ \] R4\.06 .*\n.*$", CHECKLIST, re.M)[0]
    left = {row[0].strip("*"): row[-1] for row in rows if not row[-1].startswith("PASS")}
    assert left.pop("Coming back after that cut-off").startswith("**To be asked of the owner**")
    assert set(left) == {"U6 IN, slew when a live cable is plugged in", "U6 IN, slew at unplug and in a short", "Over-current report to the software", "Resistance VBUS to GND, TYPEC2 off", "5 V fed into J1 or the header", "ESD strike on USB1_VBUS, seen by U4", "Live cable pushed into TYPEC2, seen by U4", "USB0/1 data ESD"}
    # Single clamps since h15g: no pin 5, so rows 25 and 26 settle nothing any more, and they stay readable
    assert not re.search(r"^\| 2[56] ACCEPTED", waivers := (ROOT / "docs/WAIVERS.md").read_text(), re.M) and len(re.findall(r"^\| 2[56] NO LONGER APPLIES", waivers, re.M)) == 2
    # It rests on two assumed values, so it reads as no pass, whatever h15g's own run gives
    usb = next(" | ".join(r) for r in rows if r[0] == "USB0/1 data ESD")
    assert left["USB0/1 data ESD"].startswith("**Calculated with assumed values, not proven.**")
    for words in ("SoC 10 pF", "open contact 0.5 pF", "at 1.0 pF it does not hold", "worst of three edge shapes", "+10 % line capacitance", "until the line next goes low", "not from this part's sheet", "never on a supply", "5.25 V"):
        assert words in usb, words
    # The clamp on VBUS does not bring the strike under the 6 V of U4. It must not read as a pass
    assert all("Over the 6 V maximum of U4, as it was before" in left[f"{case}, seen by U4"] for case in ("ESD strike on USB1_VBUS", "Live cable pushed into TYPEC2"))
    assert "accepted by the owner" in left["Over-current report to the software"] and "Forbidden" in left["5 V fed into J1 or the header"]
    assert "R9, first board" in rows_of_section_8()["6a"]


def test_both_guides_keep_a_charger_away_from_typec2():
    """Over U4's 6 V by estimate, and only the user can prevent it. The warning closes nothing: the row of TABLES stays open."""
    for text in (README, BRINGUP):
        line, = [x for x in text.splitlines() if x.startswith("**") and "Never" in x and "into TYPEC2.**" in x or x.startswith("**Never connect") and "to TYPEC2.**" in x]
        assert all(word in line for word in ("charger", "cable that already has power", "PC", "ower goes only into TYPEC1", "no power for devices", "6 V at most", "fails shorted", "HDMI, J1 and the"))


def test_pwron_is_never_strapped_to_ground():
    """Over 6 s low switches the AXP313A off, and it stays off (REG1BH default 06H)."""
    assert not re.search(r"add a strap", BRINGUP + TABLES + README, re.I)
    row, = [line for line in BRINGUP.splitlines() if line.startswith("| CR-6 ")]
    assert "No strap to GND" in row and "over 6 s" in row and "Never tie PWRON to GND for good" in BRINGUP


def test_automatic_power_on_waits_for_the_first_board_and_is_not_a_pass():
    """Owner decision, end of docs/BRIEF.md: R9, 20 of 20, no strap, no circuit. Only this point closes."""
    brief = " ".join((ROOT / "docs/BRIEF.md").read_text().split())
    assert "20 of 20 plug-ins must start the board, without touching TP13" in brief and "This closes only the automatic power-on point" in brief
    row, = [r for r in rows_of_2a() if r[0] == "Automatic power-on at plug-in"]
    assert row[-1].startswith("**R9, first board**") and "**not proven**" in row[-1] and "PASS" not in row[-1]
    assert re.search(r"^- \[ \] R9\.19 .*20 of 20 plug-ins start the board, without touching TP13", CHECKLIST, re.M)
    text = step_text("11.18")
    assert all(w in text for w in ("**20 of 20**", "**1 s and let go**", "Never hold it for 6 s or more", "never fit a permanent strap", "**After a fail:**"))
    start, = [line for line in README.splitlines() if line.startswith("**Starting:**")]
    assert all(w in start for w in ("not yet tested", "TP13 to a GND pad for about 1 second", "Never hold it for 6 seconds or more", "never connect TP13 to GND permanently"))
    dcdc3 = (ROOT / "docs/fab/electrical/DCDC3.md").read_text()
    assert "TPS3808" not in dcdc3 and "not needed" in dcdc3
    for item in ("R4.08", "R4.10"):
        line = re.search(rf"^- \[ \] {re.escape(item)} .*\n  - Proof: .*$", CHECKLIST, re.M)[0]
        assert "RESET of the SoC against +1V35" in line and "30 Dec" in line, item


def rows_of_2a():
    section = TABLES[TABLES.index("### 2a."):TABLES.index("**Automatic power-on, the evidence.**")]
    return [line.strip("| ").split(" | ") for line in section.splitlines() if line.startswith("| ")][1:]


def test_no_row_of_2a_passes_on_a_precedent_and_open_rows_name_their_step():
    """Mark P supports a decision and does not pass a row (legend)."""
    rows = rows_of_2a()
    assert "One exception" not in TABLES and len(rows) == 18
    for name, *_, basis, result in rows:
        assert not (basis == "P" and "PASS" in result), name
        if "OPEN" in result:
            number, = set(re.findall(r"\bR9\.\d+", result)) - {"R9.15"}
            assert re.search(r"BRINGUP\.md (11\.\d+|step 6b)", result) and re.search(rf"^- \[ \] {re.escape(number)} ", CHECKLIST, re.M), name
    assert not [name for name, *_, result in rows if "no owner decision names it" in result]
    moved = {name: result for name, *_, result in rows if result.startswith("**R9, first board**")}
    assert set(moved) == {"Automatic power-on at plug-in", "AVCC off while the PMIC is off", "DDR3L start: supply, RESET, CKE", "RESET of the SoC against +1V35"}
    assert all("**not proven**" in result and "PASS" not in result for result in moved.values())


def test_the_two_steps_of_30_dec_have_the_limits_the_owner_asked_for():
    avcc, start = step_text("11.19"), step_text("11.24")
    assert "AVCC (C57.1) at most **100 mV**" in avcc and "+1V8 (TP5) at most **400 mV**" in avcc and "100 mV on AVCC is our own choice" in avcc
    for words in ("at most **200 ms**", "**0 errors**", "**Rise over 200 ms, memory test with 0 errors:**", "Order no more boards", "**000200eb**", "`0003-sunxi-h616-ddr3-cke-wait.patch`"):
        assert words in start, words
    assert (ROOT / "firmware/u-boot/patches/0003-sunxi-h616-ddr3-cke-wait.patch").is_file() and "fab/ca-dri" not in start      # merged on 30 Dec
    row, = [line for line in BRINGUP.splitlines() if line.startswith("| 6b |")]
    assert "+1V8 at most 400 mV, AVCC at most 100 mV" in row


def test_the_readme_has_the_three_rules_for_the_thin_board():
    """Owner decision 3 of 30 Dec."""
    thin = README[README.index("### The board is thin"):README.index("### The two USB-C connectors")]
    for words in ("Support the header when you fit a HAT", "When you pull a HAT off, hold the board down at the header", "Do not bend a plugged-in USB-C cable sideways", "16 mm long and 6 mm wide"):
        assert words in thin, words


def test_the_ddr3l_row_has_the_numbers_of_critical_json():
    row, = [r for r in rows_of_2a() if r[0].startswith("DDR3L start")]
    steps = {s["id"]: s for s in json.loads((ROOT / "rea/critical.json").read_text())["startup"]["relations"] if s["id"].startswith("ddr3-")}
    assert len(steps) == 6
    for words in (f"at most {steps['ddr3-ramp']['max_ns'] // 10**6} ms", f"low at least {steps['ddr3-reset-low']['min_ns'] // 1000} us", f"CKE low {steps['ddr3-cke-low']['min_ns']} ns before",
                  f"{steps['ddr3-cke-active']['min_ns'] // 1000} us after", f"clock stable {steps['ddr3-clock']['min_ns']} ns", f"tXPR {steps['ddr3-txpr']['min_ns']} ns"):
        assert words in row[2], words


def test_the_user_pulls_the_plug_before_plugging_into_j1():
    line, = [x for x in README.splitlines() if x.startswith("**Never plug a cable, a HAT")]
    assert "pull the power plug" in line and "`poweroff` alone is not enough" in line and "Switch the board off first" not in README + BRINGUP

def test_the_limits_for_vcc_io_are_marked_as_our_own():
    text = step_text("11.2")
    assert "**Our own choice, not Allwinner's:**" in text and "not that 64 ms are harmless" in text and "**20 of 20**" in text and "Record only" not in text


def test_the_efficiency_limits_are_those_of_the_calculations():
    text, startup = step_text("11.11"), (ROOT / "docs/fab/electrical/STARTUP.md").read_text()
    assert "**77 %**" in text and "It holds down to 77 % for the board as a whole; at 76 % U6 limits" in startup      # test_startup_6l.py holds the 77 %
    assert "**86 %**" in text and "**0.74 A**" in text and "PASS if the efficiency is at least 86 %" in TABLES and "0.7356 A" in TABLES


def test_the_step_for_vref_has_the_limits_of_the_data_sheet_and_the_drafts_point_to_it():
    text, drafts = step_text("11.14"), (ROOT / "docs/fab/COMMON_ROWS.md").read_text()
    assert all(n in text for n in ("0.490 to 0.510", "1.0 %", "13.5 mV", "0 errors", "K4B4G1646E", "Table 7", "TP6", "CD14", "CD15", "solder-in", "power-rail probe"))
    stop = re.search(r"^- \*\*Stop:\*\* (.*)$", text, re.M)[1]
    assert all(w in stop for w in ("outside 0.490 to 0.510", "memory error", "noise over the limit"))
    assert text.count("10 minutes") >= 2 and "at the same time" in text         # the floor is held as long as the noise, VREF and TP6 are read together
    assert f"BRINGUP.md 11.14](../../firmware/BRINGUP.md#{anchor('11.14')})" in drafts


def test_the_sum_of_the_200_ms_is_right():
    text = TABLES[TABLES.index("**DDR3L start: the 200 ms.**"):TABLES.index("### 2b.")]
    parts = [[float(n) for n in re.findall(r"[\d.]+", row.split("|")[2])] for row in text.splitlines() if row.startswith("| ") and "Part of the time" not in row and "Sum" not in row]
    assert len(parts) == 4
    low, high = sum(p[0] for p in parts), sum(p[-1] for p in parts)
    assert (round(low, -1), round(high, -1)) == (120, 210)
    assert (round(low - 100 + 153, -1), round(high - 100 + 153, -1)) == (170, 260) and "170 to 260 ms" in text
    assert round(40960 * 8 / 25e6 / 4 * 1e3) == 3 and round(40960 * 8 / 400e3 * 1e3, -1) == 820


def test_r56_and_the_room_it_leaves():
    """EN of U10: 0.4 V at most (TLV767 p6), pull-up 0.4 uA typical, R56 at 1 % and 200 ppm/K over 125 K."""
    part, = [x for x in (ROOT / "hardware/power_pmic.kicad_sch").read_text().splitlines() if '"Reference" "R56"' in x]
    assert '"Value" "10k"' in part and '"LCSC" "C106225"' in part
    room = .4 / (10e3 * 1.01 * 1.025) * 1e6 - .4
    assert round(room) == 38 and "about 38 uA from a display is enough" in TABLES
    row, = [r for r in rows_of_2a() if r[0] == "AVCC off while the PMIC is off"]
    assert "R56 10k" in row[1] and "38 uA" in row[3] and "**not proven**" in row[-1]


# docs/BRIEF.md, "Owner decisions, 30 Dec, second set"
SECOND = {"Q1": ("R9.21", "11.20"), "Q2": ("R9.22", "11.21"), "Q3": ("R9.23", "11.22"), "Q4": ("R9.26", "11.25"), "Q5": ("R9.32", "11.31"), "Q6": ("R9.28", "11.27"), "Q7": ("R9.27", "11.26"),
          "Q8": ("R9.29", "11.28"), "Q11": ("R9.31", "11.30"), "Q12": ("R9.33", "section 5"), "Q14": ("R9.34", "section 5")}
POINT = {"Q8": "B", "Q12": "D"}


def second_set():
    text = TABLES[TABLES.index("### Second set of 30 Dec"):TABLES.index("### Waivers")]
    return text, {line.split("|")[1].strip(): line for line in text.splitlines() if re.match(r"\| Q\d+[ab]? \|", line)}


@pytest.mark.parametrize("question,where", SECOND.items())
def test_a_point_of_the_second_set_has_a_row_a_step_and_a_limit(question, where):
    number, step = where
    row, words = second_set()[1][question], f"accepted by the owner, not proven (30 Dec, second set, point {POINT.get(question, 'A')}, {question})"
    assert number in row and f"BRINGUP.md {step}](" in row and "PASS" not in row
    item, = re.findall(rf"^- \[ \] {re.escape(number)} \(H\) .*\n  - Proof: .*$", CHECKLIST, re.M)
    assert words in item and f"BRINGUP.md {step}](" in item and re.search(NUMBER, item) and not re.search(r"\bpass(ed|es)?\b", item, re.I)
    if step != "section 5":
        assert "A" + words[1:] in step_text(step)


def test_the_second_set_closes_only_its_points():
    text, rows = second_set()
    assert set(rows) == {*SECOND, "Q9a", "Q9b"}
    for name in ("question 5b", "13 (SD card", "15 (TF1", "16 (parts", "(row 30)", "Wi-Fi loss while HDMI runs at 720p60", "SD D0, SD D1 and SDIO D2 (B36 to B41)"):
        assert name in text[text.index("**Not in this set, answered on 1 Jan 2027:**"):], name
    # Not in any question to the owner, so still open
    still = TABLES[TABLES.index("**Still open before the order**"):TABLES.index("### ", TABLES.index("**Still open before the order**"))]
    for name in ("up to 2.5 V for up to 0.15 ms, accepted were 2.8 V and 30 us", "owner_bounds.py", "the condition for USB0 and USB1", "accepted were 17 to 23 V"):
        assert name in still, name
    lines = TABLES[TABLES.index("## 9. Signal"):].splitlines()
    supply, = [x for x in lines if x.startswith("| **Supply at the SoC and memory**")]
    assert "**OPEN**: VCC_IO, R9.24" in supply and "**AVCC only:** accepted by the owner, not proven" in supply
    card, = [x for x in lines if x.startswith("| **SD card, peak voltage")]
    assert "**OPEN" in card and "not counted as accepted here" in card


# docs/BRIEF.md, "Owner decisions, 1 Jan": point, place in the checklist, step, and the words of its bound
JAN = {"A, Q1": ("R9.24", "11.23", "none named"), "A, Q3": ("R9.35", "11.32", "none named"), "A, Q4": ("R9.35", "11.32", "ten slots per line, longest 0.43 mm, all gaps 4.94 and 5.17 mm"), "A, Q5": ("R9.36", "11.16", "6.37 mm in all, longest 1.87 mm, peak 0.30 V and up to 0.61 V"),
       "A, Q9": ("R9.33", "section 5", "that of Q2"), "B, Q2": ("R9.33", "section 5", "50 of 55 vias over 0.635 mm, the farthest 2.27 mm; time left at least 133 ps (write), 92 ps (read), 603 ps (commands)"),
       "E, Q8": ("R9.28", "11.27", "a stated limit"), "F": ("R9.23", "11.22", "at most 800 ps outside 70 to 110 Ohm with 10 pF in the SoC, 0.5 pF at an open contact and the worst of three pulse shapes, and the signal margin positive")}


def set_of_january():
    text = TABLES[TABLES.index("### Set of 1 Jan 2027"):TABLES.index("Facts behind the three accepted rows of 29 Dec")]
    return text, {line.split("|")[1].strip(): line for line in text.splitlines() if re.match(r"\| [A-G](, Q\d)? \|", line)}


def test_the_set_of_january_is_whole_and_never_a_pass():
    text, rows = set_of_january()
    assert set(rows) == {*JAN, "C, Q6", "D, Q7", "G"} and "PASS" not in text
    assert "**None of these points is a pass.**" in text and "**No more boards are ordered until the tests of A and F have passed.**" in text and "A bad result could cost the whole first batch" in text
    assert "JLCPCB confirms it in writing" in rows["D, Q7"] and "Do not confirm automatically" in rows["C, Q6"] and "17 to 23 V" in rows["G"] and "With the owner, not covered." in rows["G"]


@pytest.mark.parametrize("point", JAN)
def test_a_point_of_january_has_a_bound_a_step_a_stop_and_a_way_out(point):
    number, step, bound = JAN[point]
    row = set_of_january()[1][point]
    assert number in row and bound in row and f"firmware/BRINGUP.md#" in row and (step in row or step == "section 5" and "[BRINGUP.md section 5](" in row)
    item = re.search(rf"^- \[ \] {re.escape(number)} \(H\) .*\n  - Proof: .*$", CHECKLIST, re.M)[0]
    if point != "E, Q8":
        assert "accepted by the owner, not proven (1 Jan, point" in item and not re.search(r"\bpass(ed|es)?\b", item, re.I)
    text = BRINGUP[BRINGUP.index("## 5. DRAM test"):BRINGUP.index("## 6. Wi-Fi")] if step == "section 5" else step_text(step)
    assert "not proven (1 Jan, point" in text and "**Stop" in text and re.search(r"no order of more boards", text, re.I)
    intro = BRINGUP[BRINGUP.index("## 11. First-board"):BRINGUP.index("### 11.1 ")]
    if point != "E, Q8":
        assert "No more boards are ordered until the steps of the points accepted on 1 Jan have passed" in intro and step in intro


def test_the_radio_gets_larger_resistors_before_it_is_switched_off():
    text = step_text("11.16")
    assert "larger series resistors first, Wi-Fi off only if that does not help" in text and "**First the larger resistor below, Wi-Fi stays off only if that does not help.**" in text
    assert "switch Wi-Fi off. A lower" not in text


def test_the_order_steps_carry_the_decisions_of_january():
    order = README[README.index("### For the order"):README.index("## Power")]
    assert [x for x in re.findall(r"^(\d)\. ", order, re.M)] == list("123456")
    for text in ("**Confirm Parts Placement: Yes**", '**Choose "Do not confirm automatically" too**', "its contacts towards the middle of the board, its opening at the board edge.", "text A", "text B", "confirmed in writing",
                 "Rails on delivery: JLCPCB removes them", "carries a risk of board damage, especially for mouse-bite panels", "limited to a refund of the PCBA cost"):
        assert text in order, text
    assert "**Use 1080p60, or a Wi-Fi channel outside 7 to 10.**" in README


ASKED = {"Row 6": "11.35", "TYPEC2 strike": None, "VCC_IO and +3V3": "11.23", "Antenna": "11.9", "Peaks, SD card": "11.29", "Peaks, radio bus": "11.16", "Noise of U2 at the Wi-Fi antenna line": "11.34",
         "No protection parts at the 40-pin header and J1": None, "U6 stays off after a voltage spike": None}


# The questions that have not gone out yet. Once they have, this is empty and the rows read "asked, not answered"
TO_ASK = {"Row 6", "No protection parts at the 40-pin header and J1", "U6 stays off after a voltage spike"}


def test_what_lies_with_the_owner_has_a_row_and_is_not_accepted():
    """One table, so that his answer changes one place. Nothing in it may read as accepted or passed."""
    text = TABLES[TABLES.index("### With the owner since 1 Jan 2027"):TABLES.index("Facts behind the three accepted rows of 29 Dec")]
    rows = {line.split("|")[1].strip(): [c.strip() for c in line.strip("| ").split(" | ")] for line in text.splitlines() if line.startswith("| ") and not line.startswith("| What")}
    assert set(rows) == set(ASKED)
    for name, step in ASKED.items():
        assert rows[name][-1] == ("**to be asked**" if name in TO_ASK else "**asked, not answered**") and "PASS" not in " ".join(rows[name]), name
        assert step is None or f"BRINGUP.md {step}](../../../firmware/BRINGUP.md#{anchor(step)})" in " ".join(rows[name]), name


def test_the_overshoot_reads_as_over_the_limit_wherever_it_stands():
    """Worst case 5.9 to 6.1 V against 6.0 V. An earlier text said 0.1 V under the limit."""
    owner = (ROOT / "docs/fab/FOR-OWNER-BEFORE-ORDER.md").read_text()
    for text in (TABLES, BRINGUP, CHECKLIST, README, owner):
        assert "5.9 to 6.1 V" in text and "0.1 V under the limit" not in text and "about 5.9 V" not in text
    assert "**about 5.9 to 6.1 V is expected in the worst case: 6.0 V can be passed.**" in TABLES and "We cannot show that it stays under 6.0 V" in owner and "can break" in owner
    assert "The other way round can damage the board" in README
    step = step_text("11.35")
    assert "**By the calculation this step is expected to stop:**" in step and "at most **5.3 V**" in step and "over **5.5 V** once" in step


def test_what_the_review_of_the_schematic_found_is_said_to_the_user_and_the_owner():
    """review.design on h15g_d5, 1 Jan 2027. The figures of U6 follow from its thresholds and R47, R48 with 1 %."""
    ratio = lambda a, b: 1 + 374 * a / (100 * b)  # noqa: E731
    low, high = f"{1.076 * ratio(.99, 1.01):.2f}", f"{1.116 * ratio(1.01, .99):.2f}"
    off = f"{1.183 * ratio(.99, 1.01):.2f} to {1.223 * ratio(1.01, .99):.2f} V"
    assert (low, high, off) == ("5.02", "5.37", "5.52 to 5.89 V")
    owner = (ROOT / "docs/fab/FOR-OWNER-BEFORE-ORDER.md").read_text()
    assert off in TABLES and off in BRINGUP and f"{low} to {high} V" in BRINGUP and f"under {low} V" in owner
    assert "can stay off, although the supply is good again" in README and "have no protection against static discharge" in README
    assert "No protection parts at the 40-pin header and at contacts 15 to 17 of J1" in owner
    red = CHECKLIST[CHECKLIST.index("### `review.design`, red"):CHECKLIST.index("- **The seven `[checklist]` rows")]
    assert "**Wrong.** AP6212 sheet, PDF p17" in red and red.count("**to be asked of the owner**") == 2 and "accepted" not in red


def test_the_rows_that_only_the_order_or_the_owner_can_close_are_named_red():
    text = CHECKLIST[CHECKLIST.index("## Red, accepted by the owner"):CHECKLIST.index("## Files of old boards")]
    titles = {i["id"]: i["title"] for i in json.loads((ROOT / "rea/checklist.json").read_text())}
    for number in ("08.07", "09.01", "09.02", "09.03", "09.04", "09.05", "09.06"):
        row, = re.findall(rf"^\| `\[checklist\] {re.escape(number)}` .*$", text, re.M)
        assert titles[number] in row and ("**owner's approval**, red" if number == "08.07" else "**only after the order**, red") in row


@pytest.mark.parametrize("number, step, bus", [("R9.35", "11.32", "mmc0"), ("R9.36", "11.33", "mmc1")])
def test_a_line_beside_a_broken_plane_has_a_transfer_test_with_a_way_out(number, step, bus):
    text, item = step_text(step), re.search(rf"^- \[ \] {re.escape(number)} \(H\) .*\n  - Proof: .*$", CHECKLIST, re.M)[0]
    assert f"BRINGUP.md {step}](../../firmware/BRINGUP.md#{anchor(step)})" in item and "accepted by the owner, not proven (1 Jan, point A, Q3 and Q" in item
    assert "question to the owner" not in item + text and "Accepted by the owner, not proven (1 Jan, point A, Q3 and Q" in text
    assert "A board is not good before this step has passed." in text and "Not proven on ours, the drafts are not in force" in text and "**0 errors**" in text and "sha256sum" in text
    assert f"/sys/kernel/debug/{bus}/err_stats` stays at 0" in text      # sunxi-mmc never counts there
    assert "25 MHz" in text and f"`max-frequency` in `&{bus}` of `firmware/u-boot/dts/sun50i-h616-tau-zero.dts`" in text and "firmware/boot/boot.cmd" in text
    assert re.search(rf"&{bus} \{{[^}}]*max-frequency = <40000000>;", (ROOT / "firmware/u-boot/dts/sun50i-h616-tau-zero.dts").read_text())
    assert (ROOT / "firmware/boot/boot.cmd").is_file()


def test_the_memory_test_stands_for_q12_and_q14():
    text = BRINGUP[BRINGUP.index("## 5. DRAM test"):BRINGUP.index("## 6. Wi-Fi")]
    assert "**Pass, checklist R9.33 and R9.34:** **0 errors** in all four runs, two boards, each cold and warm" in text and "**Stop:** one error in any run" in text
    ball = re.search(r"^- \[ \] R9\.34 .*\n.*$", CHECKLIST, re.M)[0]
    assert "0.350 mm" in ball and "memory test of R9.33" in ball


def test_the_settings_for_the_memory_margins_are_the_shipped_ones():
    fixed = TABLES[TABLES.index("**Fixed on 30 Dec: what the memory margins are judged at.**"):TABLES.index("**The DRAM row and the reference board.**")]
    config = (ROOT / "firmware/u-boot/configs/tau-zero_defconfig").read_text()
    value = lambda name: re.search(rf"^CONFIG_DRAM_{name}=(\S+)$", config, re.M)[1]
    assert f"{value('CLK')} MHz, CL8, CWL6" in fixed and "CONFIG_SUNXI_DRAM_H616_DDR3_CL8=y" in config
    for name in ("DX_DRI", "CA_DRI", "DX_ODT"):
        assert f"`{name}` | {value('SUNXI_' + name)} |" in fixed, name
    assert f"| {value('SUNXI_TPR6')}, {value('SUNXI_TPR10')} |" in fixed
    row, = [x for x in TABLES.splitlines() if x.startswith("| **DRAM at 480 MHz**")]
    for words in ("29 to 40 Ohm", "48 to 75 Ohm", "100 ps"):
        assert words in fixed and words in row, words


def test_the_permanent_limits_stand_in_the_readme():
    text = README[README.index("### Known limits at the start and when the radio restarts"):README.index("### Known limits of USB")]
    assert len(re.findall(r"^- \*\*.*You may notice", text, re.M)) == 3 and "24 MHz" in text and "at least 10 ms" in text
    assert "- **Wi-Fi and Bluetooth are started in the right order only by our own image" in text        # the third, since the radio's start order is in our image alone


def test_the_order_waits_for_jlcpcb_and_the_text_can_be_sent():
    item = CHECKLIST[CHECKLIST.index("- [ ] R9.01 (H)"):CHECKLIST.index("- [ ] R9.02 (H)")]
    assert "**Condition (owner, 30 Dec, second set, point B):**" in item and "If JLCPCB says no, the owner decides" in item
    text = " ".join(x.strip(" >") for x in item.splitlines() if x.startswith("    > "))
    assert 40 < len(text.split()) <= 90 and not re.search(r"DP40|UW1|AP6212|Tau|H616|R9", text) and "0.14 mm" in text


def test_the_red_list_names_steps_that_exist_and_claims_no_more():
    text = CHECKLIST[CHECKLIST.index("## Red, accepted by the owner"):CHECKLIST.index("## Files of old boards")]
    table = "\n".join(x for x in text.splitlines() if x.startswith("|"))
    steps = {s["id"] for s in json.loads((ROOT / "rea/critical.json").read_text())["startup"]["relations"]}
    assert set(re.findall(r"step `([\w-]+)`", table)) == {"ramp-vbat", "ramp-io", "reset-dram", "oscillator", "radio-restart"} <= steps
    assert "pdn-impedance" not in table and "`pdn-impedance`, is not covered" in text and "PASS" not in text
