"""Test every layer of the ANT1 window and the AP6212 RF feed as separate requirements."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import GateResult, rf_path

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def screen(pcb):
    cfg = rf_path.Profile.model_validate_json((ROOT / "rea/antenna-6l.json").read_bytes())
    board = routing.load(pcb)
    result = GateResult("antenna", "electrical", "AP6212 launch and feed")
    rf_path.check(board, sexpr.load(pcb), cfg, result)
    layers = result.metrics["rf_path"].get("aperture", {})
    clear = (len(layers) == 6 and set(layers) == set(board.copper)
             and all(row["complete"] and row["unexpected_mm2"] == 0 for row in layers.values()))
    return asdict(result) | {"board_sha256": sha256(pcb.read_bytes()).hexdigest(), "window_clear": clear}


def measure(pcb=BOARD):
    saved = screen(pcb)
    with TemporaryDirectory() as tmp:
        copy = Path(tmp) / pcb.name
        for ext in (".kicad_pro", ".kicad_dru", ".kicad_pcb"):
            shutil.copyfile(pcb.with_suffix(ext), copy.with_suffix(ext))
        kicad.refill_zones(kicad.Project(copy.parent, copy.with_suffix(".kicad_pro"),
                                        copy.with_suffix(".kicad_sch"), copy))
        fresh = screen(copy)
    stable = all(saved[key] == fresh[key] for key in ("metrics", "status", "findings"))
    clear = stable and saved["window_clear"] and fresh["window_clear"]
    return dict(passes=clear and saved["status"] == fresh["status"] == "PASS",
                window_clear=clear, stable=stable, saved=saved, refill=fresh)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    result = measure(parser.parse_args().pcb)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["passes"] else 1)
