"""List every limit of a critical profile that differs from the ten-layer board, and stop a looser one without a waiver.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/limits.py              compare rea/critical.json with the baseline
    PYTHONPATH=<rea-hardware>/src python tools/rescope/limits.py --freeze OLD  write the baseline from an old critical.json

rea/critical-baseline.json holds the limits of the ten-layer profile (rea/critical.json at 0e35e18). Senses:
  max     a larger value is looser                  min     a smaller value is looser
  inside  a window reaching outside is looser       equal   any change counts as looser, it needs a decision
A looser limit passes only when docs/WAIVERS.md has a row with its name in backticks.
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


def flatten(profile, process, ddr_rules):
    out = rules(ddr_rules)
    out |= {f"process.{k}": (process[k], s) for k, s in PROCESS.items()}
    for g in profile["groups"]:
        for key, sense in (("tolerance_mm", "max"), ("max_vias", "max"), ("impedance_ohm", "equal"), ("diff_impedance_ohm", "equal")):
            if g.get(key) is not None:
                out[f"groups.{g['name']}.{key}"] = (g[key], sense)
    for p in profile["usb"]:
        for key, sense in (("skew_mm", "max"), ("skew_ps", "max"), ("branch_mm", "max"), ("min_coupling", "min")):
            out[f"usb.{p['nets'][0][:4]}.{key}"] = (p[key], sense)
    s = profile["supply"]
    out |= {f"supply.{k}": (s[k], sense) for k, sense in (("source_A", "max"), ("limit_tolerance", "min"), ("external_A", "min"),
                                                          ("resistor_tolerance", "min"), ("bus_floor_V", "min"))}
    out |= {f"supply.{c['name']}.{c['role']}": ([c["useful_W"], c["efficiency"], c["path_ohm"]], "equal") for c in s["cases"]}
    f = profile["filled_reference"]
    out |= {"reference.max_gap_mm": (f["max_gap_mm"], "max"), "reference.via_exit_mm": (f["via_exit_mm"], "max"),
            "reference.coplanar_widths": (f["local_pours"]["coplanar_widths"], "min"),
            "reference.adjacent_mm": (f["local_pours"]["adjacent_mm"], "equal")}
    f = profile["line_sections"]
    out |= {f"sections.{k}": (f[k], sense) for k, sense in (("tolerance", "max"), ("report_length_mm", "max"), ("mask_mm", "equal"),
                                                            ("mask_base_mm", "equal"), ("mask_dk", "equal"))}
    for ref, r in profile["mlcc"]["requirements"].items():
        if role := ROLES.get(ref):
            for key, sense in (("minimum_rating_V", "min"), ("minimum_uF", "min"), ("bias_V", "min"), ("max_tolerance", "max")):
                out[f"mlcc.{role}.{key}"] = (r[key], sense)
            for name, c in r["conditions"].items():
                out |= {f"mlcc.{role}.{name}.{k}": (c[k], "min") for k in ("thermal", "aging", "signal")}
    for name, load in profile["feedback"]["U3"]["loads"].items():
        name = LOADS.get(name, name)
        out[f"feedback.{name}.limits_V"] = (load["limits_V"], "inside")
        out[f"feedback.{name}.reserve_mV"] = (load["reserve_mV"], "min")
    for row in profile["bodies"].values():
        out[f"bodies.{row['lcsc']}.minimum_gap_mm"] = (row.get("minimum_gap_mm") or 0, "min")
    for r in profile["startup"]["relations"]:
        if r["min_ns"] is not None:
            out[f"startup.{r['id']}.min_ns"] = (r["min_ns"], "min")
        if r.get("max_ns") is not None:
            out[f"startup.{r['id']}.max_ns"] = (r["max_ns"], "max")
    for case in profile["dc_drop"]["cases"]:
        out |= {"dc_drop.copper_C": (case["copper_C"], "min"), "dc_drop.wall_um": (case["wall_um"], "max")}
        for b in case["budgets"]:
            name = re.sub(r" U[D1]\d*\.\w+$", "", b["name"])
            name = LOADS.get(name, name)
            out[f"dc_drop.{name}.available_mV"] = (round(b["available_mV"], 3), "max")
    c = profile["clock_paths"]["WL_LPO"]
    out |= {f"clock.{k}": (c[k], sense) for k, sense in (("max_error_ppm", "max"), ("max_jitter_ppm", "max"), ("high_fraction", "min"),
                                                         ("low_fraction", "max"), ("receiver_Vpp", "inside"), ("receiver_duty", "inside"))}
    for ref, s in profile["protection"]["switches"].items():
        for key, sense in (("ceiling_A", "max"), ("error_fraction", "min"), ("ron_mohm", "min"), ("delta_K", "min"),
                           ("max_track_mm", "max"), ("max_vias", "max")):
            if s.get(key) is not None:
                out[f"protection.{ref}.{key}"] = (s[key], sense)
        for pin, local in s.get("local", {}).items():
            out[f"protection.{pin}.max_mm"] = (local["max_mm"], "max")
            out[f"protection.{pin}.min_nominal_uF"] = (local["min_nominal_uF"], "min")
    for name, p in profile["protection"]["paths"].items():
        out[f"protection.{name}.min_V"] = (p["min_V"], "min")
    r = profile["rf_path"]
    x, y, u, v = r["window_mm"]
    out |= {"rf.window_mm2": (round((u - x) * (v - y), 6), "min"), "rf.max_bend_deg": (r["max_bend_deg"], "max")}
    return {k: {"value": v, "sense": s} for k, (v, s) in out.items()}


def current():
    limits = json.loads((ROOT / "rea/critical-limits.json").read_text())
    return flatten(json.loads((ROOT / "rea/critical.json").read_text()), limits["process"]["values"], ddr_limits.rules()[0])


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
    rows = []
    for name in sorted(old.keys() | new.keys()):
        a, b = old.get(name), new.get(name)
        if a is None or b is None:
            rows.append((name, a and a["value"], b and b["value"], "new" if a is None else "gone"))
        elif a["value"] != b["value"]:
            rows.append((name, a["value"], b["value"], "looser" if looser(a["value"], b["value"], a["sense"]) else "stricter"))
    return rows


def waived():
    """Backticked names in the rows of the waiver table."""
    rows = [line for line in (ROOT / "docs/WAIVERS.md").read_text().splitlines() if line.startswith("|")]
    return {name for row in rows for name in re.findall(r"`([^`]+)`", row)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("--freeze", type=Path, help="old critical.json")
    args = cli.parse_args()
    if args.freeze:
        old = flatten(json.loads(args.freeze.read_text()), dict(slot_ring_mm=.15, slot_ring_target_mm=.20, bga_trace_gap_mm=.10),
                      ddr.NAMED_RULES["ti-am62x"])
        BASELINE.write_text(json.dumps(old, indent=1) + "\n")
        raise SystemExit(0)
    found = compare(json.loads(BASELINE.read_text()), current())
    for row in found:
        print("{3:9}{0}: {1} -> {2}".format(*row))
    raise SystemExit(any(r[3] == "looser" and r[0] not in waived() for r in found))
