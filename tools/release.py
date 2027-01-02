"""Release check of one commit (R8.14): clean clone, zones refilled, every check, every fabrication file, one table.

    python tools/release.py --rea <rea-hardware checkout> --out NEW_DIR --firmware-build DIR
                             (--firmware | --firmware-out DIR) [--online] [--commit HEAD]

Run it with the Python of rea-hardware, KiCad 10 and kicad-cli. It clones COMMIT into NEW_DIR/clone and runs the tools of that clone, so nothing
uncommitted takes part. The committed copper stays: zones are refilled, and a board whose saved fills change by that fails. NEW_DIR gets
RELEASE.md and release.json (one row per check: item, command, exit code, result), logs/ and package/fab. No step stops the ones after it.

KiCad runs with one thread (tools/one_thread.py): with more, refills of one board differ. Save the board through that script before the commit.

A check that is missing, crashes, runs out of time, prints nothing or does not report what it should is a FAIL. The exit code is 0 only when no
row fails. That is not the end of the checklist: RELEASE.md names every open item of docs/rescope/CHECKLIST.md that no row proves.
--rea-version and --rea-commit are the pinned pipeline. The checkout must be at that commit without local changes. Other values than those of
the project are for trying a new pipeline, and the run then fails.
--firmware-build is the build directory of firmware/build.sh, with the pinned sources. --firmware builds the boot image there (some 20 minutes,
needs the network once), compares it with the committed checksums and runs the mutation tests of the pin check. Without it --firmware-out names
the outputs of an earlier build. They count only when their checksums are the committed ones and no firmware source is newer than those.
--online also asks LCSC and JLCPCB's public parts search for the BOM. Without it that row fails as not measured.

An unfinished layout, in place of the committed board and never a release proof:

    python tools/release.py --base --board FILE --layout m|d --rea <rea-hardware checkout> --out NEW_DIR [--no-tests]

FILE's own .kicad_pro and .kicad_dru are used when they lie beside it. Layout m has SoC and DRAM on the back and its plane layers mirrored.
Zones are refilled in the copy. Nothing is exported. NEW_DIR gets LAYOUT.md and layout.json, with the findings sorted into faults and what
only open tracks cause (tools/layout_report.py). The exit code is 1 with faults, 3 without, never 0.
"""
import argparse
from dataclasses import asdict, dataclass
from fnmatch import fnmatch
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from xml.etree import ElementTree

import one_thread

ROOT = Path(__file__).resolve().parents[1]
SLUG = "tau-zero-rpi-clone"
PCB, SCH = f"hardware/{SLUG}.kicad_pcb", f"hardware/{SLUG}.kicad_sch"
# The branch head, not the merge on main; main has the same files. Against v423 as pinned before (176d14a) three things are new:
# v421: board.decoupling adds to a refused supply pad the via that a track joins to it, as information. It accepts and refuses the same pads.
# v424: a paste opening without copper is no ball, so U2 is no BGA. On h15f no verdict of board.decoupling or board.routability changes with v421 and v424;
#   on h15g_d7 the false ones at U2 go and nothing else.
# v425: the gap of a pair is judged by length, not by the number of track pieces. On h15f no pair changes its verdict; on h15g_d7 the false "100 ohm" at USB1 goes
#   and nothing else. What is outside or not judged is named in a finding of severity "note" (docs/fab/electrical/TABLES.md section 9)
PIN = ("v425", "1fa41b08db10c192d677dcfe6ad3dd55fe114078")
# Named by the checklist. check_design.AUDITS adds what it has beyond these. Each exits 0 only when it passes.
AUDITS = ["power_screen.py", "check_pinmaps.py", "check_hdmi_lands.py hardware", "rescope/make_critical.py --check", "rescope/limits.py",
          "rescope/load_floors.py", "rescope/j1_case.py", "rescope/j1_marks.py", "rescope/rail_case.py", "rescope/process_checks.py", "rescope/board_lands.py", "rescope/fill_webs.py", "rescope/legend_widths.py", "rescope/mark_owner.py", "rescope/ddr_limits.py",
          "rescope/data_vias.py", "rescope/ball_vias.py",
          "rescope/same_net.py", "rescope/antenna.py", "rescope/fb_clearance.py", "rescope/sense.py", "rescope/supply_crossing.py", "rescope/u8_capacitors.py", "rescope/derating.py", "rescope/bulk_place.py", "rescope/converter_caps.py", "rescope/dram_caps.py", "rescope/decap_loads.py", "rescope/vref_space.py", "rescope/command_space.py", "rescope/assembly.py",
          "rescope/usb.py", "rescope/control_paths.py", "rescope/sd_plane.py", "rescope/local_power.py", "rescope/spacer.py", "rescope/tht_smd.py --exact", "rescope/edge_rails.py", "rescope/test_pads.py", "rescope/waiver_rows.py"]
STUDIES = ["rescope/rf_sensitivity.py", "rescope/startup_sim.py"]  # figures without a limit: they only have to run
# Faults that are known and that no other row finds: (reference, LCSC code) and what is wrong. The row fails while that part is in the schematic
FAULTS = {("CP26", "C696794"): "T490B157M010ATE500 on +5V, up to 5.36 V: over the maker's recommended maximum of 5.0 V (50 % of rating); table and chart of the "
                               "sheet disagree on the working limit above 40 C (KEMET T490 p. 7: 50 % by the table; the chart falls from 100 % at 40 C to 50 % at 85 C). "
                               "Board calculated at 55 to 56 C. Other part planned for h14"}
# docs/BRIEF.md, Owner decisions, 30 Dec, second set, A to D, and 1 Jan where the point says so: (point, where, start of the finding). They stay red, the report only names them apart
ACCEPTED = [("A, Q1", "ramp-vbat", r"\[sequence\] unproven "), ("A, Q1", "ramp-io", r"\[sequence\] unproven "), ("A, Q2", "WL_LPO", r"\[evidence\] Missing bounded period jitter"),
            ("A, Q7", "reset-dram", r"\[sequence\] unproven "), ("C, Q9a", "oscillator", r"\[sequence\] unproven "), ("C, Q9b", "radio-restart", r"\[sequence\] unproven ")]
# docs/BRIEF.md, earlier decisions: (decision, checklist row, step of firmware/BRINGUP.md, steps of rea/critical.json). They stay red as well
MOVED = [("29 Dec, no. 6", "R9.03", "11.2", ("io-pll",)),
         ("28 Dec, no. 4: TABLES.md section 8, row 2", "R9.03", "11.2", ("dram-stable",)),
         ("28 Dec, no. 4: TABLES.md section 8, row 15", "R9.11", "11.10", ("reset-pll", "reset-io", "reset-sys", "reset-cpu")),
         ("30 Dec, first set, no. 1: TABLES.md section 2a, row \"DDR3L start\", which names the ddr3-* steps of rea/critical.json", "R9.25", "11.24",
          ("ddr3-ramp", "ddr3-reset-low", "ddr3-cke-low", "ddr3-cke-active", "ddr3-clock", "ddr3-txpr"))]
EVIDENCE = re.compile(r"Missing or stale channel evidence for (.+)")
MARGINS = [("D, Q12", r"ddr3l-(read|write|ca)-(setup|hold)", "only while the calculated margins of TABLES.md are positive on this board"), ("1 Jan, F", r"usb[01]-eye", "condition of R9.23, in the row of owner_bounds.py"),
           ("A, Q3", r"usb[23]-eye", "first board, R9")]  # pdn-impedance is not here: it stands for VCC_IO too, which was in no question to the owner
FAR_VIAS = 50                                                      # 1 Jan, B, Q2: as many memory vias as in the letter, their distance in owner_bounds.py
BOUNDED, WITHIN = "Not worse than the owner accepted on 1 Jan", ("1 Jan, B, Q2", "1 Jan, F")      # accepted only within figures, so only if this row passes
SILENT = {"check_pinmaps.py"}                                      # prints only what is wrong
JUDGED = {"board.critical", "board.prototype"}                     # through check_design.py, which knows the cleared findings
ENCLOSURE = "enclosure and film are out of scope, rea/spec.yaml fidelity.out_of_scope"
MODULES = "one board, no module system"
NOT_OURS = {
    **{g: ENCLOSURE for g in ("mech.meshes", "mech.openings", "mech.assembly", "mech.dfm", "integration.assembly", "integration.cables",
                              "integration.actuators", "integration.ports", "integration.mating", "integration.band", "integration.retention",
                              "integration.rf", "integration.battery_fill", "integration.camera_view", "integration.containment",
                              "fidelity.dims", "fidelity.judge", "video.build", "film.motion", "film.review", "board.fit")},
    **{g: MODULES for g in ("system.valid", "system.modules", "system.assembly", "system.cables", "system.film")},
    "inputs.present": "the reference pictures are not in the repository", "tests.integrity": "the generated test suite of the pipeline is not used",
    "spec.locked": "the scope lock of the pipeline is not used, docs/BRIEF.md is the contract",
    "fab.package": "runs inside review_package.py on the new export", "fab.mask_web": "runs inside review_package.py on the new export",
}
# Run and shown with their real result, but no pass or fail of the release: neither docs/BRIEF.md nor docs/rescope/CHECKLIST.md asks for them
NOT_ASKED = "neither docs/BRIEF.md nor docs/rescope/CHECKLIST.md asks for it"
INFORMATION = {"brand.clean": f"our documents name other boards as measured references; {NOT_ASKED}", "schematic.plan": f"drawing style; {NOT_ASKED}",
               "schematic.drawing": f"drawing style; {NOT_ASKED}", "board.routing_plan": f"order of the routing steps; {NOT_ASKED}"}
ONLINE = {"sourcing.bom", "kicad.parts"}
# Open checklist items that rows of this script prove, all of them together. A trailing * stands for any ending. Every other open item is
# listed in RELEASE.md as not proven here, so an item that nobody entered anywhere is seen. The first entry is text_sum() of the item's line when
# somebody last read it against these rows. After a new wording the item is open, until its rows are confirmed and the new sum is entered here
PROVES = {
    "R1.03": ("fefc8ab3d9", ["process_checks.py"]),
    "R1.04": ("c3a45cbcb4", ["Impedance table"]),
    "R1.08": ("afe4bcda49", ["same_net.py"]),
    "R3.05": ("c690bc1a58", ["ERC*", "Schematic parity *", "check_kicad.py*"]),
    "R4.01": ("61f54ff4fc", ["local_power.py", "sense.py", "Gate board.critical"]),
    "R4.02": ("6ad95f512e", ["Firmware pin check*", "Firmware is the recorded one", "Test suite"]),  # the measurement is R9.03
    "R4.03": ("db21392c27", ["Gate board.critical", "Gate board.decoupling", "supply_crossing.py"]),
    "R4.09": ("f054842553", ["rail_case.py", "j1_case.py"]),
    "R4.11": ("a35a147f07", ["u8_capacitors.py"]),
    "R4.12": ("9824769d52", ["converter_caps.py"]),
    "R4.13": ("25b61fdb2b", ["dram_caps.py"]),
    "R5.01": ("3c03be6b60", ["control_paths.py"]),
    "R5.04": ("0f90966c62", ["Test suite"]),                 # test_first_board_6l.py: only the rows moved to R9 do not pass
    "R5.05": ("ec97833479", ["Firmware build", "Firmware pin check*", "Firmware is the recorded one"]),
    "R6.01": ("72b3b9df1f", ["Hard constraints"]),
    "R6.02": ("05d370a657", ["DRC *", "Unconnected *", "check_kicad.py*"]),
    "R6.03": ("ac6667bcf6", ["ddr_limits.py", "data_vias.py", "vref_space.py", "command_space.py", "Gate board.ddr"]),
    "R6.04": ("23de8773cd", ["usb.py", "Gate board.high_speed", "Test suite"]),
    "R6.05": ("6368e48b2b", ["check_hdmi_lands.py", "Gate board.high_speed"]),
    "R6.06": ("b49027b4ae", ["Impedance table"]),
    "R6.08": ("37c30a3d24", ["Gate board.critical", "Gate board.prototype"]),
    "R6.10": ("b51c7d74a9", ["Copper kept*", "DRC *", "Unconnected *", "Schematic parity *", "check_kicad.py*"]),
    "R6.12": ("28337401e2", ["3D check"]),
    "R6.13": ("27e1156f2e", ["Hard constraints"]),
    "R6.14": ("9b8f3eb200", ["assembly.py"]),
    "R8.04": ("c69383d61a", ["Package: *"]),
    "R8.14": ("2bbfa9c87f", ["*"]),
    "R8.15": ("b169a7f971", ["Test suite"]),
    "R8.16": ("44f0b7cb66", ["rea-hardware is the pinned version", "make_critical.py"]),
}
ITEM = re.compile(r"^- \[(.)\] (R\d+\.\d+)\b(.*)$", re.M)
SHEETS = 7
PACKAGE_ROWS = 14
REVIEWS = "schematic-review-main.json", "review-main.json"


@dataclass
class Row:
    item: str
    command: str
    code: int | str
    ok: bool | None      # None: not in scope, or not asked for
    result: str
    why: str = ""        # why the row is for information only


class Release:
    def __init__(self, root, out, rea, hide=()):
        self.root, self.out, self.rows = Path(root), Path(out), []
        self.logs = self.out / "logs"
        self.logs.mkdir(parents=True, exist_ok=True)
        self.checklist, self.open, self.accepted, self.moved, self.red, self.by_hand = [], [], [], [], [], []
        self.hide = [(str(rea), "<rea>"), (str(self.out / "clone"), "."), (str(self.out), "<out>"), (sys.executable, "python"), *hide]

    def clean(self, text):
        for path, name in self.hide:
            text = text.replace(path, name)
        return text

    def add(self, item, command, code, ok, result, why=""):
        result = " ".join(self.clean(str(result)).split())
        self.rows.append(Row(item, self.clean(command), code, ok, result[:700] + (" ..." if len(result) > 700 else ""), why))
        print(f"{'info' if why else {True: 'PASS', False: 'FAIL', None: 'n/a '}[ok]}  {item}: {self.rows[-1].result[:200]}", flush=True)

    def launch(self, item, cmd, timeout=1800, env=None):
        """Run a command in the clone and keep its log. Returns (exit code, or why there is none; stdout; stderr)."""
        cmd = [str(c) for c in cmd]
        start = time.monotonic()
        try:
            run = subprocess.run(cmd, cwd=self.root, capture_output=True, text=True, errors="replace", timeout=timeout, env={**os.environ, **(env or {})})
            code, out, err = run.returncode, run.stdout, run.stderr
        except subprocess.TimeoutExpired:
            code, out, err = "timeout", "", f"stopped after {timeout} s"
        except OSError as exc:
            code, out, err = "missing", "", str(exc)
        name = f"{len(list(self.logs.iterdir())):02d}-{re.sub(r'[^a-z0-9]+', '-', item.lower()).strip('-')[:60]}.log"
        (self.logs / name).write_text(self.clean(f"$ {' '.join(cmd)}\nexit {code}, {time.monotonic() - start:.0f} s\n\n{out}" + (f"\n--- stderr\n{err}" if err.strip() else "") + "\n"))
        return code, out, err

    def run(self, item, cmd, judge=None, silent=False, timeout=1800, env=None):
        """Run one check. judge(code, text) -> (ok, result) replaces the rule 'exit 0 and some output'. Returns the output."""
        shown = " ".join(str(c) for c in cmd)
        code, text, err = self.launch(item, cmd, timeout, env)
        whole = text + (f"\n--- stderr\n{err}" if err.strip() else "")
        if not isinstance(code, int):
            self.add(item, shown, code, False, whole)
            return ""
        try:
            if judge:
                verdict = judge(code, text)
            elif not text.strip() and not silent and code == 0:
                verdict = False, "no output, so nothing is known to have been measured"
            else:
                verdict = code == 0, tail(whole if code else text) or ("no findings" if code == 0 else "no output")
            for one in verdict if isinstance(verdict, list) else [(item, *verdict)]:
                self.add(one[0], shown, code, *one[1:])
        except Exception as exc:  # noqa: BLE001 - output that cannot be read is no result
            self.add(item, shown, code, False, f"unreadable output, {type(exc).__name__}: {exc}. {tail(whole)}")
        return text

    def tool(self, path, args=(), item=None, **kw):
        script = self.root / path
        item = item or Path(path).name
        if not script.is_file():
            self.add(item, f"python {path}", "missing", False, f"{path} is not in the commit")
            return ""
        return self.run(item, [sys.executable, script, *args], **kw)

    @property
    def failed(self):
        return [r.item for r in self.rows if r.ok is False]

    def write(self, head):
        if not any(r.item == BOUNDED and r.ok is True for r in self.rows):
            self.red += [(where, f"{text} ({point}: not accepted, the row of its bounds did not pass)") for point, where, text in self.accepted if point in WITHIN]
            self.accepted = [a for a in self.accepted if a[0] not in WITHIN]
        mark = {True: "PASS", False: "**FAIL**", None: "not in scope"}
        ok = bool(self.rows) and not self.failed
        lines = ["# Release check", "", *head, "", f"**{'PASS' if ok else 'FAIL'}: {len(self.failed)} of {sum(r.ok is not None for r in self.rows)} rows fail.**", "",
                 *([f"**Not ready to order: {len(self.open)} open items of the checklist are not proven by this script. They are listed at the end.**",
                    f"{sum(i.startswith('R9.') for i in self.open)} of them are R9: the order itself and the first board. They do not block R1 to R8.", ""] if self.open else []),
                 "| Item | Command | Exit code | Result | Detail |", "|---|---|---|---|---|"]
        def cells(*row):
            return "| " + " | ".join(str(c).replace("|", "/") for c in row) + " |"
        lines += [cells(r.item, f"`{r.command}`", r.code, mark[r.ok], r.result) for r in self.rows if not r.why]
        shown = [r for r in self.rows if r.why]
        if shown:
            lines += ["", "## For information, not part of the result", "", "| Item | Real result | Why it does not count |", "|---|---|---|",
                      *(cells(r.item, r.result, r.why) for r in shown)]
        if self.accepted:
            lines += ["", "## Red, accepted by the owner, not proven", "",
                      "docs/BRIEF.md, Owner decisions, 30 Dec, second set, and 1 Jan where the point says so. **These findings did not pass.** The rows above count them as failed.", "",
                      "| Point | Where | Finding |", "|---|---|---|", *(cells(*a) for a in self.accepted)]
        if self.moved:
            lines += ["", "## Red, moved to R9 by the owner's earlier decisions (28, 29, 30 Dec first set)", "",
                      "docs/BRIEF.md. To be measured on the first board. **These findings did not pass.** The rows above count them as failed.", "",
                      "| Decision | Checklist | BRINGUP.md | Where | Finding |", "|---|---|---|---|---|", *(cells(*m) for m in self.moved)]
        if self.red:
            lines += ["", f"**Other open errors of the same gates: {len(self.red)}.** Each needs a cure, a row or an answer.", "",
                      "| Where | Finding |", "|---|---|", *(cells(*a) for a in self.red)]
        if self.by_hand:
            lines += ["", "## Set by hand, left out, or changed after the export", "",
                      "tools/rescope/set_by_hand.py, from the tables that the tools use. What a script does in code is written there by hand.", "",
                      "| Where | What | Set to, or left out | Reason or source |", "|---|---|---|---|", *(cells(*r) for r in self.by_hand)]
        lines += ["", *self.checklist, ""]
        (self.out / "RELEASE.md").write_text("\n".join(lines))
        (self.out / "release.json").write_text(json.dumps(dict(passed=ok, failed=self.failed, open_items=self.open, accepted_by_owner=self.accepted, moved_to_r9=self.moved, other_open=self.red, set_by_hand=self.by_hand, rows=[asdict(r) for r in self.rows]), indent=1) + "\n")
        return ok


def owner_accepted(left):
    """([(point, where, finding)] that the owner accepted without proof, [(where, finding)] that stay). A finding with several names is split."""
    known, rest = [], []
    for where, text in left:
        if m := EVIDENCE.fullmatch(text):
            names = m[1].split(", ")
            for point, pattern, why in MARGINS:
                if part := [n for n in names if re.fullmatch(pattern, n)]:
                    known.append((point, where, f"no evidence for {', '.join(part)} ({why})"))
                    names = [n for n in names if n not in part]
            rest += [(where, f"no evidence for {', '.join(names)}")] if names else []
        elif point := next((p for p, place, words in ACCEPTED if place == where and re.match(words, text)), None):
            known.append((point, where, text))
        elif (m := re.match(r"\[heuristic\] Body gap ([\d.]+) mm", text)) and where == "DP40/UW1" and float(m[1]) >= .14:
            known.append(("B, Q8", where, f"{text} (JLCPCB has to confirm before the order that it holds the header away)"))
        elif (m := re.match(r"\[ddr\] (\d+) DDR signal vias have no GND via within", text)) and int(m[1]) <= FAR_VIAS:
            known.append(("1 Jan, B, Q2", where, f"{text} (row \"{BOUNDED}\" passed)"))
        else:
            rest.append((where, text))
    return known, rest


def moved_to_r9(left):
    """([(decision, checklist row, BRINGUP.md step, where, finding)] that waits for the first board, [(where, finding)] that stays)."""
    moved = [(day, item, step, where, text) for where, text in left for day, item, step, ids in MOVED if where in ids and text.startswith("[sequence] unproven ")]
    return moved, [x for x in left if x not in [m[3:] for m in moved]]


def read_left(rel, gate, path):
    """Sort the open errors that GATE wrote. board.prototype repeats those of board.critical, so each is listed once."""
    try:
        known, rest = owner_accepted([tuple(x) for x in json.loads(Path(path).read_text())])
    except (OSError, ValueError) as exc:
        rel.add(f"Open errors of {gate}", "list of the gate", "missing", False, f"{type(exc).__name__}: {exc}")
        return
    moved, rest = moved_to_r9(rest)
    rel.moved += [m for m in moved if m not in rel.moved]
    rel.accepted += [k for k in known if k not in rel.accepted]
    rel.red += [x for x in rest if x not in rel.red and not x[1].startswith("[checklist]")]


def by_hand(rel):
    """The list of everything that is set by hand. Without it the run fails: nobody would see what is missing."""
    try:
        from rescope import set_by_hand
        rel.by_hand = set_by_hand.rows(rel.root)
        lost = [r[1] for r in rel.by_hand if "NOT ENTERED" in r[3]]
        rel.add("List of what is set by hand", "set_by_hand.py", 0, bool(rel.by_hand) and not lost, f"no source: {', '.join(lost)}" if lost else f"{len(rel.by_hand)} entries, listed below")
    except Exception as exc:  # noqa: BLE001
        rel.add("List of what is set by hand", "set_by_hand.py", "missing", False, f"{type(exc).__name__}: {exc}")


def known_faults(rel, path):
    """One row per known fault. It passes only when the part is in the schematic with another code."""
    try:
        fitted = {c.get("ref"): next((f.text for f in c.iter("field") if f.get("name") == "LCSC"), None) for c in ElementTree.parse(path).iter("comp")}
    except (OSError, ElementTree.ParseError):
        fitted = {}
    for (ref, code), fault in FAULTS.items():
        now = fitted.get(ref)
        rel.add(f"Known fault: {ref}", "part in the schematic", 0 if now else "missing", bool(now) and now != code,
                f"{code}: {fault}" if now == code else f"now {now}" if now else f"{ref} or its code not found")


def text_sum(words):
    """Checksum of an item's wording. The box and the spacing do not count."""
    return hashlib.sha256(" ".join(words.split()).encode()).hexdigest()[:10]


def checklist(rel, text):
    """Sort every item of the checklist: ticked by hand, proven or failed by rows of this run, or open. Fails when it cannot be read."""
    items = ITEM.findall(text)
    ids = [i for _, i, _ in items]
    boxes = len(re.findall(r"^\s*[-*] \[.\]", text, re.M))
    if not items or len(set(ids)) != len(ids) or boxes != len(items):
        rel.add("Checklist read", "docs/rescope/CHECKLIST.md", "-", False, f"{len(items)} items, {boxes} boxes, twice: {', '.join(sorted({i for i in ids if ids.count(i) > 1})) or 'none'}")
    proven, failed, left = [], [], []
    for box, item, words in items:
        if box == "x":
            continue
        known, patterns = PROVES.get(item, ("", []))
        rows = [[r for r in rel.rows if fnmatch(r.item, pattern)] for pattern in patterns]
        if known and known != text_sum(words):
            left.append((item, f"**proof to be confirmed**: the text changed since its rows were chosen ({', '.join(patterns)}), its sum is now {text_sum(words)}"))
        elif rows and all(rows) and all(r.ok or r.why or r.ok is None and "not asked" not in r.result for group in rows for r in group):
            proven.append(item)
        elif rows and any(r.ok is False for group in rows for r in group):
            failed.append(item)
        else:
            words = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", words).strip()
            left.append((item, words[:150] + (" ..." if len(words) > 150 else "")))
    rel.open = [i for i, _ in left]
    rel.checklist = ["## Checklist", "", f"Ticked in docs/rescope/CHECKLIST.md, not repeated here: {sum(b == 'x' for b, *_ in items)} items.",
                     f"Proven by rows of this run: {', '.join(proven) or 'none'}.", f"Their rows fail: {', '.join(failed) or 'none'}.", "",
                     f"**Open, not proven by this script: {len(left)} items**", "", *(f"- {i} {words}" for i, words in left)]


def tail(text, n=3):
    """The first lines marked FAIL and the last ones that say something. Of a JSON report, its verdict fields."""
    try:
        data = json.loads(text)
        if isinstance(data, dict):
            flat = {k: v for k, v in data.items() if isinstance(v, (str, int, float, bool)) and "sha" not in k}
            return ", ".join(f"{k} {v}" for k, v in flat.items())[:400] or f"{len(text)} characters of JSON"
    except ValueError:
        pass
    lines = [line.strip() for line in text.splitlines() if re.search(r"\w", line)]
    bad = [line for line in lines[:-n] if re.match(r"(FAIL|ERROR)\b", line)]
    return " / ".join(bad[:n] + lines[-n:])


# ---------------------------------------------------------------- readers of reports

def erc(path):
    def judge(code, _):
        data = json.loads(path.read_text())
        found = [v for s in data["sheets"] for v in s["violations"]]
        return [("ERC", code == 0 and not found and len(data["sheets"]) == SHEETS, f"{len(found)} findings on {len(data['sheets'])} of {SHEETS} sheets"),
                ("ERC: no check switched off", code == 0 and not data["ignored_checks"], names(data["ignored_checks"], "key"))]
    return judge


def names(rows, key="type"):
    count = {}
    for r in rows:
        count[r.get(key, "?")] = count.get(r.get(key, "?"), 0) + 1
    return f"{len(rows)}" + (": " + ", ".join(f"{k} {n}" for k, n in sorted(count.items())) if rows else "")


def drc(path, label):
    def judge(code, _):
        data = json.loads(path.read_text())
        return [(f"DRC {label}, all severities", code == 0 and not data["violations"], names(data["violations"])),
                (f"Schematic parity {label}", code == 0 and not data["schematic_parity"], names(data["schematic_parity"])),
                (f"Unconnected {label}", code == 0 and not data["unconnected_items"], names(data["unconnected_items"])),
                (f"DRC {label}: no check switched off", code == 0 and not data["ignored_checks"], names(data["ignored_checks"], "key"))]
    return judge


def gates(expected, online, answers=None):
    """One row per gate of the registry. A gate that did not run, was skipped or crashed has not passed.
    answers: rescope/answers.py, which knows the accepted waivers and the demonstrated wrong results. What it answers is counted in the row."""
    from rescope.answers import left

    def judge(_, text):
        seen = {r["id"]: r for r in json.loads(text)["results"]}
        rows = []
        for gate in sorted(set(expected) | set(seen)):
            if gate in JUDGED or gate in ONLINE and gate not in seen:
                continue
            if gate in NOT_OURS:
                rows.append((f"Gate {gate}", None, NOT_OURS[gate]))
            elif gate not in seen:
                rows.append((f"Gate {gate}", False, "did not run"))
            else:
                r = seen[gate]
                stand, gone = left(gate, r["findings"], answers or (lambda *_: None))
                bad = [f["message"] for f in stand]
                note = [f["message"] for f in r["findings"] if f["severity"] != "error"]
                text = f"{r['status']}, {len(bad)} errors" + (f" left, {len(gone)} answered ({'; '.join(gone)})" if gone else "") + ". " + "; ".join((bad or note)[:3])
                if gate in INFORMATION and r["status"] != "ERROR":  # a gate that crashed gives no result to show
                    rows.append((f"Gate {gate}", None, text.replace("PASS, 0 errors.", "nothing found."), INFORMATION[gate]))
                else:
                    rows.append((f"Gate {gate}", (r["status"] in ("PASS", "WARN") or r["status"] == "FAIL" and bool(gone)) and not bad, text))
        return rows or [("Gates", False, "no gate ran")]
    return judge


def suite(_, text):
    """pytest: a test that fails, breaks or is skipped has not passed."""
    last = next((line for line in reversed(text.splitlines()) if re.search(r"\d+ (passed|failed|error)", line)), "")
    count = {k.rstrip("s"): int(n) for n, k in re.findall(r"(\d+) (passed|failed|errors?|skipped|xfailed|xpassed|deselected)", last)}
    failing = re.findall(r"^(?:FAILED|ERROR) (\S+)", text, re.M)
    ok = count.get("passed", 0) > 0 and set(count) == {"passed"} and _ == 0
    return ok, last.strip("= ") + (". " + ", ".join(failing[:15]) if failing else "") if last else "no test result"


def packaged(code, text):
    rows = [(f"Package: {m[2]}", m[1] == "PASS", m[3]) for m in re.finditer(r"^(PASS|FAIL)  ([^:]+): (.*)$", text, re.M)]
    if len(rows) < PACKAGE_ROWS or code != int(any(not ok for _, ok, _ in rows)):
        rows.append(("Package: complete report", False, f"{len(rows)} checks reported, exit {code}"))
    return rows


def verdict(code, text):
    """Tools that print one line PASS or FAIL with the failed rows. OpenCASCADE may write its own messages after it, so the line is looked for.
    Exit 0 and exactly one PASS are both needed: a tool that stops early has printed none."""
    said = [line for line in text.splitlines() if line == "PASS" or line.startswith("FAIL ")]
    if len(said) != 1:
        return False, f"{len(said)} verdict lines, exit {code}. {tail(text)}"
    return code == 0 and said[0] == "PASS", said[0] if (code == 0) == (said[0] == "PASS") else f"exit {code} does not fit the line {said[0][:200]}"


# ---------------------------------------------------------------- steps

def pipeline(rea, version, commit):
    """Problems of the rea-hardware checkout. Its PIPELINE_VERSION is not bumped with every release, so the commit is what counts."""
    if (version, commit) != PIN:
        yield f"asked for {version} {commit[:12]}, the project is pinned to {PIN[0]} {PIN[1][:12]}. This run cannot pass"
    git = ["git", "-C", str(rea)]
    head = subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True)
    top = subprocess.run([*git, "rev-parse", "--show-toplevel"], capture_output=True, text=True)
    if head.returncode or Path(top.stdout.strip()).resolve() != Path(rea).resolve():
        yield f"{rea} is not a git checkout"
        return
    if head.stdout.strip() != commit:
        yield f"at commit {head.stdout.strip()[:12]}, pinned is {commit[:12]}"
    if len(commit) != 40:
        yield "give the full commit"
    dirty = subprocess.run([*git, "status", "--porcelain", "--", "src"], capture_output=True, text=True).stdout.strip()
    if dirty:
        yield f"local changes: {', '.join(dirty.split()[1::2][:5])}"
    try:
        found = re.findall(r"^## (v\d+)\b", (Path(rea) / "EXPERIMENTS.md").read_text(), re.M)
    except OSError:
        found = []
    last = max(found, key=lambda v: int(v[1:]), default="none")
    if last != version:
        yield f"newest version in EXPERIMENTS.md is {last}, pinned is {version}"
    code = "import rea_hardware, sys; print(rea_hardware.__file__)"
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env={**os.environ, "PYTHONPATH": f"{rea}/src"}, cwd="/")
    if not run.stdout.startswith(f"{rea}/src/"):
        yield f"Python imports rea_hardware from {run.stdout.strip() or 'nowhere'}"


RECORD = ["SHA256SUMS", "check_pins.py", "logs", "tests", "BRINGUP.md", "README.md"]   # firmware files that do not go into the image
HOST_TOOL = "sunxi-fel"                                                                     # runs on the build computer
UBOOT_FILES = ["drivers/power/axp_spl.c", "arch/arm/mach-sunxi/dram_timings/h616_ddr3_1333.c"]
PINCTRL = ["drivers/pinctrl/sunxi/pinctrl-sun50i-h616.c", "drivers/pinctrl/sunxi/pinctrl-sun50i-h616-r.c"]


def git(folder, *args):
    run = subprocess.run(["git", "-C", str(folder), *args], capture_output=True, text=True)
    if run.returncode:
        raise ValueError(f"git {args[0]}: {(run.stderr.strip().splitlines() or ['failed'])[-1]}")
    return run.stdout


def sums(path):
    """{file: sha256} of a SHA256SUMS file."""
    rows = dict(reversed(line.split()) for line in Path(path).read_text().splitlines() if line.strip())
    if not rows:
        raise ValueError(f"{Path(path).name} is empty")
    return rows


def other_image(root, out):
    """What keeps the outputs of a build from being the image of this commit."""
    want = sums(root / "firmware/SHA256SUMS")
    for name, digest in want.items():
        path = out / name
        if name == HOST_TOOL:
            continue
        if not path.is_file():
            yield f"{name} is missing"
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            yield f"{name} is not the recorded one"
    # The record has to be made after the last change of a source
    source = git(root, "log", "-1", "--format=%H", "--", "firmware", *(f":!firmware/{n}" for n in RECORD)).strip()
    record = git(root, "log", "-1", "--format=%H", "--", "firmware/SHA256SUMS").strip()
    if not source or not record or subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", source, record]).returncode:
        yield f"firmware sources changed in {source[:12] or 'no commit'}, after firmware/SHA256SUMS ({record[:12] or 'no commit'})"


def pinned_sources(root, build, to):
    """The upstream files the pin check reads, taken from the pinned commits, U-Boot with our patches."""
    pins = dict(line.split("=", 1) for line in (root / "firmware/versions.env").read_text().splitlines() if re.match(r"[A-Z_]+=", line))
    for name, files in (("u-boot", UBOOT_FILES), ("linux", PINCTRL)):
        commit = pins["UBOOT_COMMIT" if name == "u-boot" else "LINUX_COMMIT"]
        for file in files:
            path = to / name / file
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(git(build / "src" / name, "show", f"{commit}:{file}"))
    for patch in sorted((root / "firmware/u-boot/patches").glob("*.patch")):
        only = [f"--include={f}" for f in UBOOT_FILES]
        subprocess.run(["git", "apply", *only, str(patch)], cwd=to / "u-boot", check=True, capture_output=True, env={**os.environ, "GIT_CEILING_DIRECTORIES": str(to)})


def firmware_test(code, text):
    """test_image.sh and test_qemu.sh print one line PASS or FAIL per point."""
    good, bad = (re.findall(rf"^{w}  (.+)$", text, re.M) for w in ("PASS", "FAIL"))
    return code == 0 and bool(good) and not bad, f"{len(good)} passed, {len(bad)} failed" + (": " + ", ".join(bad[:5]) if bad else "")


def firmware(rel, build, full, out):
    root, fw = rel.root, rel.root / "firmware"
    if not build:
        rel.add("Firmware pin check", "python firmware/check_pins.py", "missing", False, "needs --firmware-build")
        return
    build = Path(build).resolve()
    rel.hide.append((str(build), "<fw>"))
    if full:
        rel.run("Firmware build", ["bash", fw / "build.sh"], timeout=7200, env={"TAU_BUILD_DIR": str(build)})
        rel.run("Firmware pin check, mutation tests", ["bash", fw / "tests/test_check_pins.sh"], timeout=3600, env={"TAU_BUILD_DIR": str(build)})
        out = fw / "out"
    else:
        rel.add("Firmware build", "bash firmware/build.sh", "-", None, "not asked for (--firmware)")
    if not out:
        rel.add("Firmware is the recorded one", "compare firmware/SHA256SUMS", "missing", False, "needs --firmware or --firmware-out")
        return
    out = Path(out).resolve()
    rel.hide.append((str(out), "<fw-out>"))
    scratch = rel.out / "firmware-tests"
    scratch.mkdir()
    try:
        other = list(other_image(root, out))
    except (OSError, ValueError, TypeError) as exc:
        other = [str(exc)]
    rel.add("Firmware is the recorded one", "compare firmware/SHA256SUMS", "-", not other, "; ".join(other) or "same checksums, no source changed since")
    rel.tool("firmware/tests/check_built_limits.py", [out], item="Firmware limits in the built image", judge=verdict)
    for script, what in (("test_image.sh", "The SD image holds the built files"), ("test_qemu.sh", "Kernel and root file system start in QEMU")):
        rel.run(what, ["bash", fw / "tests" / script], timeout=3600, env={"TAU_OUT_DIR": str(out), "TMPDIR": str(scratch)}, judge=firmware_test)
    to = rel.out / "firmware-check"
    try:
        dtc = next((p for p in (build / "obj/u-boot/scripts/dtc/dtc", build / "hosttools/bin/dtc", Path(shutil.which("dtc") or "/none")) if p.is_file()), None)
        if not dtc:
            raise ValueError("no dtc in the firmware build directory or on the PATH")
        pinned_sources(root, build, to)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        rel.add("Firmware pin check", "python firmware/check_pins.py", "missing", False, f"no pinned sources: {exc}")
        return
    rel.tool("firmware/check_pins.py", ["--sch", root / SCH, "--dtb", out / "sun50i-h616-tau-zero.uboot.dtb", "--linux-dtb", out / "sun50i-h616-tau-zero.linux.dtb",
                                        "--dtc", dtc, "--defconfig", fw / "u-boot/configs/tau-zero_defconfig", "--dot-config", out / "u-boot.config",
                                        "--axp-spl", to / "u-boot" / UBOOT_FILES[0], "--dram-timing", to / "u-boot" / UBOOT_FILES[1],
                                        *(a for f in PINCTRL for a in ("--pinctrl", to / "linux" / f)), "--boot-cmd", fw / "boot/boot.cmd",
                                        "--reference-ddr", fw / "data/ref_h616_ddr3_map.csv", "--workdir", to],
             item="Firmware pin check", judge=lambda code, text: (code == 0 and "check_pins.py: PASSED" in text, tail(text)))


def published(root, fab):
    """Is fab/ in the commit the package just made? Yields what differs. The STEP file may be published outside git."""
    made = sums(fab / "SHA256SUMS")
    ours = root / "fab"
    if not (ours / "SHA256SUMS").is_file() or (ours / "SHA256SUMS").read_bytes() != (fab / "SHA256SUMS").read_bytes():
        yield "fab/SHA256SUMS is not that of this export"
    for name, digest in made.items():
        path = ours / name
        if not path.is_file():
            if path.suffix != ".step":
                yield f"fab/{name} is missing"
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            yield f"fab/{name} is another file"
    for path in sorted(ours.iterdir()):
        if path.suffix in (".zip", ".csv", ".step", ".pdf") and path.name not in made:
            yield f"fab/{path.name} does not belong to this export"


GATE = """import json, sys, check_design as c
from pathlib import Path
from rea_hardware.gates import format_report, run_gates
report = run_gates(c.ROOT, only=[sys.argv[1]], offline=True)
print(format_report(report))
result, = report["results"]
gone, left = c.missing(result["metrics"]), c.uncleared(result, c.Splitter(c.ROOT))
Path(sys.argv[2]).write_text(json.dumps(left))
print(f"{len(left)} open errors, {len(gone)} measurements missing" + (f": {gone}" if gone else "") + (f". First: {left[0]}" if left else ""))
sys.exit(bool(gone or left))
"""


LEFT = """import json, check_design as c
from rea_hardware.gates import run_gates
result, = run_gates(c.ROOT, only=["board.critical"], offline=True)["results"]
print(json.dumps(dict(missing=c.missing(result["metrics"]), left=c.uncleared(result, c.Splitter(c.ROOT)))))
"""


def heat_table(root, text, least, lists=False, heads=()):
    """The table rows (and the list lines) that a heat calculation prints for this board stand word for word in section 5d of TABLES.md."""
    lines = [line.strip() for line in text.splitlines() if line.startswith(("| ", "- ") if lists else "| ")]
    if len(lines) < least:
        return False, f"{len(lines)} lines, at least {least} wanted. {tail(text)}"
    if gone := [h for h in heads if not any(line.startswith(f"| {h}") for line in lines)]:
        return False, f"table missing: {', '.join(gone)}"
    section = re.search(r"^### 5d\..*?(?=^#{1,3} )", (root / "docs/fab/electrical/TABLES.md").read_text(), re.M | re.S)
    there = {line.strip() for line in section[0].splitlines()} if section else set()
    lost = [line for line in lines if line not in there]
    return not lost, f"{len(lost)} of {len(lines)} lines are not in TABLES.md 5d, first: {lost[0][:200]}" if lost else f"{len(lines)} lines, all as in TABLES.md 5d"


def x5r_parts(sch):
    """Every fitted X5R capacitor of the schematic, by the maker's data in derating.py. A part without data is an error."""
    from rescope import derating

    kinds = {ref: kind for refs, *_, kind, _, _, _, _ in derating.capacitors(derating.parts(sch)) for ref in refs}
    if unknown := sorted(ref for ref, kind in kinds.items() if kind == "?"):
        raise ValueError(f"no maker's data for {', '.join(unknown)}")
    return sorted(ref for ref, kind in kinds.items() if kind == "X5R")


# The four tables of cooling.py by the start of their headings. Without a list of capacitors it leaves the last one out and still exits 0
COOLING = "U3, junction", "Heatsink, 25 C air", "Air at which U1 reaches", "Heatsink on U1, middle"


def calculations(rel):
    """The long calculations on the board's copper: time left for the memory, hottest supply copper, temperature of the parts. Some 45 minutes."""
    board, one = ROOT / PCB, {"OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "PYTHON": sys.executable}
    mark = hashlib.md5(board.read_bytes()).hexdigest()

    def of_this(judge):
        return lambda code, text: judge(text) if code == 0 and f"md5 {mark[:8]}" in text else (False, f"exit {code}, {'not of this board, ' * (f'md5 {mark[:8]}' not in text)}{tail(text)}")

    rel.run("Memory timing, time left", ["bash", ROOT / "tools/rescope/ddr_gate.sh", board, rel.out / "ddr"], timeout=7200, env=one,
            judge=of_this(lambda text: (tail(text, 1).startswith(f"DDR GATE PASS, board md5 {mark}"), tail(text, 1))))
    rel.run("SD card and radio bus, timing", ["bash", ROOT / "tools/rescope/serial_timing/run.sh", board, rel.out / "serial"], timeout=7200, env=one,
            judge=of_this(lambda text: (tail(text, 1) == f"SERIAL TIMING DONE, board md5 {mark}", "figures only, judged in the next row")))
    rel.tool("tools/rescope/owner_bounds.py", [board, rel.out / "ddr", rel.out / "serial"], item=BOUNDED, timeout=7200, env=one,
             judge=of_this(lambda text: (tail(text, 1) == f"OWNER BOUNDS kept, board md5 {mark}", tail(text, 1))))
    rel.tool("tools/rescope/necks.py", [board], item="Temperature of the supply copper", timeout=7200, env=one,
             judge=of_this(lambda text: ("PASS all copper" in text, tail(text, 1))))
    heat = rel.tool("tools/rescope/field.py", [board], item="Temperature map", timeout=7200, env=one, judge=of_this(lambda text: heat_table(ROOT, text, 14, lists=True)))
    try:
        parts = x5r_parts(ROOT / SCH)
    except Exception as exc:  # noqa: BLE001 - without the list nothing is known about them
        rel.add("Temperature of the X5R capacitors", "field.py --lands, cooling.py", "missing", False, exc)
        return
    rel.tool("tools/rescope/cooling.py", [board, ",".join(parts)], item="Temperature with heatsinks and other air", timeout=7200, env=one,
             judge=of_this(lambda text: heat_table(ROOT, text, 26, heads=COOLING)))
    lands = rel.tool("tools/rescope/field.py", [board, "--lands", ",".join(parts)], item="Temperature of the X5R capacitors", timeout=7200, env=one,
                     judge=of_this(lambda text: heat_table(ROOT, text, len(parts) + 1)))
    files = rel.out / "heat"
    files.mkdir()
    (files / "map.txt").write_text(heat)
    (files / "lands.txt").write_text(lands)
    rel.tool("tools/rescope/heat_list.py", [mark[:8], files / "map.txt", files / "lands.txt"], item="README names every condition above a limit")
    now = hashlib.md5(board.read_bytes()).hexdigest()
    rel.add("Calculations are of this board", "md5sum", "-", now == mark, mark if now == mark else f"{mark} before, {now} after")


def refill(rel, base):
    """Refill the zones of the clone, keep everything else. The other checks then see the board that is plotted."""
    import review_package
    from rea_hardware import kicad

    kept = rel.out / "committed.kicad_pcb"
    shutil.copy2(rel.root / PCB, kept)
    try:
        kicad.refill_zones(kicad.find_project(rel.root))
        bad = list(review_package.refill_changes(kept, rel.root / PCB))
    except Exception as exc:  # noqa: BLE001 - a refill that breaks is a failed row
        bad = [f"{type(exc).__name__}: {exc}"]
    rel.add("Copper kept, zones refilled", "kicad-cli pcb drc --refill-zones --save-board", "-", not bad, "; ".join(bad) or f"{base}, and the refill changed nothing")


def inside(args):
    """All checks, run by the script of the clone."""
    sys.path.insert(0, str(ROOT / "tools"))
    rel = Release(ROOT, args.out, args.rea)
    rel.hide.insert(0, (str(args.source), "<source>"))
    head = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    problems = list(pipeline(args.rea, args.rea_version, args.rea_commit))
    rel.add("rea-hardware is the pinned version", f"git rev-parse HEAD, want {args.rea_version} {args.rea_commit[:7]}", "-", not problems, "; ".join(problems) or "at the pin, no local changes")
    version = subprocess.run(["kicad-cli", "version"], capture_output=True, text=True).stdout.strip() if shutil.which("kicad-cli") else "missing"
    rel.add("KiCad 10", "kicad-cli version", "-", version.startswith("10."), version)
    refill(rel, f"commit {head[:12]}")
    parts = rel.out / "parts.xml"
    rel.launch("Parts of the schematic", ["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", parts, ROOT / SCH])
    known_faults(rel, parts)
    digest = hashlib.sha256((ROOT / PCB).read_bytes()).hexdigest()

    reports = rel.out / "reports"
    reports.mkdir()
    full = ["--severity-all", "--format", "json", "-o"]
    rel.run("ERC", ["kicad-cli", "sch", "erc", *full, reports / "erc.json", ROOT / SCH], erc(reports / "erc.json"))
    for label, extra in (("saved", []), ("refilled", ["--refill-zones"])):
        rel.run(f"DRC {label}", ["kicad-cli", "pcb", "drc", "--schematic-parity", *extra, *full, reports / f"{label}.json", ROOT / PCB], drc(reports / f"{label}.json", label))
    rel.tool("tools/check_kicad.py", item="check_kicad.py: rules, exclusions and severities", silent=True)

    try:
        import check_design
        extra = [" ".join(a) for a in check_design.AUDITS if " ".join(a) not in AUDITS]
    except Exception as exc:  # noqa: BLE001
        extra = []
        rel.add("List of audits in check_design.py", "import check_design", "missing", False, exc)
    for line in AUDITS + extra + STUDIES:
        script, *rest = line.split()
        rel.tool(f"tools/{script}", rest, silent=script in SILENT)
    calculations(rel)
    for name in REVIEWS:
        if (ROOT / "rea" / name).is_file():       # the gates compare its digest with the design, so an old review does not pass
            (ROOT / "build/rea").mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "rea" / name, ROOT / "build/rea" / name)
    rel.tool("tools/rescope/impedance_table.py", [ROOT / PCB, reports / "impedance-table.txt"], item="Impedance table")
    rel.tool("tools/hard_constraints.py", ["--write", reports / "hard-constraints.md"], item="Hard constraints", judge=verdict)
    rel.tool("tools/mechanical_check.py", ["--write", reports / "mechanical.md"], item="3D check", judge=verdict)

    from rescope.answers import Answers, jlc_stock
    listing = "from rea_hardware.gates import select; print(*select())"
    known = subprocess.run([sys.executable, "-c", listing], capture_output=True, text=True).stdout.split()
    rel.run("Gates", [sys.executable, "-m", "rea_hardware", "gates", "--offline", "--json", "--only", ",".join(g for g in known if g not in {*ONLINE, *JUDGED, *NOT_OURS}), "."],
            gates(known, args.online, Answers(ROOT)))
    for gate in sorted(JUDGED):
        left = rel.out / f"{gate}.left.json"
        rel.run(f"Gate {gate}", [sys.executable, "-c", GATE, gate, left], silent=False)
        rel.rows[-1].command = f"tools/check_design.py, gate {gate}"
        read_left(rel, gate, left)
    if args.online:
        rel.run("Gates online", [sys.executable, "-m", "rea_hardware", "gates", "--json", "--only", ",".join(sorted(ONLINE)), "."],
                lambda c, t: gates(ONLINE, True, jlc_stock(ROOT / "build/rea/parts.json"))(c, t))
    else:
        for gate in sorted(ONLINE):
            rel.add(f"Gate {gate}", "rea-hw gates --only " + gate, "missing", False, "not measured, needs --online")
    firmware(rel, args.firmware_build, args.firmware, args.firmware_out)
    rel.run("Test suite", [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tools"], suite, timeout=21600)

    rel.tool("tools/review_package.py", [rel.out / "package"], item="Package", judge=packaged)
    fab = rel.out / "package/fab"
    rel.tool("tools/rescope/board_mm.py", [ROOT / PCB, "--zip", fab / f"{SLUG}-gerbers.zip", "--files"], item="Thickness and build in board and fab files")
    try:
        other = list(published(ROOT, fab))
    except OSError as exc:
        other = [f"no package: {exc.strerror}"]
    rel.add("fab/ in the commit is this export", "compare SHA256SUMS", "-", not other, "; ".join(other) or "same checksums")
    dirty = subprocess.run(["git", "-C", str(ROOT), "status", "--porcelain"], capture_output=True, text=True).stdout.split("\n")
    dirty = [d[3:] for d in dirty if d.strip() and d[3:] != PCB]
    if hashlib.sha256((ROOT / PCB).read_bytes()).hexdigest() != digest:
        dirty.append(PCB)
    rel.add("No check changed a file of the commit", "git status", "-", not dirty, ", ".join(dirty) or "clean")
    head = [f"Commit `{head}`. Board sha256 after the refill `{digest}`.", f"Pipeline {args.rea_version} `{args.rea_commit[:12]}`, KiCad {version}."]
    if not args.firmware:
        head.append("The firmware was not built in this run.")
    try:
        checklist(rel, (ROOT / "docs/rescope/CHECKLIST.md").read_text())
    except OSError as exc:
        rel.add("Checklist read", "docs/rescope/CHECKLIST.md", "missing", False, exc)
    by_hand(rel)
    passed = rel.write(head)
    print(f"{len(rel.open)} open checklist items are not proven by this script: {', '.join(rel.open)}")
    return 0 if passed else 1


def mirror(spec):
    """Layout M: GND on In2 and In4, DRAM supply on In1. The committed spec has them the other way round."""
    planes = {"In1.Cu: GND": "In4.Cu: GND", "In3.Cu: GND": "In2.Cu: GND", "In4.Cu: +1V35_VCC_DRAM": "In1.Cu: +1V35_VCC_DRAM"}
    for old, new in planes.items():
        spec, n = re.subn(rf"^( +){re.escape(old)}$", lambda m: f"{m[1]}@{new}", spec, flags=re.M)
        if n != 1:
            raise SystemExit(f"rea/spec.yaml has {n} lines '{old}', wanted 1: --layout m does not know this spec")
    return spec.replace("@In", "In")


def fit_profiles(rel, lost):
    """Bring the records that follow from the placement in line with the board: faces, pin 1 dots, and what rea/critical.json takes from the
    board (plane order, antenna window, plane paths). The committed ones belong to the committed board, so on the other layout the gates
    looked for ground on the signal layer. Limits do not come from the board, and limits.py judges the new file. Returns what was stale."""
    was = []
    for script in ("sync_profiles.py", "make_critical.py"):
        path = ROOT / "tools/rescope" / script
        code, out, err = rel.launch(f"{script} check", [sys.executable, path, "--check"])
        if code == 0:
            continue
        was += re.findall(r"^stale: (.+)$", out, re.M)
        code, out, err = rel.launch(f"{script} write", [sys.executable, path])
        if code != 0:
            lost[f"Records of this board, {script}"] = tail(err) or f"exit {code}"
    return was


def base(args):
    """Check an unfinished layout. Run by the script of the clone, which already has the board."""
    import layout_report as lr
    import review_package
    from rea_hardware import kicad, routing

    print(lr.NOT_PROOF, flush=True)
    rel = Release(ROOT, args.out, args.rea, [(str(args.source), "<source>")])
    checks, lost, pcb = [], {}, ROOT / PCB
    note = list(pipeline(args.rea, args.rea_version, args.rea_commit))
    if note:
        lost["rea-hardware is the pinned version"] = "; ".join(note)
    digest = hashlib.md5(pcb.read_bytes()).hexdigest()
    if args.layout == "m":
        spec = ROOT / "rea/spec.yaml"
        spec.write_text(mirror(spec.read_text()))
    kept = rel.out / "given.kicad_pcb"
    shutil.copy2(pcb, kept)
    try:
        kicad.refill_zones(kicad.find_project(ROOT))
        changed = "; ".join(review_package.refill_changes(kept, pcb)) or "the saved fills were current"
    except Exception as exc:  # noqa: BLE001
        changed = "failed"
        lost["Refill of the zones"] = f"{type(exc).__name__}: {exc}"
    own = [f"{e}: the board's own, not the committed one" for e in ("kicad_pro", "kicad_dru")
           if subprocess.run(["git", "-C", str(ROOT), "diff", "--quiet", "--", f"hardware/{SLUG}.{e}"]).returncode]
    head = [f"Board `{args.board.name}`, md5 `{digest}`, layout {args.layout.upper()}, checked with commit `{git(ROOT, 'rev-parse', 'HEAD')[:12]}`.",
            f"Zones refilled: {changed}." + (f" Rules: {'; '.join(own)}." if own else "")]
    if was := fit_profiles(rel, lost):
        head.append(f"**The records in rea/ belong to another placement and were written anew in the copy only:** {'; '.join(was)}. Commit them with the layout.")

    drc_file = rel.out / "drc.json"
    code, _, err = rel.launch("DRC", ["kicad-cli", "pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json", "-o", drc_file, pcb])
    if code != 0 or not drc_file.is_file():
        raise SystemExit(f"No DRC report, nothing can be sorted: {tail(err)}")
    data = json.loads(drc_file.read_text())
    state = lr.State(data, routing.load(pcb).pads)

    def note_check(name, texts, kinds=None):
        check = lr.Check(name)
        for text in texts:
            kind, text = text if kinds else ("other" if name in lr.OTHER else state.cause(text), text)
            check.add(kind, rel.clean(text))
        checks.append(check)
        print(f"{name}: " + (", ".join(f"{n} {k}" for k, n in check.count.items() if n) or "no findings"), flush=True)

    note_check("DRC and parity", lr.drc_findings(data, state), kinds=True)
    if data["schematic_parity"]:
        head.append(f"**Board and schematic differ in {len(data['schematic_parity'])} places. Update the board from the schematic first:** findings on the nets and parts "
                    f"concerned count as faults, open track or not ({', '.join(sorted(state.old_nets)) or 'no nets'}; {', '.join(sorted(state.old_refs)[:12]) or 'no parts'}).")
    if data["ignored_checks"]:
        lost["DRC checks switched off"] = names(data["ignored_checks"], "key")
    for line in lr.TOOLS:
        script, *rest = line.split()
        item, path = Path(script).name, ROOT / "tools" / script
        if not path.is_file():
            lost[item] = "not in the commit"
            continue
        code, out, err = rel.launch(item, [sys.executable, path, *rest])
        if not isinstance(code, int) or code < 0 or (code == 0 and not out.strip() and script not in {*SILENT, "check_kicad.py"}):
            lost[item] = tail(err) or f"exit {code}, no output"
        else:
            note_check(item, lr.messages(code, out, err))
    table = rel.out / "impedance-table.txt"
    code, out, err = rel.launch("Impedance table", [sys.executable, ROOT / "tools/rescope/impedance_table.py", pcb, table, "--draft"])
    if not (found := re.search(r"(\d+) rows, (\d+) nets missing, (\d+) with an open connection", out)):
        lost["Impedance table"] = tail(err) or f"exit {code}, no table"
    else:
        note_check("Impedance table", [("open", f"{found[2]} controlled nets without track, {found[3]} with an open connection")] * (found[2] != "0" or found[3] != "0")
                   + [("fault", m) for m in lr.messages(code, "", err)], kinds=True)

    listing = "from rea_hardware.gates import select; print(*select())"
    known = subprocess.run([sys.executable, "-c", listing], capture_output=True, text=True).stdout.split()
    wanted = [g for g in known if (g.startswith("board.") or g in lr.GATES_TOO) and g not in lr.GATES_NOT]
    code, out, err = rel.launch("Gates", [sys.executable, "-m", "rea_hardware", "gates", "--offline", "--json", "--only", ",".join(wanted), "."])
    try:
        seen = {g["id"]: g for g in json.loads(out)["results"]}
    except (ValueError, KeyError):
        seen = {}
    from rescope.answers import Answers, left  # not at the top: it needs the pinned pipeline, and the lines above say when it is another one
    answers, answered = Answers(ROOT), []
    for gate in wanted or ["board"]:
        g = seen.get(gate)
        if not g or g["status"] in ("ERROR", "SKIP"):
            lost[f"Gate {gate}"] = "did not run" if not g else f"{g['status']}: " + "; ".join(f["message"] for f in g["findings"])[:200]
        else:
            stand, gone = left(gate, g["findings"], answers)
            answered += [f"{gate}: {text}" for text in gone]
            note_check(f"Gate {gate}", [f"{f['message']} {f.get('where') or ''}".strip() for f in stand])
    if answered:
        head.append(f"{len(answered)} findings of the gates do not stand, by tools/rescope/answers.py: {'; '.join(answered)}.")
    code, out, err = rel.launch("Gate board.critical", [sys.executable, "-c", LEFT])
    try:
        rows = json.loads(out.splitlines()[-1])
        if rows["missing"]:
            lost["Gate board.critical, measurements"] = ", ".join(rows["missing"])
        note_check("Gate board.critical", [f"{message} {where}".strip() for where, message in rows["left"]])
    except (ValueError, KeyError, IndexError):
        lost["Gate board.critical"] = tail(err) or f"exit {code}, no output"
    if args.no_tests:
        head.append("The layout tests of pytest were left out (--no-tests).")
    else:
        xml = rel.out / "tests.xml"
        code, out, err = rel.launch("Layout tests", [sys.executable, "-m", "pytest", "-vv", "-p", "no:cacheprovider", "--tb=short", f"--junitxml={xml}",
                                                     *(ROOT / "tools" / t for t in lr.TESTS)], timeout=7200)
        try:
            cases = lr.pytest_findings(xml)
        except (OSError, ValueError, SyntaxError):  # ElementTree's ParseError is a SyntaxError
            cases = {}
        if not cases or code not in (0, 1):
            lost["Layout tests"] = tail(out) or f"exit {code}, no report"
        for name, texts in cases.items():
            if texts:
                note_check(name, texts)
        head.append(f"{len(cases)} layout tests of pytest, {sum(not t for t in cases.values())} without a finding.")
    text, total = lr.report(checks, lost, head)
    text = rel.clean(text)
    (rel.out / "LAYOUT.md").write_text(text)
    (rel.out / "layout.json").write_text(json.dumps(dict(release_proof=False, board_md5=digest, layout=args.layout, total=total, lost=lost,
                                                         checks=[asdict(c) for c in checks]), indent=1) + "\n")
    print("\n" + text + "\n" + lr.NOT_PROOF)
    return lr.code_of(total, lost)


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("--rea", type=Path, required=True, help="rea-hardware checkout")
    cli.add_argument("--rea-version", default=PIN[0])
    cli.add_argument("--rea-commit", default=PIN[1])
    cli.add_argument("--out", type=Path, required=True, help="new directory outside the repository")
    cli.add_argument("--commit", default="HEAD")
    cli.add_argument("--firmware-build", type=Path, help="build directory of firmware/build.sh")
    cli.add_argument("--firmware", action="store_true", help="build the boot image too")
    cli.add_argument("--firmware-out", type=Path, help="outputs of an earlier build of the same firmware sources")
    cli.add_argument("--online", action="store_true", help="ask the public parts search for every BOM line")
    cli.add_argument("--base", action="store_true", help="check an unfinished layout, never a release proof")
    cli.add_argument("--board", type=Path, help="with --base: the .kicad_pcb file")
    cli.add_argument("--layout", choices=("m", "d"), help="with --base: m has mirrored plane layers")
    cli.add_argument("--no-tests", action="store_true", help="with --base: leave out the tests of pytest")
    cli.add_argument("--inside", action="store_true", help=argparse.SUPPRESS)
    cli.add_argument("--source", type=Path, default=ROOT, help=argparse.SUPPRESS)
    args = cli.parse_args()
    one_thread.use()
    args.rea, args.out = args.rea.resolve(), args.out.resolve()
    if args.base != bool(args.board) or args.base != bool(args.layout) or args.no_tests and not args.base:
        cli.error("--base, --board and --layout belong together, and --no-tests to them")
    if args.base and (args.firmware or args.online or args.firmware_out):
        cli.error("--base builds and asks nothing")
    if args.inside:
        return base(args) if args.base else inside(args)
    if args.base and not args.board.is_file():
        cli.error(f"{args.board} is not there")
    if args.out.is_relative_to(ROOT):
        cli.error("--out must be outside the repository")
    args.out.mkdir(parents=True, exist_ok=False)
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--verify", f"{args.commit}^{{commit}}"], capture_output=True, text=True, check=True).stdout.strip()
    clone = args.out / "clone"
    subprocess.run(["git", "clone", "-q", "--no-checkout", str(ROOT), str(clone)], check=True)
    subprocess.run(["git", "-C", str(clone), "checkout", "-q", "--detach", commit], check=True)
    if not (clone / "tools/release.py").is_file():
        raise SystemExit(f"{commit[:12]} has no tools/release.py")
    if args.base:
        for ext in ("kicad_pcb", "kicad_pro", "kicad_dru"):
            if (own := args.board.with_suffix(f".{ext}")).is_file():
                shutil.copyfile(own, clone / f"hardware/{SLUG}.{ext}")
    env = {**os.environ, "PYTHONPATH": f"{args.rea}/src:{clone}/tools", "PYTHONDONTWRITEBYTECODE": "1"}
    passed = [a for a in sys.argv[1:]]
    run = subprocess.run([sys.executable, str(clone / "tools/release.py"), *passed, "--inside", "--source", str(ROOT)], env=env)
    if args.base:  # an unfinished layout never ends with 0, whatever happens inside
        done = (args.out / "LAYOUT.md").is_file() and run.returncode in (1, 3)
        print(f"{args.out / 'LAYOUT.md'}" if done else f"The check itself stopped, exit {run.returncode}")
        return run.returncode if done else 2
    if run.returncode not in (0, 1) or not (args.out / "RELEASE.md").is_file():
        print(f"FAIL  the release check itself stopped, exit {run.returncode}")
        return 2
    print(f"{'PASS' if run.returncode == 0 else 'FAIL'}: {args.out / 'RELEASE.md'}")
    return run.returncode


if __name__ == "__main__":
    sys.exit(main())
