"""Check the lower 3.3 V bypass and the DDR-adjacent 1.8 V path on both the saved board and a freshly filled copy."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import GateResult, plane_path

BOARD = Path(__file__).resolve().parents[2] / "hardware/tau-zero-rpi-clone.kicad_pcb"
# Engineering reserve of twice the 0.15 mm minimum fill width. The contacts
# are midway between header rows, on the two sides of DP40.15 and DP40.16.
BYPASS = plane_path.Corridor(
    net="+3V3", layer="In4.Cu", window_mm=(151, 113.25, 160, 119.5),
    start_mm=(152.31, 116.49), end_mm=(157.39, 116.49), min_width_mm=.30,
)


# Keep at least 0.25 mm of the original 0.270 mm route between CS13
# and the main 1.8 V pour near CS12. Probe copper beside the bores.
BYPASS_1V8 = plane_path.Corridor(
    net="+1V8", layer="In4.Cu", window_mm=(144.6, 94.2, 147.65, 97.2),
    start_mm=(146.78, 95.42), end_mm=(145.14, 96.45), min_width_mm=.25,
)


def measure(pcb=BOARD):
    def screen(path):
        result = GateResult("plane", "electrical", "Preserve +3V3 and +1V8 crossings")
        plane_path.check(routing.load(path), sexpr.load(path), {"DP40_15_16": BYPASS, "CS13_1V8": BYPASS_1V8}, result)
        return asdict(result) | {"board_sha256": sha256(path.read_bytes()).hexdigest()}

    original = screen(pcb)
    with TemporaryDirectory() as tmp:
        copy = Path(tmp) / pcb.name
        for ext in (".kicad_pro", ".kicad_dru", ".kicad_pcb"):
            shutil.copyfile(pcb.with_suffix(ext), copy.with_suffix(ext))
        kicad.refill_zones(kicad.Project(copy.parent, copy.with_suffix(".kicad_pro"),
                                        copy.with_suffix(".kicad_sch"), copy))
        fresh = screen(copy)
    match = original["metrics"] == fresh["metrics"]
    passed = original["status"] == fresh["status"] == "PASS" and match
    return dict(passes=passed, stable=match, saved=original, refill=fresh)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    result = measure(parser.parse_args().pcb)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passes"] else 1)
