"""Test every layer of the ANT1 window and the AP6212 RF feed as separate requirements.

The profile holds the Johanson window in the ANT1 land frame. It is projected through the fitted part, so the same
requirement applies wherever the antenna goes, on either face.
"""
import argparse
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from shapely import LineString

from rea_hardware import kicad, routing, sexpr
from rea_hardware.gates import GateResult, rf_path

if __package__:
    from .frame import Frame, parts
else:
    from frame import Frame, parts

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def profile(pcb):
    raw = json.loads((ROOT / "rea/antenna-6l.json").read_text())
    raw.pop("shunts")
    frame = Frame.of(pcb, raw["antenna"])
    if raw["reference"] != "In1.Cu":
        raise ValueError("Expected the ground plane next to the antenna face")
    # The adjacent plane must be ground on either face. A power plane there leaves uncovered feed area and fails.
    raw.update(window_mm=frame.box(raw["window_mm"]),
               launch_mm={net: frame.box(area) for net, area in raw["launch_mm"].items()},
               terminals={pin: (net, frame.board(xy)) for pin, (net, xy) in raw["terminals"].items()},
               reference="In1.Cu" if frame.layer == "F.Cu" else "In4.Cu")
    return rf_path.Profile.model_validate(raw)


def without_shunts(board, pcb, cfg, result):
    """The board with the unfitted tuning pads taken off the feed, so the gate sees its two ends.

    Each pad must sit on the feed itself. A stub to it still fails, as a branch of the feed.
    """
    shunts = json.loads((ROOT / "rea/antenna-6l.json").read_text())["shunts"]
    face, feet = parts(pcb)[cfg.antenna].layer, parts(pcb)
    feed = [LineString((t.a, t.b)) for t in board.tracks if t.net == cfg.line and t.layer == face and t.a != t.b]
    for pin in shunts:
        ref = pin.rsplit(".", 1)[0]
        pads = [p for p in board.pads if f"{p.ref}.{p.num}" == pin]
        if len(pads) != 1 or pads[0].net != cfg.line or not feet[ref].dnp:
            result.error(f"[RF] Expected one unfitted tuning pad on {cfg.line}", pin)
        elif not pads[0].on(face) or not any(pads[0].geom().intersects(t) for t in feed):
            result.error(f"[RF] Tuning pad is not on the {cfg.line} feed", pin)
    return replace(board, pads=[p for p in board.pads if f"{p.ref}.{p.num}" not in shunts])


def screen(pcb):
    cfg = profile(pcb)
    board = routing.load(pcb)
    result = GateResult("antenna", "electrical", "AP6212 launch and feed")
    rf_path.check(without_shunts(board, pcb, cfg, result), sexpr.load(pcb), cfg, result)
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
