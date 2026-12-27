"""Check physical connections required before attempting AP6212 power sequencing."""
import argparse
import json
from pathlib import Path

from rea_hardware import rail_islands

# Y3 is the Epson TG-3541CE: 1 OE, 2 VCC and 3 TEST on the RW22/CW27 filtered +3V3, 5, 7, 8 TEST and 9 GND on GND, 4 OUT.
REQUIRED = {
    "L2.2": ["UW1.9", "UW1.22", "RW22.1", "U1.D7", "C12.1", "R5.1", "RW4.1", "RW5.1"],
    "Y3.9": ["Y3.5", "Y3.7", "Y3.8", "CW27.2", "RW10.2", "RW21.2", "R15.2", "C12.2"],
    "RW22.2": ["Y3.1", "Y3.2", "Y3.3", "CW27.1"],
    "Y3.4": ["RW9.1"],
    "RW9.2": ["UW1.24", "RW10.1"],
    "U1.A2": ["UW1.12", "R15.1"],
    "U1.B2": ["UW1.34", "RW21.1"],
    "U1.B8": ["UW1.7"],
    "U1.C3": ["UW1.6"],
    "U1.B10": ["UW1.26"],
}


def inspect(pcb):
    checks = [(a, b) for a, group in REQUIRED.items() for b in group]
    result = rail_islands.check_refill(pcb, required=checks)
    # Connectivity in the refill is sufficient for this test only if the entire
    # pad partition is the same on disk, including repeated pad numbers.
    result["passed"] = (result["stable"] and len(result["connections"]) == len(checks)
                        and all(q["connected"] for q in result["connections"]))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", type=Path)
    args = parser.parse_args()
    report = inspect(args.pcb)
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] else 1)
