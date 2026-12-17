"""Local release gate. Run with REA Hardware v219 or newer and KiCad 10."""
from pathlib import Path

import check_kicad
from rea_hardware.gates import format_report, run_gates


def main():
    root = Path(__file__).resolve().parents[1]
    check_kicad.main()
    if not (root / "rea/critical.json").is_file():
        raise SystemExit("Required critical.json is missing")
    report = run_gates(root, only=["board.critical"], offline=True)
    print(format_report(report))
    if report["verdict"] != "PASS" or len(report["results"]) != 1:
        raise SystemExit(1)
    result = report["results"][0]
    if result["status"] != "PASS" or not all(result["metrics"].get(k) for k in (
            "inputs_sha256", "spacing", "ddr", "decoupling", "usb", "high_speed")):
        raise SystemExit("Missing required board measurements")


if __name__ == "__main__":
    main()
