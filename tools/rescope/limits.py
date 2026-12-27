"""List every limit of a critical profile that differs from the ten-layer board, and stop a looser one without a waiver.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/limits.py              compare rea/critical.json with the baseline
    PYTHONPATH=<rea-hardware>/src python tools/rescope/limits.py --freeze OLD  write the baseline from an old critical.json

rea/critical-baseline.json holds the limits of the ten-layer profile (rea/critical.json at 0e35e18). Senses:
  max     a larger value is looser                  min     a smaller value is looser
  inside  a window reaching outside is looser       equal   any change counts as looser, it needs a decision
A looser limit passes only when docs/WAIVERS.md has a row with its name in backticks. A limit that is gone also needs that, or its
full name with a reason in rea/critical-removed.json. --accept-new adds the limits this board brought to the baseline.
"""
import argparse
import json
from pathlib import Path
import re

from rea_hardware.gates import ddr

if __package__:
    from . import ddr_limits
else:
    import ddr_limits

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "rea/critical-baseline.json"
REMOVED = ROOT / "rea/critical-removed.json"
PROCESS = {"slot_ring_mm": "min", "slot_ring_target_mm": "min", "bga_trace_gap_mm": "min"}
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
    for k, sense in (("source_A", "max"), ("limit_tolerance", "min"), ("external_A", "min"), ("resistor_tolerance", "min"), ("bus_floor_V", "min")):
        out.add(f"supply.{k}", s[k], sense)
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
    for name, load in profile["feedback"]["U3"]["loads"].items():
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
    r = profile["rf_path"]
    x, y, u, v = r["window_mm"]
    out.add("rf.window_mm2", round((u - x) * (v - y), 6), "min")
    out.add("rf.max_bend_deg", r["max_bend_deg"], "max")
    return dict(out)


def current(profile=None):
    limits = json.loads((ROOT / "rea/critical-limits.json").read_text())
    profile = profile or json.loads((ROOT / "rea/critical.json").read_text())
    return flatten(profile, limits["process"]["values"], ddr_limits.rules()[0])


def family(name):
    """Balls of one rail and parts with one code share a limit. A new one is held to the strictest of the family."""
    return re.sub(r"^(bodies\.C\d+)\.\w+|^(dc_drop\.\w+) U[D1]\d*\.\w+", lambda m: m[1] or m[2], name)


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
        if key != name and (key not in strict or looser(strict[key], row["value"], row["sense"])):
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


def waived():
    """Backticked names in the rows of the waiver table."""
    rows = [line for line in (ROOT / "docs/WAIVERS.md").read_text().splitlines() if line.startswith("|")]
    return {name for row in rows for name in re.findall(r"`([^`]+)`", row)}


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
    bad = [r for r in compare(old, new) if r[0] not in allowed and (r[3] == "looser" or r[3] == "gone" and r[0] not in gone)]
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
