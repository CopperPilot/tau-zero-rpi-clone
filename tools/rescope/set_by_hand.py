"""Everything in the package or in the release run that is set by hand, left out, or changed after the export. release.py puts it into RELEASE.md.

    PYTHONPATH=<rea-hardware>/src:tools python tools/rescope/set_by_hand.py

Read from the tables that the tools really use, so a new entry in one of them shows up by itself. What a script does in code stands in STEPS and is
written by hand: whoever adds such a step adds a line there. This list changes no result.
"""
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [p for p in (str(ROOT / "tools"),) if p not in sys.path]
import jlc_angles  # noqa: E402
import jlc_preview  # noqa: E402
import review_package  # noqa: E402
from rescope import cap_vias, control_paths, edge_rails, waiver_rows  # noqa: E402

SEEN = {"C2870458": "seen in JLCPCB's preview of 29 Dec 2026", "C117562": "by geometry only, no picture yet", "C50311081": "seen in JLCPCB's preview of 30 Dec 2026, on the top",
        "C600583": "by geometry only: look at the stripe in the preview"}
STEPS = [
    ("CPL", "every angle on the bottom", "written again after the export as 180 minus KiCad's angle", "tools/jlc_angles.py. JLCPCB publishes no rule; read from its preview of 29 Dec 2026"),
    ("CPL", "faces of the supplier pad maps", "bottom_refs is written from the board into a copy of the record before the export", "tools/review_package.py, supplier_angles()"),
    ("CPL", "TF1, C49260564", "KiCad's angle, no correction. Inferred from C114218: JLCPCB shows no body for this code", "docs/fab/jlc-orientation.md. The placement picture after the order is the first proof"),
    ("Files", "date in Gerber, drill, STEP and PDF", "set to the date of the commit", "tools/review_package.py, set_dates(): two exports have to be equal"),
    ("Files", "STEP file", "its list of styles is sorted", "tools/review_package.py, sort_step_styles(), same reason"),
    ("Files", "drill maps", "deleted", "tools/review_package.py: JLCPCB would read them as another layer"),
    ("Files", "Gerber zip", "packed again with impedance-table.txt in it", "tools/review_package.py"),
    ("Library", "silkscreen of U6, DP40 and the 0603 capacitors", "changed against the supplier's footprint: lines that lay on lands or too near to a neighbour are gone", "hardware/lcsc.pretty, docs/fab/electrical/CHANGES.md. No land changes"),
    ("Library", "DP40", "no copper ring on inner layers where no net joins", "hardware/lcsc.pretty: room for tracks and planes"),
    ("BOM, CPL", "test points and mounting holes", "left out: " + ", ".join(review_package.BARE), "tools/review_package.py, BARE: nothing to buy or place"),
]
# Tables of docs/fab/electrical whose board mark somebody types in, and what the run does with their figures
TABLES = {
    "TABLES.md 1d": "only the mark is compared. derating.py works with voltages from it, typed in there",
    "TABLES.md 5d": "**every line is compared** with field.py and cooling.py of this run",
    "TABLES.md 5e": "only the mark is compared. necks.py calculates again and judges the limit, not the text",
    "TABLES.md 6b": "only the mark is compared. antenna.py judges the copper of the loop; matching and link are not calculated again",
    "TABLES.md 9": "only the mark is compared. ddr_gate.sh calculates the memory again and judges its margins, not the text; the other links are not calculated again",
    "TABLES.md 10": "only the mark is compared. spacer.py runs, plate.py does not",
    "STARTUP.md": "only the mark is compared. startup_sim.py and its tests calculate again, against figures in the tests, not against this text",
}


def stencil(root):
    """(footprint, what is set) for every footprint of the schematic with a paste margin or paste openings of its own."""
    used = set(re.findall(r'"Footprint" "([^"]+:[^"]+)"', "".join(p.read_text() for p in (root / "hardware").glob("*.kicad_sch"))))
    for path in sorted((root / "hardware").rglob("*.kicad_mod")):
        if f"{path.parent.stem}:{path.stem}" in used:
            text = path.read_text()
            said = [f"paste margin {m} mm" for m in sorted(set(re.findall(r"\(solder_paste_margin(?:_ratio)? ([-\d.]+)\)", text)))]
            own = len(re.findall(r'\(pad ""(?:(?!\(pad ).)*?\(layers "F\.Paste"\)', text, re.S))
            if said or own:
                yield path.stem, ", ".join(said + [f"{own} openings of their own"] * bool(own))


def rows(root=ROOT):
    """[(where, what, what is set or left out, reason or source)]"""
    import release  # noqa: PLC0415

    out = list(STEPS)
    for code, turn in jlc_angles.BOTTOM_TURN.items():
        out.append(("CPL", code, f"turned by {turn} degrees on the bottom, refused on the top", f"tools/jlc_angles.py, {SEEN.get(code, 'SOURCE NOT ENTERED')}"))
    for code in sorted(jlc_angles.HALF_TURN):
        out.append(("CPL", code, "turned by 180 degrees", f"tools/jlc_angles.py, {SEEN.get(code, 'SOURCE NOT ENTERED')}"))
    for code, turn in jlc_preview.SUPPLIER_TURN.items():
        out.append(("CPL check", code, f"a supplier record turned by {turn} degrees is right", "tools/jlc_preview.py: the supplier's footprint lies turned against ours"))
    out.append(("CPL check", f"{len(jlc_preview.SYMMETRIC)} codes", "count as parts without a pin 1 to look at", "tools/jlc_preview.py, SYMMETRIC, each with the maker's sheet"))
    preview = root / "rea" / jlc_preview.RECORD.name
    out.append(("CPL check", "JLCPCB's preview", "confirmed by eye, by hand" if preview.is_file() else "no record yet, the row fails", f"rea/{preview.name}"))
    for text in re.findall(r"^ {3}> (.+)$", (root / "README.md").read_text(), re.M):
        out.append(("Order page", "remark, pasted by hand", text, "README.md, order steps. A request, not checked by JLCPCB's page"))
    out.append(("Order page", "thickness, stackup, surface finish, layer order", "set by hand, the page starts with other values", "README.md, order steps"))
    text = (root / "docs/WAIVERS.md").read_text()
    for number, what, old, new in re.findall(r"^\| *(\d+) ACCEPTED *\| *([^|]+?) *\| *([^|]+?) *\| *([^|]+?) *\|", text, re.M):
        hand = " No check prints a figure for it, read by the reviewer." if number in waiver_rows.BY_HAND else ""
        out.append(("Limit", f"row {number}: {what}", f"{old} -> {new}", f"docs/WAIVERS.md.{hand}"))
    for ref, own in cap_vias.OWN.items():
        out.append(("Limit", f"{ref}, supply via", f"a limit of its own, `{own.limit}`, in force only with an accepted row", "tools/rescope/cap_vias.py"))
    removed = json.loads((root / "rea/critical-removed.json").read_text())
    out.append(("Limit", "limits of the old board that went with a part or function", f"{sum(len(r['names']) for r in removed)} names in {len(removed)} groups",
                "rea/critical-removed.json, a reason for each group"))
    vref = json.loads((root / "rea/vref-lands-6l.json").read_text())
    out.append(("Limit", "copper near the lands of DDR_VREF", f"{len(vref)} places with a distance of their own: {', '.join(sorted({r['land'] for r in vref}))}", "rea/vref-lands-6l.json, a reason for each"))
    mask = json.loads((root / "rea/tau-zero-rpi-clone.mask-web.json").read_text())["common_lands"]
    out.append(("Limit", "solder mask web", f"two pins on one land by the maker's drawing: {', '.join(mask)}", "rea/tau-zero-rpi-clone.mask-web.json"))
    joints = json.loads((root / "rea/tht-smd-6l.json").read_text())
    out.append(("Limit", f"parts nearer than {joints['under_mm']} mm to a plated land", "a record of the known ones, a new or nearer one fails", "rea/tht-smd-6l.json"))
    out += [("Stencil", name, said, "library copies under hardware/. At U1, U2 and U61 set by us, the supplier has none") for name, said in stencil(root)]
    for ref, why in edge_rails.OVERHANG.items():
        out.append(("Limit", f"{ref}, distance to the board edge", "not asked", f"tools/rescope/edge_rails.py, OVERHANG: {why}"))
    out.append(("Limit", ", ".join(sorted(control_paths.UNUSED)), "pins without a track to check; one that gets a net stops the check", "tools/rescope/control_paths.py, UNUSED"))
    for name, rule in re.findall(r'\(rule "([^"]+)"(.*?)(?=\n\(rule|\Z)', (root / "hardware/tau-zero-rpi-clone.kicad_dru").read_text(), re.S):
        said = "; ".join(" ".join(c.split()) for c in re.findall(r"\(constraint ((?:[^()]|\([^()]*\))*)\)", rule))
        out.append(("Limit", f"DRC rule {name}", said, "hardware/tau-zero-rpi-clone.kicad_dru, a rule of our own"))
    spec = (root / "rea/spec.yaml").read_text()
    for ref, code, pin in re.findall(r"- ref: (\w+)\n\s+lcsc: (\w+)\n\s+pin: '?(\w+)", spec.partition("open_rail_pins:")[2]):
        out.append(("Limit", f"{ref}.{pin}, {code}", "open rail pin, declared", "rea/spec.yaml, electrical.open_rail_pins, row 26"))
    if release.PIN[0] != "v420":
        out.append(("Run", "pipeline", f"{release.PIN[0]} `{release.PIN[1][:7]}`, a branch of its own", "tools/release.py, PIN"))
    out += [("Text", f"figures in {name}", said, "docs/fab/electrical, tools/rescope/waiver_rows.py") for name, said in TABLES.items()]
    ticked = [item for box, item, _ in release.ITEM.findall((root / "docs/rescope/CHECKLIST.md").read_text()) if box == "x"]
    out.append(("Checklist", ", ".join(ticked), f"{len(ticked)} items ticked by hand, not repeated in the run", "docs/rescope/CHECKLIST.md"))
    out += [("Checklist", item, "proven by: " + ", ".join(names), "tools/release.py, PROVES. Which rows prove it was chosen by hand") for item, (_, names) in release.PROVES.items()]
    out.append(("Signature", "rea/checklist-approval.json, rea/evidence, rea/reviews, rea/prototype.json, rea/schematic-review-main.json", "judgement of a reviewer, no measurement", "the gates compare checksums, not what was judged"))
    out.append(("Run", f"{len({p for p, *_ in release.ACCEPTED + release.MARGINS})} points accepted by the owner, {len(release.MOVED)} decisions that move steps to R9", "red and counted as failed, listed apart", "tools/release.py, ACCEPTED, MARGINS and MOVED; the two sections above"))
    reasons = {}
    for gate, why in release.NOT_OURS.items():
        reasons.setdefault(why, []).append(gate)
    out += [("Run", ", ".join(gates), "gate not run", why) for why, gates in reasons.items()]
    out += [("Run", gate, "gate run, result shown, not counted", why) for gate, why in release.INFORMATION.items()]
    out.append(("Run", "findings of the pipeline's gates", "can be answered by an accepted row or by a measurement of our own", "tools/rescope/answers.py and split_critical.py; the head of each names the cases"))
    out.append(("Run", ", ".join(release.STUDIES), "only have to run, they have no limit", "tools/release.py, STUDIES"))
    out.append(("Run", "schematic review", "the reviewer's file is copied from rea/ into build/rea/, where the gate reads it", "tools/release.py. The gate refuses it when the schematic is another one"))
    return out


if __name__ == "__main__":
    for row in rows():
        print(" | ".join(row))
