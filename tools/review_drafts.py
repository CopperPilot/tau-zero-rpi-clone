"""Drafts of the checklist reviews for rea/reviews, unsigned. They hold the evidence that does not depend on the final copper and name what is missing.

    PYTHONPATH=<rea-hardware>/src python tools/review_drafts.py CPL.csv [BOARD.kicad_pcb]

Writes ID.md for every design item of rea/checklist.json that nobody has signed, never an ID.json. So board.critical goes on reporting each as missing.
On the final board: run it again with the exported CPL, fill in the lines marked "to fill in", take the word DRAFT out, and the reviewer writes the ID.json.
"""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

import jlc_preview as jp
from rea_hardware import kicad

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "rea/reviews"
T, AUDIT, BRING = "docs/fab/electrical/TABLES.md", "docs/fab/parts-audit.md", "firmware/BRINGUP.md"
# item: (state, files that hold the evidence, command, what is still missing). State: ready = evidence written, final numbers missing; partly; none
MAP = {
    "01.01": ("partly", ["firmware/versions.env", "firmware/SHA256SUMS"], "python tools/release.py", "One manifest of the release commit: Git, KiCad 10.0.4, rea-hardware v411, SHA256SUMS of fab/"),
    "01.02": ("partly", ["rea/reviews/01.02/envelope.md", "docs/BRIEF.md", T, "README.md"], "", "No range of air temperature and no lifetime is claimed; figures are for 25 C air. Air temperatures for the 1008 MHz cap on the final copper. The signature of a second reader"),
    "01.03": ("ready", ["rea/spec.yaml", "docs/fab/hard-constraints.md", "README.md"], "python -m rea_hardware gates --only spec.valid", "Connector functions read once more on the release commit"),
    "01.04": ("partly", ["docs/WAIVERS.md", "docs/fab/COMMON_ROWS.md", "docs/fab/REHEARSAL.md"], "python tools/release.py", "Every remaining finding of the release run with its reason"),
    "01.05": ("partly", ["tools/check_kicad.py"], "python tools/check_kicad.py", "Reports of the release board. The signed review here is of the old board AD5 and stale"),
    "01.06": ("partly", ["tools/check_design.py"], "python tools/release.py", "Both REA paths on the release commit"),
    "02.01": ("ready", [AUDIT], "", "TP1 to TP16 have no sheet and need none. Codes changed after 29 Dec"),
    "02.02": ("ready", [AUDIT, "tools/check_pinmaps.py"], "python tools/check_pinmaps.py", "Not verified by a sheet: J1 (pin 1 end; its contact side is read from the drawing, not stated in words), DP40 (numbering), and the DDR3 function names of U1 (SA*, SBG*, SCS*, SODT*), which are not in the H616 data sheet. The pin maps of AXP313A and of H616 fig. 7-1 are unlabelled views, read as top views from the package drawing. The signature of a second reader"),
    "02.03": ("partly", ["rea/reviews/02.03/index.md", "rea/reviews/02.03/findings.md", "tools/land_makers.py", AUDIT, "rea/parts-6l.json"], "python3 tools/land_overlays.py hardware/tau-zero-rpi-clone.kicad_pcb; python -m pytest tools/test_fitted_parts_6l.py", "TF1 is C49260564, the (21): no drawing of it was found, its land is that of the sister part C114218 and not proven. JLCPCB publishes no tolerance for lands and none for placement: the tolerance stack uses assumed figures for both. The ball lands of UD1 and U1 are under IPC's least; another board supports U1's land diameter, not UD1's (0.350 against 0.356) and not our mask (findings.md). The signature of a second reader"),
    "02.04": ("ready", ["tools/check_pinmaps.py", "firmware/check_pins.py"], "python tools/check_pinmaps.py; kicad-cli pcb drc --schematic-parity", "Parity 0 and the pin list of the release board"),
    "02.05": ("partly", ["rea/reviews/02.05/derating.md", AUDIT, T], "python tools/rescope/derating.py; python tools/rescope/u8_capacitors.py", "CP26 is C600583 since 30 Dec: its placement angle has to be seen in the preview. Bias curves of GRM035R61C225ME01D and GRM035R60J475ME15D are those of a part of the same value and size from Samsung. The signature of a second reader"),
    "02.07": ("partly", [AUDIT, T], "", "Pictures of D1, D2, D17, CP26, Q2, Q4, Q5, ANT1 and both crystals in JLCPCB's preview; see 02.06"),
    "02.08": ("partly", ["rea/reviews/02.08/not-placed.md", "docs/fab/hard-constraints.md", "docs/fab/mechanical.md"], "python tools/hard_constraints.py; python tools/mechanical_check.py", "Positions and screw clearance on the final board. The signature of a second reader"),
    "03.01": ("partly", [T], "python tools/rescope/local_power.py; python tools/rescope/rail_case.py", "Joined copper of every rail on the final board"),
    "03.02": ("ready", [T, "docs/fab/electrical/STARTUP.md"], "python tools/rescope/startup_sim.py", "Voltage of the final copper from TYPEC1 to U6"),
    "03.03": ("partly", [T, "docs/fab/electrical/DCDC3.md"], "", "Ripple of the DRAM rail is not included, start and load step of the PMIC rails are left to the scope (TABLES.md 2b, BRINGUP.md section 1), so stability and start into biased loads are not shown. The factory voltages of our AXP313A lot are not published: BRINGUP.md 11.2"),
    "03.04": ("ready", [T], "python tools/power_screen.py", "Losses of the final copper"),
    "03.05": ("partly", ["docs/fab/electrical/STARTUP.md"], "python tools/rescope/startup_sim.py", "What STARTUP.md names as missing or open"),
    "03.06": ("partly", [T], "python tools/rescope/necks.py; python tools/rescope/rail_case.py", "All numbers: final copper only"),
    "03.07": ("partly", [T, "docs/fab/COMMON_ROWS.md"], "python tools/rescope/decap_loads.py; python tools/rescope/cap_vias.py", "**No impedance over frequency and no droop was calculated for any rail.** Only distance, vias and capacitance are judged"),
    "03.08": ("partly", [T], "python tools/rescope/clamps.py; python tools/check_hdmi_lands.py", "Clamp distances of the final copper. No surge level is published for USB-C"),
    "04.01": ("ready", [T, "docs/fab/electrical/DCDC3.md"], "", "Points moved to the first board: BRINGUP.md 11.2, 11.10, 11.18"),
    "04.02": ("ready", [T], "python tools/rescope/control_paths.py", "Reset lengths of the final copper, waiver C2"),
    "04.03": ("ready", [T], "", "Stray capacitance of the final copper at XS1 and YW1; BRINGUP.md 11.5 and 11.6. The item names Y2 37.4 MHz, our board has YW1 26 MHz and Y3"),
    "04.04": ("partly", ["rea/reviews/04.04/boot-matrix.md", T, BRING], "python tools/rescope/control_paths.py", "None of the cases was tried. What the boot ROM does with a damaged SPL is not in words in the manual. The signature of a second reader"),
    "04.05": ("partly", ["tools/rescope/ddr3_map.py", AUDIT], "python -m pytest tools/test_fitted_parts_6l.py", "The DDR3 names of the U1 balls come from two other boards (tools/rescope/ddr3_map.py), not from Allwinner. Second reader"),
    "04.06": ("partly", [T, BRING], "", "Mode registers and training follow U-Boot's DDR3-1333 set. No trace exists before the first board"),
    "04.07": ("partly", [BRING, "firmware/build.sh"], "bash firmware/build.sh", "Repair of the flash without working DRAM is described, never tried"),
    "05.01": ("partly", ["docs/fab/stackup/REPORT.md", "docs/fab/jlc-check-2026-12-28/README.md"], "python tools/rescope/impedance_table.py", "The item names the ten-layer stack, ours is JLC06101H-1080B, 1.0 mm. JLCPCB's confirmation comes with the order"),
    "05.02": ("partly", ["tools/rescope/data_vias.py"], "python -m rea_hardware gates --only board.high_speed", "Final copper"),
    "05.03": ("partly", ["docs/fab/ddr-limits/REPORT.md", "tools/rescope/ddr_timing.py"], "python tools/rescope/ddr_limits.py; python tools/rescope/ddr_timing.py", "**No eye and no crosstalk simulation exists.** Skew, impedance and planes are judged, and a timing budget at 648 MHz"),
    "05.04": ("partly", ["tools/rescope/usb.py"], "python tools/rescope/usb.py", "**No loss and no eye was calculated.** Length, skew, gap, vias and impedance only"),
    "05.05": ("ready", [T], "python tools/rescope/clamps.py", "Joined CC lines on the final copper"),
    "05.06": ("partly", [T, "tools/check_hdmi_lands.py"], "python tools/check_hdmi_lands.py", "Skew of the final copper. **No return loss was calculated**"),
    "05.07": ("partly", ["rea/reviews/05.07/j1.md", AUDIT, T], "python tools/rescope/j1_case.py", "Contacts at the bottom by the maker's drawing; contact 1 is marked nowhere. JLC's 3D view, then a look at a part before a cable is bought. No model of ribbon and breakout. The signature of a second reader"),
    "05.08": ("ready", ["docs/fab/electrical/BRANCHES.md", T], "python tools/rescope/control_paths.py", "Lengths of the final copper, rows C1 to C6 from tools/rescope/branch_rows.py"),
    "05.09": ("partly", ["rea/reviews/05.09/assumptions.md", T, "docs/WAIVERS.md"], "", "The owner's decision on the remaining risk. Values of the final board. The signature of a second reader"),
    "06.01": ("partly", ["rea/reviews/06.01/heat.md", T], "python tools/rescope/field.py BOARD.kicad_pcb; python tools/rescope/five_volt.py", "How the heat divides is assumed, U2 has no published efficiency. Junction temperatures and heat of the final supply copper. The signature of a second reader"),
    "06.02": ("partly", [T, "docs/rescope/thermal-v385/README.md"], "python tools/rescope/thermal.py", "**A lumped estimate, no field solution, no enclosure**"),
    "06.03": ("partly", [T, BRING], "python tools/rescope/necks.py; python tools/rescope/thermal.py", "Final copper. Capacitors, connectors and the surface are not judged one by one"),
    "06.04": ("ready", [T, AUDIT], "", "Unchanged by the layout, but the supply of UW1.9 has to keep its reserve"),
    "06.05": ("partly", [T, "docs/fab/mechanical.md"], "python tools/rescope/antenna.py", "Window and feed of the final copper. Enclosure, cables and header near the antenna are not judged"),
    "06.06": ("none", ["docs/rescope/rf-v328/README.md"], "python tools/rescope/rf_sensitivity.py; python tools/rescope/feed_loss.py", "**No radiation, efficiency or matching model exists.** Only the feed line: impedance and loss"),
    "06.07": ("partly", ["rea/reviews/06.07/interference.md", BRING], "", "Values of the final board; h12 fails the 3 dB. What comes through the air is not calculated. The signature of a second reader"),
    "07.01": ("none", ["docs/fab/jlc-check-2026-12-28/README.md"], "", "JLCDFM on the release archive, PCB and SMT. The run of 28 Dec was of another board"),
    "07.02": ("partly", ["tools/check_drill_edge.py"], "python tools/rescope/process_checks.py", "Drill map of the release export"),
    "07.03": ("partly", ["docs/fab/jlc-check-2026-12-28/README.md"], "python tools/rescope/process_checks.py; python tools/rescope/ball_vias.py", "Vias in pads of the final board. The quote page offered 0.15 mm drills with 0.30 mm vias on 84fc3205"),
    "07.04": ("partly", ["tools/rescope/same_net.py"], "python tools/rescope/process_checks.py; python tools/rescope/same_net.py", "Final copper"),
    "07.05": ("partly", ["rea/parts-6l.json"], "python -m pytest tools/test_fitted_parts_6l.py", "Paste release and voiding are not calculated"),
    "07.06": ("partly", ["docs/fab/assembly-gaps/README.md", "docs/fab/REHEARSAL.md"], "python tools/rescope/assembly.py", "Final placement. SMD parts beside plated holes: JLCPCB's method for DP40 is not known"),
    "07.07": ("partly", ["docs/fab/mechanical.md", "docs/fab/hard-constraints.md"], "python tools/mechanical_check.py; python tools/hard_constraints.py", "Final placement"),
    "07.08": ("none", ["docs/fab/REHEARSAL.md"], "", "Rails, tabs, fiducials and the soldering of DP40 have to come from JLCPCB with the order"),
    "07.09": ("partly", [BRING], "", "What JLCPCB inspects (paste, AOI, X-ray of U1, UD1 and UW1) and which limits hold. Our own test points are in BRINGUP.md"),
    "08.01": ("partly", [AUDIT], "python -m rea_hardware gates --only sourcing.bom", "Stock and prices on the day of the quote"),
    "08.02": ("partly", ["docs/fab/jlc-orientation.md", "tools/jlc_preview.py"], "python tools/review_package.py OUT", "The preview of the release CPL; see 02.06"),
    "08.03": ("none", ["tools/review_package.py"], "python tools/review_package.py OUT", "The release export and its view in a second CAM viewer"),
    "08.04": ("none", ["tools/review_package.py"], "python tools/review_package.py OUT", "The release archive"),
    "08.05": ("none", ["docs/fab/jlc-check-2026-12-28/quote-options.json"], "", "The quote for the release archive"),
    "08.06": ("partly", ["rea/reviews/08.06/steps.md", BRING], "", "No limits exist for the resistance of a rail to GND; other gaps in the file. The signature of a second reader"),
}
HEAD = "**DRAFT, NOT SIGNED, NOT A REVIEW.** Written by tools/review_drafts.py. No {id}.json exists, so the item counts as missing.\n"
SIGN = """
## To fill in on the final board

- Board, first 12 of its SHA-256: ____________
- Commit: ____________
- Fingerprint of the inputs (rea_hardware.gates.checklist.fingerprint): ____________
- Reviewer: ____________ Date: ____________
"""


def refs(cell):
    """The parts a cell of the audit names, with ED20-ED27 written out."""
    out = []
    for word in re.sub(r"\(.*?\)", "", cell).replace(" ", "").split(","):
        m = re.fullmatch(r"([A-Z]+)(\d+)-\1(\d+)", word)
        out += [f"{m[1]}{n}" for n in range(int(m[2]), int(m[3]) + 1)] if m else [word]
    return out


def audit(text):
    """{ref: ([LCSC], MPN, sheet, how the position of pin 1 was read)} from the parts audit. The first row on a part counts."""
    out = {}
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) == 8 and re.fullmatch(r"C\d+.*", cells[1]) and not cells[0].startswith("Refs"):
            for ref in refs(cells[0]):
                out.setdefault(ref, (re.findall(r"C\d+", cells[1]), cells[2], cells[5], cells[7]))
    return out


def orientation(parts, unmarked, rows):
    lines = ["| Part | LCSC | Data sheet, page | Pin 1 in the sheet against our footprint | Our land | Face | KiCad | CPL | Must appear in the preview | Picture, to fill in | Right? |", "|---" * 11 + "|"]
    for p in parts:
        codes, mpn, sheet, place = rows[p.ref]
        if p.code not in codes:
            raise ValueError(f"{p.ref}: the audit has {codes}, the schematic {p.code}")
        mpn = mpn.split(", ")[codes.index(p.code)] if len(codes) > 1 else mpn
        note = " **No pin 1 mark in the preview**: angle from JLCPCB's own footprint, docs/fab/jlc-orientation.md." if p.ref in unmarked else ""
        lines.append(f"| {p.ref} | {p.code} {mpn} | {sheet} | {place}{note} | {p.pin} {p.name} | {p.face} | {p.kicad:g} | {p.angle:g} | {p.place}, {p.dx:+.2f} right, {p.dy:+.2f} up | {p.ref}.png | ____ |")
    return lines


def polarity(board, cpl, sch):
    """The body of 02.06."""
    with open(cpl, newline="") as stream:
        placed = list(csv.DictReader(stream))
    parts, rows, names = jp.directed(board, placed, sch), audit((ROOT / AUDIT).read_text()), jp.pin_names(sch)
    if lost := [p.ref for p in parts if p.ref not in rows]:
        raise ValueError(f"No data sheet row in {AUDIT}: {', '.join(lost)}")
    unmarked = {"DP40", "HDMI1", "TF1", *(f"ED{n}" for n in range(20, 28))}
    weak = [p.ref for p in parts if not rows[p.ref][3].startswith(("PASS", "N/A: bidirectional")) or re.search(r"moderate|unlabelled", rows[p.ref][3])]
    harmless = [r for r in weak if "cannot change function" in rows[r][3]]
    swapped = [r for r in weak if r.startswith("Q")]
    weak = [r for r in weak if r not in harmless]
    blind = [p.ref for p in parts if p.ref in unmarked]
    equal = Counter(names[row["Designator"]][2] for row in placed if row["Designator"] not in {p.ref for p in parts})
    unfitted = sorted(f.ref for f in kicad.load_board(board).footprints if f.dnp)
    wrong = list(jp.wrong_angles(parts))
    return "\n".join([
        f"{len(placed)} placements in the CPL: {len(parts)} with a direction, listed one by one, and {sum(equal.values())} that may be turned by 180 degrees. "
        f"The {len(placed)} replace the 201 of the checklist text, which counted the old board.",
        f"Not placed: {', '.join(unfitted) or 'none'}.", "",
        "Seen from the face the part sits on. For the bottom the board is turned over left to right, the USB and HDMI edge stays at the top.",
        "Angles in degrees. Pin 1 is measured from the middle of the lands, in mm.", "",
        "## Parts with a direction", "", *orientation(parts, unmarked, rows), "",
        "## Need the picture, a maker's answer or a second reader most", "",
        f"{', '.join(weak) or 'None'}. The table says why: the sheet has no pin 1 mark, the band or stripe decides, the view is unlabelled or the reading only moderately sure, or it is not written down.",
        f"First of all {' and '.join(swapped) or 'none'}: a wrong view swaps gate and source." if swapped else "",
        f"Unlabelled view, but a mirror changes nothing: {', '.join(harmless) or 'none'}.", "",
        f"The preview shows no pin 1 mark on {', '.join(blind)}. A picture does not settle them. docs/fab/jlc-orientation.md does: it compares our lands with the footprint in JLCPCB's part library. "
        "ED20 to ED27 are bidirectional, their two lands may even be swapped.", "",
        "## Asked, and missing", "",
        "- **Reel orientation:** no part has it. The turn of each part in the tape is JLCPCB's own data; only the preview and their engineer show it.",
        "- **Top mark:** no column. What is printed on each part was not collected, so incoming parts cannot be compared with the table.", "",
        f"Angles against the rule in tools/jlc_angles.py: {'; '.join(wrong) if wrong else 'all follow it'}.", "",
        "## Parts that may be turned by 180 degrees", "", "| LCSC | Placements | Why |", "|---|---|---|",
        *(f"| {code} | {n} | {jp.SYMMETRIC[code]} |" for code, n in sorted(equal.items())), "",
        "## Pictures, to fill in", "", "- One picture of each face, whole board: top.png, bottom.png", "- One close picture per part above, named as in its row",
        f"- Record of the pictures: rea/{jp.RECORD.name}, checked by tools/review_package.py"])


def page(item, body):
    return f"# {item['id']} {item['title']}\n\n{HEAD.format(id=item['id'])}\n{body}\n{SIGN}"


def evidence(item):
    state, files, command, missing = MAP[item["id"]]
    lines = [f"Asked: {item['criteria']}", "", f"Evidence asked: {item['evidence']}", "", "State before the final copper: **" + {"ready": "written, final numbers missing", "partly": "partly written", "none": "nothing for this board yet"}[state] + "**", "",
             "## What there is", "", *(f"- {name}" for name in files), "", "## To run on the final board", "",
             *([f"- `{c.strip()}`" for c in command.split(";")] if command else ["- Nothing to run. To be read by the reviewer."]), "- First line of each output: ____________", "", "## Missing", "", missing]
    return "\n".join(lines)


def drafts(board, cpl):
    items = [i for i in json.loads((ROOT / "rea/checklist.json").read_text()) if i["stage"] == "design"]
    if gap := {i["id"] for i in items} ^ {*MAP, "02.06"}:
        raise ValueError(f"No draft for {sorted(gap)}")
    return {i["id"]: page(i, polarity(board, cpl, board.with_suffix(".kicad_sch")) if i["id"] == "02.06" else evidence(i)) for i in items}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("cpl", type=Path)
    cli.add_argument("board", type=Path, nargs="?", default=ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    args = cli.parse_args()
    for number, text in drafts(args.board, args.cpl).items():
        path = OUT / f"{number}.md"
        if (OUT / f"{number}.json").exists() or path.exists() and "DRAFT, NOT SIGNED" not in path.read_text():
            print(f"{number}: signed or written by hand, left alone")
            continue
        path.write_text(text)
    print(Counter(row[0] for row in MAP.values()))
