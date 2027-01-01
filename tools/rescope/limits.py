"""List every limit of a critical profile that differs from the ten-layer board, and stop a looser one without a waiver.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/limits.py              compare rea/critical.json with the baseline
    PYTHONPATH=<rea-hardware>/src python tools/rescope/limits.py --freeze OLD  write the baseline from an old critical.json

rea/critical-baseline.json holds the limits of the ten-layer profile (rea/critical.json at 0e35e18). Senses:
  max     a larger value is looser                  min     a smaller value is looser
  inside  a window reaching outside is looser       equal   any change counts as looser, it needs a decision
A looser limit passes only when an accepted row of docs/WAIVERS.md names it in backticks in the Limit column, and only up to the value
in the New column of that row. A limit that is gone needs its full name with a reason in rea/critical-removed.json. --accept-new adds
the limits this board brought to the baseline.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

from rea_hardware.gates import ddr

if __package__:
    from . import assembly, ddr_limits, five_volt, rail_case, supply_crossing
    from .frame import layer
else:
    import assembly
    import ddr_limits
    import five_volt
    import rail_case
    import supply_crossing
    from frame import layer

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "rea/critical-baseline.json"
REMOVED = ROOT / "rea/critical-removed.json"
PROCESS = dict.fromkeys(("slot_ring_mm", "slot_ring_target_mm", "bga_trace_gap_mm", "hole_track_mm", "hole_inner_copper_mm", "hole_hole_mm", "via_part_hole_mm", "pad_track_mm", "land_mm", "land_land_mm", "mask_track_mm"), "min")
# The same function under another reference. The left name is the one of the old board.
ROLES = {"CW3": "buck", "CW22": "buck", "CW2": "vbat", "CW23": "vbat", "CC7": "switch"}
LOADS = {"CYW SR": "Radio VBAT", "CYW LDO": "Radio VBAT", "CYW digital": "Radio IO",
         "CYW RF B7": "Radio VBAT", "CYW RF F7": "Radio VBAT", "CYW IO": "Radio IO", "H616 PG": "PG"}


def rules(limits):
    """One value per DDR limit, with the pipeline defaults that a set leaves out."""
    flag = dict(ck_leads_dqs=False, supply_ref_ok=False)
    full = {**flag, "return_via_mm": ddr.RETURN_VIA_MM, "lane_spread": 2 * limits["dq_dqs"], "dq_lo": limits["dq_dqs"], **limits}
    sense = {**dict.fromkeys(("space_same", "space_other", "space_min"), "min"),
             **dict.fromkeys(("dq_dqs", "dq_lo", "lane_spread", "ca_ck", "dqs_pn", "ck_pn", "dqs_ck", "data_via_diff", "ca_via_diff",
                              "space_relax_mm", "return_via_mm"), "max"),
             "ck_leads_dqs": "min", "supply_ref_ok": "max"}
    return {f"ddr.{k}": (float(full[k]), s) for k, s in sense.items()}


class Rows(dict):
    """One row per limit. Two rows with one name would hide each other, so that is an error."""

    def __init__(self, old):
        super().__init__()
        self.old = old

    def add(self, name, value, sense):
        # Two loads of the old radio chip stand for one load of the module. The stricter one is the baseline.
        if name in self and not (self.old and name.split(".")[0] in ("feedback", "dc_drop")):
            raise ValueError(f"Limit listed twice: {name}")
        if name not in self or looser(self[name]["value"], value, sense):
            self[name] = dict(value=value, sense=sense)


def flatten(profile, process, ddr_rules, old=False):
    out = Rows(old)
    for name, (value, sense) in rules(ddr_rules).items():
        out.add(name, value, sense)
    for k, sense in PROCESS.items():
        if k in process:      # a limit that is lost is missed in the baseline: "gone"
            out.add(f"process.{k}", process[k], sense)
    for g in profile["groups"]:
        for net in g["nets"]:
            out.add(f"groups.{g['name']}.{net}", "checked", "equal")
        for key, sense in (("tolerance_mm", "max"), ("max_vias", "max"), ("impedance_ohm", "equal"), ("diff_impedance_ohm", "equal")):
            if g.get(key) is not None:
                out.add(f"groups.{g['name']}.{key}", g[key], sense)
    for p in profile["usb"]:
        for key, sense in (("skew_mm", "max"), ("skew_ps", "max"), ("branch_mm", "max"), ("min_coupling", "min")):
            out.add(f"usb.{p['nets'][0][:4]}.{key}", p[key], sense)
    for name in profile["evidence"]:
        out.add(f"evidence.{name}", "required", "equal")
    s = profile["supply"]
    # The ten-layer board had 2.507 A. RE2 at 1.27 k sets 2.625 A by decision, and the baseline holds that.
    for k, sense in (("source_V", "equal"), ("limit_A", "equal"), ("source_A", "max"), ("limit_tolerance", "min"), ("external_A", "min"), ("resistor_tolerance", "min")):
        out.add(f"supply.{k}", s[k], sense)
    # Named after the rail: the 4.75 V of the old board was the USB port on +5V. Each load has its own row now, see current().
    out.add("supply.rail_floor_V", s["bus_floor_V"], "min")
    for c in s["cases"]:
        out.add(f"supply.{c['name']}.{c['role']}", [c["useful_W"], c["efficiency"], c["path_ohm"]], "equal")
    f = profile["filled_reference"]
    out.add("reference.max_gap_mm", f["max_gap_mm"], "max")
    out.add("reference.via_exit_mm", f["via_exit_mm"], "max")
    out.add("reference.coplanar_widths", f["local_pours"]["coplanar_widths"], "min")
    out.add("reference.adjacent_mm", f["local_pours"]["adjacent_mm"], "equal")
    f = profile["line_sections"]
    for k, sense in (("tolerance", "max"), ("report_length_mm", "max"), ("mask_mm", "equal"), ("mask_base_mm", "equal"), ("mask_dk", "equal")):
        out.add(f"sections.{k}", f[k], sense)
    for ref, r in profile["mlcc"]["requirements"].items():
        role = ROLES.get(ref, ref)
        for key, sense in (("minimum_rating_V", "min"), ("minimum_uF", "min"), ("bias_V", "min"), ("max_tolerance", "max")):
            out.add(f"mlcc.{role}.{key}", r[key], sense)
        for name, c in r["conditions"].items():
            for k in ("thermal", "aging", "signal"):
                out.add(f"mlcc.{role}.{name}.{k}", c[k], "min")
    for name, load in [row for divider in profile["feedback"].values() for row in divider["loads"].items()]:
        name = LOADS.get(name, name)
        out.add(f"feedback.{name}.limits_V", load["limits_V"], "inside")
        out.add(f"feedback.{name}.reserve_mV", load["reserve_mV"], "min")
    for ref, row in profile["bodies"].items():
        out.add(f"bodies.{row['lcsc']}.{ref}.minimum_gap_mm", row.get("minimum_gap_mm") or 0, "min")
    for r in profile["startup"]["relations"]:
        if r["min_ns"] is not None:
            out.add(f"startup.{r['id']}.min_ns", r["min_ns"], "min")
        if r.get("max_ns") is not None:
            out.add(f"startup.{r['id']}.max_ns", r["max_ns"], "max")
    case, = profile["dc_drop"]["cases"]
    out.add("dc_drop.copper_C", case["copper_C"], "min")
    out.add("dc_drop.wall_um", case["wall_um"], "max")
    out.add("dc_drop.role", case["role"], "equal")
    # Contacts that the DC model joins without copper. One row for the board: a tie on any rail hides the drop between its pins.
    ties = [sorted(group) for rail in profile["dc_drop"]["rails"].values() for group in rail.get("equipotential", [])]
    out.add("dc_drop.equipotential", sorted(ties), "equal")
    for b in case["budgets"]:
        out.add(f"dc_drop.{LOADS.get(b['name'], b['name'])}.available_mV", round(b["available_mV"], 3), "max")
    c = profile["clock_paths"]["WL_LPO"]
    for k, sense in (("max_error_ppm", "max"), ("max_jitter_ppm", "max"), ("high_fraction", "min"), ("low_fraction", "max"),
                     ("receiver_Vpp", "inside"), ("receiver_duty", "inside")):
        out.add(f"clock.{k}", c[k], sense)
    for ref, s in profile["protection"]["switches"].items():
        for key, sense in (("ceiling_A", "max"), ("error_fraction", "min"), ("ron_mohm", "min"), ("delta_K", "min"),
                           ("max_track_mm", "max"), ("max_vias", "max")):
            if s.get(key) is not None:
                out.add(f"protection.{ref}.{key}", s[key], sense)
        for pin, local in s.get("local", {}).items():
            out.add(f"protection.{pin}.max_mm", local["max_mm"], "max")
            out.add(f"protection.{pin}.min_nominal_uF", local["min_nominal_uF"], "min")
    for name, p in profile["protection"]["paths"].items():
        out.add(f"protection.{name}.min_V", p["min_V"], "min")
        if p.get("max_V") is not None:
            out.add(f"protection.{name}.max_V", p["max_V"], "max")
    r = profile["rf_path"]
    x, y, u, v = r["window_mm"]
    out.add("rf.window_mm2", round((u - x) * (v - y), 6), "min")
    out.add("rf.max_bend_deg", r["max_bend_deg"], "max")
    if not old:
        watched(out, profile)
    return dict(out)


def digest(record, *without):
    """Short stand-in for a drawing or data table. git diff rea/critical.json shows what changed in it."""
    text = json.dumps({k: v for k, v in record.items() if k not in without}, sort_keys=True)
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def watched(out, profile):
    """Sections that the ten-layer profile lacked or that no limit was read from. --accept-new brought them into the baseline."""
    for name, d in profile["land_patterns"].items():
        out.add(f"lands.{name}", digest(d, "source", "parts"), "equal")
        for ref, lcsc in d["parts"].items():
            out.add(f"land_part.{ref}", [name, lcsc], "equal")
    for name, r in profile["local_routes"].items():
        out.add(f"local_routes.{name}.max_mm", r["max_mm"], "max")
        out.add(f"local_routes.{name}.path", [r["net"], *r["pads"]], "equal")
    c = profile["clamps"]
    for k, sense in (("max_contact_mm", "max"), ("max_return_mm", "max"), ("planes", "equal"), ("ground_net", "equal")):
        if k in c:
            # The baseline names the planes of a SoC on the front. On the back the order is turned over, the planes are the same three.
            out.add(f"clamps.{k}", sorted(map(layer, c[k])) if k == "planes" else c[k], sense)
    for net, branch in c.get("branches", {}).items():
        out.add(f"clamps.{net}", branch, "equal")
    for ref, row in profile["bodies"].items():
        out.add(f"body.{ref}", [row["lcsc"], row["size_mm"], row.get("max_size_mm"), row.get("spacing_class")], "equal")
    case, = profile["dc_drop"]["cases"]
    for net, pins in case["currents_A"].items():
        out.add(f"dc_load.{net}", round(sum(abs(a) for a in pins.values()), 4), "min")
    # A coarser mesh can miss a neck in the copper, so the calculated drop is too small.
    for net, rail in profile["dc_drop"]["rails"].items():
        out.add(f"dc_pitch.{net}", rail["pitch_mm"], "max")
    for code, part in profile["mlcc"]["parts"].items():
        out.add(f"mlcc_part.{code}", digest(part, "source"), "equal")
    c = profile["clock_paths"]["WL_LPO"]
    out.add("clock.model", digest({k: v for k, v in c.items() if f"clock.{k}" not in out}, "source"), "equal")
    out.add("rf.isolation_mm", profile["rf_path"]["isolation"]["minimum_mm"], "min")
    for ref, s in profile["protection"]["switches"].items():
        judged = ("ceiling_A", "error_fraction", "ron_mohm", "delta_K", "max_track_mm", "max_vias", "local")
        out.add(f"protection_model.{ref}", digest(s, "source", "assumptions", *judged), "equal")
    for ref, c in profile["protection"].get("converters", {}).items():
        for key in ("limit_A", "efficiency", "input_V"):
            out.add(f"protection.{ref}.{key}", c[key], "max")
        out.add(f"protection_model.{ref}", digest(c, "source", "assumptions", "limit_A", "efficiency", "input_V"), "equal")
    for name, r in profile["protection"]["paths"].items():
        out.add(f"protection.{name}.load_A", round(sum(r["loads_A"].values()), 5), "min")
    for ref, r in profile["feedback"].items():
        out.add(f"feedback_model.{ref}", digest(r, "source", "loads"), "equal")
    for ref, r in profile["mlcc"]["requirements"].items():
        out.add(f"mlcc.{ROLES.get(ref, ref)}.nominal_uF", [r["nominal_uF"], r.get("max_zero_bias_uF")], "equal")
    for r in profile["startup"]["relations"]:
        out.add(f"startup.{r['id']}.strict", bool(r.get("strict_min")), "min")
    for ref, r in profile["package_keepouts"].items():
        out.add(f"package_keepouts.{ref}", digest(r, "source"), "equal")
    for ref, r in profile["pin_tables"].items():
        out.add(f"pins.{ref}", [r["lcsc"], digest({pin: [v["name"], v["kind"]] for pin, v in r["pins"].items()})], "equal")


def supply_paths(cfg):
    """The limits of supply_crossing.py. The name plane_paths is that of the baseline, from when the way had to lie in one plane."""
    out = {"plane_paths.header.load_A": dict(value=cfg["header"]["load_A"], sense="min"), "plane_paths.header.min_V": dict(value=cfg["header"]["min_V"], sense="min")}
    for name, r in cfg["paths"].items():
        out[f"plane_paths.{name}.min_width_mm"] = dict(value=r["min_width_mm"], sense="min")
        if "max_length_mm" in r:
            out[f"plane_paths.{name}.max_length_mm"] = dict(value=r["max_length_mm"], sense="max")
        for key in ("net", "start"):
            out[f"plane_paths.{name}.{key}"] = dict(value=r[key], sense="equal")
        for end, back in r["ends"].items():
            out[f"plane_paths.{name}.{end}"] = dict(value=back, sense="equal")
    return out


def current(profile=None):
    limits = json.loads((ROOT / "rea/critical-limits.json").read_text())
    profile = profile or json.loads((ROOT / "rea/critical.json").read_text())
    out = flatten(profile, limits["process"]["values"], ddr_limits.rules()[0])
    for pin, row in limits["load_floors"]["values"]["loads"].items():
        out[f"load_floor.{pin}.min_V"] = dict(value=row["min_V"], sense="min")
        if "max_V" in row:
            out[f"load_floor.{pin}.max_V"] = dict(value=row["max_V"], sense="max")
    for pin in limits["load_floors"]["values"]["not_loads"]:
        out[f"load_floor.{pin}.not_a_load"] = dict(value=True, sense="equal")
    out["j1_case.ACC_A"] = dict(value=five_volt.ACC_A, sense="min")
    for plug, row in rail_case.allowances().items():
        for k, v in row.items():
            out[f"rail_case.{plug} V.{k}"] = dict(value=v, sense="min" if k in ("budget_W", "floor_V") else "max")
    out |= supply_paths(supply_crossing.profile())
    for k in ("NO_ROW_MM", "INDUCTOR_QFN_MM"):
        out[f"assembly.{k.lower()}"] = dict(value=getattr(assembly, k), sense="min")
    for code, row in assembly.bodies().items():
        out[f"assembly_body.{code}"] = dict(value=[row["kind"], row.get("body_mm")], sense="equal")
    return out


def family(name):
    """Balls of one rail, parts with one code and the meshes of the rails share a limit. A new one is held to the strictest of the family."""
    return re.sub(r"^(bodies\.C\d+)\.\w+|^(dc_drop\.\w+) U[D1]\d*\.\w+|^(dc_pitch)\..*", lambda m: m[1] or m[2] or m[3], name)


def looser(old, new, sense):
    if sense == "max":
        return new > old
    if sense == "min":
        return new < old
    if sense == "inside":
        return new[0] < old[0] or new[1] > old[1]
    return new != old


def compare(old, new):
    """Rows (name, old, new, direction) of every limit that is not the same."""
    rows, strict = [], {}
    for name, row in old.items():
        key = family(name)
        if key != name and (key not in strict or looser(row["value"], strict[key], row["sense"])):
            strict[key] = row["value"]
    for name in sorted(old.keys() | new.keys()):
        a, b = old.get(name), new.get(name)
        if b is None:
            rows.append((name, a["value"], None, "gone"))
        elif a is None:
            like = strict.get(family(name))
            loose = like is not None and looser(like, b["value"], b["sense"])
            rows.append((name, like, b["value"], "looser" if loose else "new"))
        elif a["value"] != b["value"]:
            rows.append((name, a["value"], b["value"], "looser" if looser(a["value"], b["value"], a["sense"]) else "stricter"))
    return rows


def like(value, limit):
    """Is a value from WAIVERS.md of the kind that the limit has: a finite number, or as many of them?"""
    if isinstance(limit, list):
        return isinstance(value, list) and len(value) == len(limit) and all(map(like, value, limit))
    return type(value) in (int, float) and abs(value) < math.inf and isinstance(limit, (int, float))


def waived(root=None):
    """{limit: value} of the accepted rows of docs/WAIVERS.md. The only reader of that file: failures() below and answers.py both ask here.

    Only the first table of the file counts, if it stands above every heading but the title, outside comments and code. A row needs
    "<number> ACCEPTED" in its first cell, all seven cells, exactly one backticked limit name in the Limit cell and no word like rejected,
    refused or draft anywhere. Its New cell states the value: a plain number, or JSON in backticks. A row that names more than one limit,
    or says anything else than ACCEPTED beside its number, waives nothing. Neither does a value that is no number, or that is not of the kind
    the limit has in the baseline (a limit that only a gate has is one number): that is said on stderr."""
    text = re.sub(r"<!--.*?(-->|\Z)|^ {0,3}(```|~~~).*?(^ {0,3}\2|\Z)", "\n\n", ((root or ROOT) / "docs/WAIVERS.md").read_text(), flags=re.S | re.M)
    before, bar, table = text.partition("\n|")
    if not bar or re.search(r"^ {0,3}(#|[-=]{2,}\s*$)", before.partition("\n")[2], flags=re.M):
        return {}
    out, frozen = {}, json.loads(BASELINE.read_text())
    for line in (bar[1:] + table).splitlines():
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line)[1:-1]]
        if (len(cells) != 7 or not all(cells) or not re.fullmatch(r"[0-9]+ ACCEPTED", cells[0])
                or re.search(r"\b(reject|refus|draft|withdr|propos)", line, re.I)):
            continue
        names = re.findall(r"`([^`]+)`", cells[1])
        if len(names) != 1 or re.fullmatch(r"tools/test_\w+\.py", names[0]):      # the row is about a limit written in a test
            continue
        stated = [v for v in re.findall(r"`([^`]+)`|^([-+.\d]+)$", cells[3]) for v in v if re.fullmatch(r"[-+.\d]+|\[.*\]", v)]
        try:
            value, = (json.loads(v, parse_int=float) for v in stated)
        except ValueError:
            value = None
        if like(value, frozen.get(names[0], dict(value=0.))["value"]):
            out[names[0]] = value
        else:
            print(f"docs/WAIVERS.md row {cells[0].split()[0]} waives nothing: {names[0]} needs one plain number, or a list as long as its limit, not {cells[3]!r}", file=sys.stderr)
    return out


def removed():
    """Full names, no patterns, of the limits that went with a part or function of the old board."""
    rows = json.loads(REMOVED.read_text())
    if any(not row["reason"].strip() for row in rows):
        raise ValueError("Removal without a reason")
    names = [name for row in rows for name in row["names"]]
    if len(names) != len(set(names)):
        raise ValueError("Limit removed twice")
    return set(names)


def failures(old, new, gone=None):
    """What stops the check: a looser limit without a waiver, a lost one without a reason, a reason for one that is still there."""
    gone, allowed = removed() if gone is None else gone, waived()

    def excused(name, value):
        return value is not None and name in allowed and not looser(allowed[name], value, new[name]["sense"])

    bad = [r for r in compare(old, new) if r[3] == "looser" and not excused(r[0], r[2]) or r[3] == "gone" and r[0] not in gone]
    return bad + [(n, old.get(n, {}).get("value"), new[n]["value"], "listed as removed") for n in sorted(gone & new.keys())]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("--freeze", type=Path, help="old critical.json")
    cli.add_argument("--accept-new", action="store_true", help="put new limits into the baseline, so that losing them fails too")
    args = cli.parse_args()
    if args.freeze:
        old = flatten(json.loads(args.freeze.read_text()), dict(slot_ring_mm=.15, slot_ring_target_mm=.20, bga_trace_gap_mm=.10),
                      ddr.NAMED_RULES["ti-am62x"], old=True)
        BASELINE.write_text(json.dumps(old, indent=1) + "\n")
        raise SystemExit(0)
    old, new = json.loads(BASELINE.read_text()), current()
    bad = failures(old, new)
    for row in compare(old, new):
        print("{3:9}{0}: {1} -> {2}".format(*row))
    for row in bad:
        print("FAIL     {0}: {1} -> {2} ({3})".format(*row))
    if args.accept_new and not bad:
        BASELINE.write_text(json.dumps(old | {k: v for k, v in new.items() if k not in old}, indent=1) + "\n")
    raise SystemExit(bool(bad))
