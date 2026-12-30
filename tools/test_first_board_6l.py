"""Owner decisions of 28, 29 and 30 Dec: a row of TABLES.md section 8 may move behind the order only with a BRINGUP.md step that has a limit."""
import json
from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parents[1]
TABLES, BRINGUP, CHECKLIST, README, WAIVERS = ((ROOT / p).read_text() for p in (
    "docs/fab/electrical/TABLES.md", "firmware/BRINGUP.md", "docs/rescope/CHECKLIST.md", "README.md", "docs/WAIVERS.md"))
# docs/BRIEF.md, owner decision 4 of 28 Dec, 6 of 29 Dec, "Added later on 29 Dec", and 1 and 2 of 30 Dec: these rows and no other
MOVED = {"2": "11.2", "3": "11.3", "6a": "11.4", "8": "11.5", "8a": "11.6", "9": "11.7", "11": "11.8", "12": "11.9", "15": "11.10", "16": "11.11",
         "19": "11.2", "20": "11.11", "21": "11.13", "22": "11.18", "23": "11.19", "24": "11.24"}
ACCEPTED = {"6": "2.8 V", "13": "not required", "18": "README"}      # decisions 3, 4 and 5 of 29 Dec
STEPS = {**MOVED, "U8 spikes": "11.1", "DDR_VREF": "11.14", "3.3 V at the header": "11.15", "SDIO pull-ups": "11.16", "poweroff": "11.17",
         "+3V3 rise": "11.20", "LPO jitter": "11.21", "USB": "11.22", "ripple": "11.23", "HDMI": "11.25", "RESET at the default": "11.26", "Wi-Fi": "11.27", "header": "11.28", "SD clock": "11.29", "live cable": "11.30"}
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
    assert "AVCC off" in rows["23"] and "DDR3L start" in rows["24"] and "**Open.** Not named by any owner decision" in rows["25"]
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


def test_temperature_items_wait_for_the_final_copper():
    for item in ("R7.01", "R7.04"):
        assert re.search(rf"^- \[[ ~]\] {re.escape(item)}.*\n  - Proof:.*\*\*waiting for the layout\*\*", CHECKLIST, re.M), item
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
    assert len(re.findall(r"^- \*\*.*You may notice", known, re.M)) == 3
    for text in ("up to 30 µs", "plug the device into the adapter first", "picture drops out", "5.6 W", "2.9 W", "drop out or do not start", "Linux gives no reason"):
        assert text in known, text


def test_nothing_waits_for_the_owner_and_the_step_for_c54_is_linked():
    for text in (TABLES, CHECKLIST, (ROOT / "docs/fab/electrical/STARTUP.md").read_text(), WAIVERS):
        assert not re.search(r"question (for|to) the owner:?\*\*|open for the owner|move (it )?to R9\?", text, re.I)
    assert f"BRINGUP.md 11.12](../../../firmware/BRINGUP.md#{anchor('11.12')})" in TABLES


def test_what_the_owner_did_not_name_stays_open():
    """His answers close only the points named (docs/BRIEF.md, end)."""
    for item, words in {"R4.04": "copper of the final layout", "R4.05": "final copper", "R4.08": "RESET of the SoC against +1V35", "R4.10": "keep-out of the AP6212"}.items():
        line = re.search(rf"^- \[ \] {re.escape(item)} .*\n  - Proof: .*$", CHECKLIST, re.M)[0]
        assert words in line and re.search(r"\*\*(waiting for the layout|missing[^*]*)\*\*", line), item


def test_r4_06_stays_open_while_a_row_of_section_3_is_not_settled():
    section = TABLES[TABLES.index("\n## 3."):TABLES.index("\n## 4.")]
    rows = [line.strip("| ").split(" | ") for line in section.splitlines() if line.startswith("| ")][1:]
    assert len(rows) == 26
    assert "over the limit: a fault, and forbidden" in next(r[-1] for r in rows if r[0].startswith("U6 IN, slew at unplug")) and "Do not short VBUS to GND at TYPEC1" in BRINGUP
    assert "**Do not short the USB-C plug or cable at TYPEC1 while it has power.**" in README and "Plug the cable into the board first, then switch the supply on" in README
    assert re.search(r"^- \[ \] R4\.06 ", CHECKLIST, re.M), "the fall at plug-in is not provable: only the owner closes it"
    left = {row[0].strip("*"): row[-1] for row in rows if not row[-1].startswith("PASS")}
    assert set(left) == {"U6 IN, slew when a live cable is plugged in", "U6 IN, slew at unplug and in a short", "Over-current report to the software", "Resistance VBUS to GND, TYPEC2 off", "5 V fed into J1 or the header", "ED12 pin 5 on USB1_VBUS", "ED11 pin 5, open"}
    # Not in the sheet of this part, so only an accepted row settles it. This fails while the row is a draft
    assert "Not covered by the sheet of this part" in left["ED11 pin 5, open"] and re.search(r"^\| 26 ACCEPTED \| ED11", (ROOT / "docs/WAIVERS.md").read_text(), re.M)
    # Decided 29 Dec 2026 after review. It must not read as inside the rating
    assert "Intended use, not inside the rating" in left["ED12 pin 5 on USB1_VBUS"] and "above V_RWM 5.0 V" in left["ED12 pin 5 on USB1_VBUS"]
    assert "accepted by the owner" in left["Over-current report to the software"] and "Forbidden" in left["5 V fed into J1 or the header"]
    assert "R9, first board" in rows_of_section_8()["6a"]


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
    assert {name for name, *_, result in rows if "no owner decision names it" in result} == {"RESET of the SoC against +1V35"}
    moved = {name: result for name, *_, result in rows if result.startswith("**R9, first board**")}
    assert set(moved) == {"Automatic power-on at plug-in", "AVCC off while the PMIC is off", "DDR3L start: supply, RESET, CKE"}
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
