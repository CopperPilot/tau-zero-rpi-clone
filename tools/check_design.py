"""Local release gate. Run with REA Hardware v254 or newer and KiCad 10."""
import argparse
import subprocess
import sys
from pathlib import Path

import check_kicad
from rea_hardware.gates import format_report, run_gates


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--prototype", action="store_true", help="Run independent prototype review")
    gate = "board.prototype" if parser.parse_args().prototype else "board.critical"
    check_kicad.main()
    subprocess.run([sys.executable, str(root / "tools/board_current.py"), "--verify"], cwd=root, check=True)
    for audit in ("power_screen.py", "check_ud1.py", "check_pinmaps.py", "corners.py"):
        subprocess.run([sys.executable, str(root / "tools" / audit)], cwd=root,
                       stdout=subprocess.DEVNULL, check=True)
    subprocess.run([sys.executable, str(root / "tools/check_hdmi_lands.py"), str(root / "hardware")],
                   cwd=root, stdout=subprocess.DEVNULL, check=True)
    if not (root / "rea/checklist.json").is_file():
        raise SystemExit("Required engineering checklist missing")
    if not (root / "rea/critical.json").is_file():
        raise SystemExit("Required critical.json is missing")
    report = run_gates(root, only=[gate], offline=True)
    print(format_report(report))
    if report["verdict"] != "PASS" or len(report["results"]) != 1:
        raise SystemExit(1)
    result = report["results"][0]
    if not result["metrics"].get("spacing", {}).get("smd_spacing", {}).get("evaluated_refs"):
        raise SystemExit("Missing reference-level assembly spacing evidence")
    if not {"drill_edge_crossings", "plated_slot_rings"} <= result["metrics"].get("hdi", {}).keys():
        raise SystemExit("Missing HDI drill and plated-slot review")
    if not result["metrics"].get("decoupling", {}).get("decoupling:main", {}).get("verified_feeds"):
        raise SystemExit("Missing physical capacitor feed evidence")
    if not result["metrics"].get("filled_reference", {}).get("local_pours"):
        raise SystemExit("Missing signal-layer fill measurements")
    if result["id"] != gate or result["status"] != "PASS" or not all(result["metrics"].get(k) for k in (
            "inputs_sha256", "filled_reference", "dc_drop", "feedback", "protection", "land_patterns", "package_keepouts", "mlcc", "line_sections", "rf_path", "clock_paths", "startup", "load_line", "spacing", "ddr", "decoupling", "usb", "high_speed", "h616", "packages", "hdi", "manufacturing_cases", "checklist")):
        raise SystemExit("Missing required board measurements")


if __name__ == "__main__":
    main()
