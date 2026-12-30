"""Local release gate. Run with REA Hardware v420 or newer and KiCad 10."""
import argparse
import subprocess
import sys
from pathlib import Path

import check_kicad
from rea_hardware.gates import format_report, run_gates
from rescope import kicad_time
from rescope.split_critical import Splitter

kicad_time.use()

ROOT = Path(__file__).resolve().parents[1]
# Each must exit 0. make_critical.py --check shows a stale profile, limits.py a looser limit. process_checks.py holds the slot
# rings, drill edges and ball gaps that jlc_hdi measured on the ten-layer board, ddr_limits.py its stricter DDR limits.
# load_floors.py holds every load on a 5 V net to its own minimum. j1_case.py solves the copper with J1 at 0.52 A,
# rail_case.py +5V with the whole budget at each plug voltage.
# fb_clearance.py holds waiver 11: the FB track of U8 keeps its distance to L1 and L2.
# supply_crossing.py holds the width and the resistance of +3V3 to the header and of +1V8 to CS13, over all layers.
# u8_capacitors.py holds the condition of waivers 19 and 20: 0.8 mm copper and ground vias at U8, C45 and C46.
# converter_caps.py holds the capacitors of every switching converter to its inductor and its chip.
# data_vias.py holds DRAM byte 0 at a via difference of 0, also if a waiver raises the one limit that the gate has for both bytes.
# ball_vias.py stops a via in a ball land. board.critical does not run board.routability, which also sees them.
# decap_loads.py holds the capacitors of a rail with several loads to their own load, where the gate measures all of them to the SoC.
# vref_space.py holds the 4 track widths round DDR_VREF of the Allwinner guide, command_space.py its 2 widths for the command lines: the
# gate says how many neighbours are too near, this says where, and it stops at a DDR name that nobody listed.
# same_net.py holds JLCPCB's spacing between two runs of one net.
AUDITS = [["power_screen.py"], ["check_pinmaps.py"], ["check_hdmi_lands.py", "hardware"], ["rescope/make_critical.py", "--check"],
          ["rescope/limits.py"], ["rescope/load_floors.py"], ["rescope/j1_case.py"], ["rescope/rail_case.py"],
          ["rescope/process_checks.py"], ["rescope/ddr_limits.py"], ["rescope/data_vias.py"], ["rescope/ball_vias.py"], ["rescope/same_net.py"], ["rescope/antenna.py"],
           ["rescope/fb_clearance.py"], ["rescope/sense.py"], ["rescope/supply_crossing.py"], ["rescope/u8_capacitors.py"], ["rescope/bulk_place.py"], ["rescope/converter_caps.py"], ["rescope/dram_caps.py"], ["rescope/decap_loads.py"], ["rescope/vref_space.py"], ["rescope/command_space.py"]]
MEASURED = {"inputs_sha256", "filled_reference", "dc_drop", "feedback", "protection", "land_patterns", "package_keepouts", "mlcc",
            "line_sections", "rf_path", "clock_paths", "startup", "load_line", "spacing", "ddr", "decoupling", "usb", "high_speed",
            "h616", "packages", "pin_tables", "local_power", "clamps", "checklist"}


def missing(metrics):
    """Measurements that board.critical must have taken. A section left out is not a pass."""
    out = sorted(k for k in MEASURED if not metrics.get(k))
    inner = {"spacing.smd_spacing.evaluated_refs": ("spacing", "smd_spacing", "evaluated_refs"),
             "decoupling.verified_feeds": ("decoupling", "decoupling:main", "verified_feeds")}
    for name, path in inner.items():
        row = metrics
        for key in path:
            row = row.get(key) or {}
        if not row:
            out.append(name)
    if "local_pours" not in (metrics.get("filled_reference") or {}):  # empty while no signal layer carries a power pour
        out.append("filled_reference.local_pours")
    return out


def uncleared(result, judge):
    """Errors that stand. The gate passes only without them, and warnings alone do not fail it, as in the gate itself."""
    if result["status"] == "PASS":
        return []
    errors = [(f["where"], f["message"]) for f in result["findings"] if f["severity"] == "error"]
    if result["status"] != "FAIL" or not errors or result["metrics"].get("could_not_run"):
        return [(result["status"], "the gate did not finish")]
    left = []
    for where, message in errors:
        kind, why = judge(where, message)
        if kind != "cleared":  # a wrong text of the gate is not repeated without what is really wrong
            left.append((where, f"{message} ({why})" if why.startswith("nearest load") else message))
    return left


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prototype", action="store_true", help="Run independent prototype review")
    gate = "board.prototype" if parser.parse_args().prototype else "board.critical"
    check_kicad.main()
    for script, *rest in AUDITS:
        subprocess.run([sys.executable, str(ROOT / "tools" / script), *(str(ROOT / r) if r == "hardware" else r for r in rest)],
                       cwd=ROOT, stdout=subprocess.DEVNULL, check=True)
    for name in ("checklist.json", "critical.json"):
        if not (ROOT / "rea" / name).is_file():
            raise SystemExit(f"Required {name} missing")
    report = run_gates(ROOT, only=[gate], offline=True)
    print(format_report(report))
    result, = report["results"]
    if result["id"] != gate or (gone := missing(result["metrics"])):
        raise SystemExit(f"Missing required board measurements: {gone}")
    if left := uncleared(result, Splitter(ROOT)):
        raise SystemExit(f"{len(left)} open errors, first: {left[0]}")


if __name__ == "__main__":
    main()
