"""Check of an unfinished layout, called by tools/release.py --base. It is no proof of anything that is released.

Runs the checks that look at the board and sorts each finding:

    open     the thing measured is not there, and every net the finding names still has a missing connection in KiCad's DRC
    fault    everything else: it will not go away by routing what is open
    unclear  names no net, or measures a length or voltage of a net that is not finished, or cannot be split into single findings, as most failed
             asserts and every tool that stopped. It has its own section: read it
    other    waits for the spec, the library, project settings or a review

When in doubt a finding is a fault or unclear, never open.
"""
import ast
from dataclasses import dataclass, field
import json
import re
from xml.etree import ElementTree

# Checks of the schematic or of exported files are left out, and so are the ones that need the network
TOOLS = ["check_kicad.py", "check_pinmaps.py", "check_hdmi_lands.py hardware", "rescope/make_critical.py --check", "rescope/limits.py", "rescope/j1_case.py", "rescope/j1_marks.py",
         "rescope/rail_case.py", "rescope/process_checks.py", "rescope/board_lands.py", "rescope/fill_webs.py", "rescope/legend_widths.py", "rescope/mark_owner.py", "rescope/ddr_limits.py", "rescope/data_vias.py", "rescope/ball_vias.py",
         "rescope/same_net.py", "rescope/antenna.py", "rescope/fb_clearance.py", "rescope/sense.py", "rescope/supply_crossing.py", "rescope/u8_capacitors.py", "rescope/bulk_place.py", "rescope/converter_caps.py", "rescope/dram_caps.py", "rescope/decap_loads.py", "rescope/vref_space.py", "rescope/command_space.py", "rescope/assembly.py", "rescope/usb.py", "rescope/control_paths.py", "rescope/sd_plane.py", "rescope/local_power.py", "rescope/spacer.py", "rescope/tht_smd.py", "rescope/edge_rails.py", "rescope/test_pads.py", "rescope/rf_sensitivity.py",
         "hard_constraints.py", "mechanical_check.py"]
SCHEMATIC_ONLY = ["rescope/waiver_rows.py", "power_screen.py", "rescope/load_floors.py", "rescope/startup_sim.py", "rescope/derating.py"]
GATES_TOO = ["kicad.models", "kicad.rules", "kicad.refs"]
GATES_NOT = {"board.critical": "runs through check_design.py", "board.prototype": "the same measurements as board.critical", "board.routing_plan": "order of the routing steps",
             "board.fit": "enclosure"}
# Tests that look at the board in hardware/, found by recording which tests open it. The others try the checks themselves on planted boards
LIMITS = ("test_pair_skew_keeps_the_old_limits", "test_spacing_to_other_groups_keeps_five_widths", "test_process_of_this_board")
TESTS = ["test_antenna_loop_6l.py", "test_assembly_6l.py", "test_board_current.py", "test_bulk_place_6l.py", "test_bus.py", "test_cec_6l.py", "test_control_paths_6l.py", "test_converter_caps_6l.py",
         "test_critical_6l.py", "test_dram_caps_6l.py", "test_dram_clock_6l.py", "test_fab_limits_6l.py", "test_mark_owner_6l.py", "test_fitted_parts_6l.py", "test_header_6l.py", "test_j1_marks_6l.py", "test_lands_6l.py",
         "test_orientation_6l.py", "test_patterns.py", "test_power_6l.py", "test_process_6l.py", "test_radio_connections_6l.py",
         "test_reference.py", "test_rf_6l.py", "test_rf_neighbours_6l.py", "test_same_net_6l.py", "test_sd_plane_6l.py", "test_sd_protection_6l.py", "test_sections.py", "test_spec_6l.py",
         "test_startup.py", "test_stencil_6l.py", "test_test_pads_6l.py", "test_transistor_positions_6l.py", "test_usb_6l.py", "test_vcc_pg_6l.py",
         *(f"test_limits_6l.py::{t}" for t in LIMITS)]
TESTS_NOT = ["test_answers_6l.py", "test_release_figures_6l.py", "test_board_lands_6l.py", "test_owner_bounds_6l.py", "test_edge_rails_6l.py", "test_board_mm_6l.py", "test_spacer_6l.py", "test_tht_smd_6l.py", "test_antenna_match_6l.py", "test_u8_loop_6l.py", "test_antenna_link_6l.py", "test_channel_6l.py", "test_ddr_eye_6l.py", "test_ddr_margins_6l.py", "test_ddr_gate_6l.py", "test_serial_timing_6l.py", "test_line_coupling_6l.py", "test_lx_coupling_6l.py", "test_pair_link_6l.py", "test_pdn_6l.py", "test_sync_board_6l.py", "test_ball_vias_6l.py", "test_both_faces_6l.py", "test_check_design_6l.py", "test_checkpoint_6l.py", "test_data_vias_6l.py", "test_ddr_timing_6l.py", "test_five_volt_6l.py", "test_hard_constraints_6l.py",
         "test_impedance_table_6l.py", "test_jlc_preview_6l.py", "test_j1_case_6l.py", "test_layout_report_6l.py", "test_load_floors_6l.py", "test_mechanical_check_6l.py", "test_pair_rules_6l.py",
         "test_package_checks_6l.py", "test_profile_names_6l.py", "test_rail_case_6l.py", "test_release_6l.py", "test_review_package.py",
         "test_route_limits_6l.py", "test_simple_models_6l.py", "test_startup_6l.py", "test_supply.py", "test_supply_crossing_6l.py", "test_thermal_6l.py",
         "test_built_limits_6l.py", "test_derating_6l.py", "test_waiver_rows_6l.py", "test_set_by_hand_6l.py", "test_first_board_6l.py", "test_u8_capacitors_6l.py", "test_cap_rows_6l.py", "test_vref_space_6l.py", "test_command_space_6l.py", "test_sense_6l.py", "test_cap_vias_6l.py",
         "test_branch_rows_6l.py", "test_review_drafts_6l.py", "test_field_6l.py", "test_one_thread_6l.py", "test_kicad_time_6l.py", "test_plate_6l.py", "test_stackup_6l.py",
         "test_channel_6l.py", "test_antenna_link_6l.py", "test_pair_link_6l.py", "test_ddr_eye_6l.py", "test_pdn_6l.py"]
# Not about copper: the spec's positions, the model library, project settings, recorded profiles
OTHER = {"Gate board.contract", "Gate kicad.models", "check_kicad.py", "make_critical.py"}
OPEN_DRC = {"unconnected_items", "track_dangling", "via_dangling", "isolated_copper"}

ABSENT = re.compile(r"missing|unconnected|not connected|disconnected|\bopen\b|unrouted|not routed|no explicit|no (?:copper |direct |local |measured )?(?:path|route|track)|no tracks", re.I)
NO_VIA = re.compile(r"has no via contacting", re.I)
UNFINISHED = re.compile(r"length|spread|skew|delay|via counts|\bmV\b|unexpected endpoints|incomplete|unsupported|terminal", re.I)
PAD = re.compile(r"\b([A-Z]+\d+)\.([A-Z]{0,2}\d+)\b")
# Words of a finding about copper that is there, about a plane or reference copper (one open pad of a net does not explain that), or of a text that leaves something out: then it is not only an open track
MORE = re.compile(r"reference copper|\bplanes?\b|\bon (?:In\d|[FB])\.Cu has no|clearance|overlap|\bshort|exceeds|\bbelow\b|\bleaves\b|\bdiffers?\b|\bfirst\b|\band \d+ (?:more|others?)\b|\.\.\.|\u2026", re.I)
WHOLE = "not split into findings: "                # what a tool or test said that did not list single findings
VERDICT = re.compile(r"assert '\w+' (?:==|in) .*'PASS'")
REF = re.compile(r"\b([A-Z]{1,5}\d+)\b")
NOT_PROOF = "NOT A RELEASE PROOF: an unfinished layout was checked, without exports, stock, firmware or reviews. The exit code is never 0."


@dataclass
class Check:
    name: str
    count: dict = field(default_factory=lambda: dict(open=0, fault=0, unclear=0, other=0))
    first: dict = field(default_factory=dict)      # kind -> first messages
    all: dict = field(default_factory=dict)        # kind -> all of them in full, for layout.json

    def add(self, kind, text):
        self.count[kind] += 1
        self.all.setdefault(kind, []).append(text)
        rows = self.first.setdefault(kind, [])
        if len(rows) < 3:
            rows.append(" ".join(text.split())[:220])


class State:
    """What is open on the board, from the DRC report, and which net each pad has."""

    def __init__(self, drc, pads):
        self.net = {f"{p.ref}.{p.num}": p.net for p in pads if p.net}
        texts = [i["description"] for u in drc["unconnected_items"] for i in u["items"]]
        self.open = {n for t in texts for n in re.findall(r"\[([^\]]+)\]", t)}
        self.ends = {(m[2], m[1]) for t in texts if (m := re.search(r"\[([^\]]+)\] of (\S+)", t))}
        # Parts and nets on which board and schematic differ. A finding there comes from that, not from a missing track
        self.old_refs, self.old_nets, self.old_pads = set(), set(), set()
        for v in drc["schematic_parity"]:
            if v["type"] == "net_conflict":  # one pad on another net says nothing about the other pads of U1
                self.old_nets |= set(re.findall(r"\(([^()]*(?:\([^()]*\))?[^()]*)\)", v["description"]))
                # Also a pad without a net here, or without a pin there: no net of it could be found below
                self.old_pads |= {f"{m[2]}.{m[1]}" for i in v["items"] if (m := re.search(r"\bpad (\S+) \[.*\] of (\S+)", i["description"], re.I))}
            else:
                self.old_refs |= set(REF.findall(" ".join([v["description"], *(i["description"] for i in v["items"])])))
        names = {}
        for n in set(self.net.values()) | self.open:
            for text in {n, n.rsplit("/", 1)[-1]}:
                if len(text) > 1:
                    names.setdefault(text, set()).add(n)
        self.names = names
        self.find = re.compile(r"(?<![\w+/])(" + "|".join(map(re.escape, sorted(names, key=len, reverse=True))) + r")(?!\w)") if names else re.compile(r"(?!)")

    def nets(self, text):
        found = {n for name in self.find.findall(text) for n in self.names[name]}
        return found | {self.net[f"{r}.{p}"] for r, p in PAD.findall(text) if f"{r}.{p}" in self.net}

    def cause(self, text):
        if text.startswith("[checklist]"):
            return "other"
        if text.startswith(WHOLE):
            return "unclear"
        nets, refs = self.nets(text), set(REF.findall(text))
        if nets & self.old_nets or refs & self.old_refs or {f"{r}.{p}" for r, p in PAD.findall(text)} & self.old_pads:
            return "fault"
        if ABSENT.search(text):
            return "unclear" if not nets or nets <= self.open and MORE.search(text) else "open" if nets <= self.open else "fault"
        if NO_VIA.search(text):
            return "open" if any((r, n) in self.ends for r in refs for n in nets) else "fault"
        if UNFINISHED.search(text) and (nets & self.open or not nets):
            return "unclear"
        return "fault"


def drc_findings(drc, state):
    """KiCad's own report. A loose end counts as open only on a net that still misses a connection."""
    for u in drc["unconnected_items"]:
        yield "open", " to ".join(i["description"] for i in u["items"])
    for v in drc["violations"]:
        text = f"{v['type']}: {v['description']}: " + ", ".join(i["description"] for i in v["items"])
        nets = {n for i in v["items"] for n in re.findall(r"\[([^\]]+)\]", i["description"])}
        yield "open" if v["type"] in OPEN_DRC and nets and nets <= state.open else "fault", text
    for v in drc["schematic_parity"]:
        yield "fault", f"board differs from the schematic: {v['type']}: {v['description']}: " + ", ".join(i["description"] for i in v["items"])


def messages(code, out, err):
    """The findings of a tool that failed: its JSON report, its ERROR and FAIL lines, the failed rows of its table, or its last words."""
    if code == 0:
        return []
    found = []

    def walk(node):
        if isinstance(node, dict):
            if str(node.get("severity", "")).lower() == "error" and node.get("message"):
                found.append(" ".join(str(node[k]) for k in ("message", "where") if node.get(k)))
                return
            for key, value in node.items():
                if key in ("failures", "faults") and isinstance(value, list):
                    found.extend(str(v) for v in value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)
    try:
        walk(json.loads(out))
    except ValueError:
        for line in out.splitlines():
            if line.startswith("|") and "**FAIL**" in line:
                item, want, have = (c.strip() for c in line.strip("| ").split("|")[:3])
                found.append(f"{item}: {have}, wanted {want}")
            elif re.match(r"(ERROR|FAIL)\b", line) and not (found and line.startswith("FAIL ") and "**FAIL**" in out):
                found.append(line)
    last = [line.strip() for line in err.splitlines() if re.search(r"\w", line)]
    if not found and last:
        found = [WHOLE + last[-1]]
    if not found:
        found = [WHOLE + next((line.strip() for line in reversed(out.splitlines()) if re.search(r"\w", line)), f"exit {code} without a message")]
    return list(dict.fromkeys(found))


def split(text):
    """The error findings of a failed assert, each with its full text, or None when it says anything else. text: what pytest prints after E.

    Only two forms count: a gate result that is not PASS with its findings as the message, and assert not [findings]. pytest must run with -vv,
    a list it has shortened cannot be read and gives None."""
    first, *rest = [line for line in text.splitlines() if line.strip()] or [""]
    first = first.removeprefix("AssertionError: ")
    if first.startswith("assert not ["):
        first = first.removeprefix("assert not ")
    elif not rest or not VERDICT.match(rest[0]):
        return None
    if "..." in first:  # pytest's own mark for what it left out, also inside a string
        return None
    try:
        tree = ast.parse(first, mode="eval").body
        rows = []
        for item in tree.elts if isinstance(tree, ast.List) else ():
            if isinstance(item, ast.Call) and item.func.id == "Finding" and not item.args:
                rows.append({k.arg: ast.literal_eval(k.value) for k in item.keywords})
            else:
                rows.append(ast.literal_eval(item))
        found = [f"{row['message']} {row.get('where') or ''}".strip() for row in rows if row["severity"] == "error"]
    except (SyntaxError, ValueError, AttributeError, KeyError, TypeError):
        return None
    return found or None


def pytest_findings(xml):
    """{test: [messages]} of a pytest report. A test that was skipped or broke is a finding too, and not one of open tracks."""
    found = {}
    for case in ElementTree.parse(xml).iter("testcase"):
        name = f"{case.get('classname', '').rsplit('.', 1)[-1]}::{case.get('name')}"
        found[name] = []
        for kind in ("failure", "error", "skipped"):
            for node in case.findall(kind):
                said = "\n".join(line[1:].strip() for line in (node.text or "").splitlines() if re.match(r"E\s", line))
                whole = WHOLE + f"{kind}: {(said or node.get('message') or 'no message').splitlines()[0]}"
                found[name] += (kind == "failure" and split(said)) or [whole]
        found[name] = list(dict.fromkeys(found[name]))
    return found


def report(checks, lost, head):
    """Markdown. lost: {check: why it gave no result}"""
    def table(rows, kinds):
        yield f"| Check | {' | '.join(k.capitalize() for k in kinds)} | First findings |"
        yield "|---" * (len(kinds) + 2) + "|"
        for c in rows:
            first = c.first[kinds[0]]
            yield f"| {c.name} | {' | '.join(str(c.count[k]) for k in kinds)} | {'; '.join(first).replace('|', '/')} |"
    rows = {k: [c for c in checks if c.count[k]] for k in ("fault", "unclear", "open", "other")}
    clean = [c.name for c in checks if not any(c.count.values())]
    total = {k: sum(c.count[k] for c in checks) for k in ("fault", "unclear", "open")}
    lines = ["# Check of an unfinished layout", "", f"**{NOT_PROOF}**", "", *head, "",
             f"{total['fault']} faults, {total['unclear']} unclear, {total['open']} caused only by open tracks, {len(lost)} checks without a result.", ""]
    if lost:
        lines += ["## No result", "", *(f"- {name}: {why}" for name, why in lost.items()), ""]
    for kind, title, kinds in (("fault", "Fault in the copper or placement that exists", ("fault", "unclear", "open")),
                               ("unclear", "Unclear: read these, they can be faults", ("unclear",)),
                               ("open", "Caused only by open tracks", ("open",)), ("other", "Waits for the spec, the library, settings or reviews", ("other",))):
        lines += [f"## {title}", "", *(table(rows[kind], kinds) if rows[kind] else ["none"]), ""]
    lines += [f"No findings: {', '.join(clean) or 'none'}.", ""]
    return "\n".join(lines), total


def code_of(total, lost):
    """1 with anything to look at, 3 with nothing but open tracks. Never 0: this is not a release check."""
    return 1 if lost or total["fault"] or total["unclear"] else 3
