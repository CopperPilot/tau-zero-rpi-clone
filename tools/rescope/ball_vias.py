"""Vias in the ball lands of U1 and UD1, on the face where each part sits.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/ball_vias.py [board.kicad_pcb]

board.routability finds such vias, but the release gate does not run it, and board.via_lands only warns. Two rules:
  - rea/spec.yaml, held by the pipeline's own check: no bore on a ball land and none nearer than bga_min_bore_clearance_mm, while
    bga_via_in_pad_pofv is false.
    That clearance, 0.1 mm, is our own reserve and not a JLCPCB limit: their hole position tolerance is +/-0.075 mm.
  - JLCPCB's guide https://jlcpcb.com/help/article/via-in-pad-pofv-guide, read on 28 Dec 2026: "the via size must not exceed the pad
    size", pad at least drill + 0.15 mm. It holds whatever the spec allows. A via across the edge of the land is not in it, so it fails too.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path

import yaml

from rea_hardware import routing
from rea_hardware.gates import GateResult
from rea_hardware.gates.routing import check_array_vias

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
BALLS = {"U1": 284, "UD1": 96}
JLC_PAD_OVER_DRILL_MM = .15


def spec():
    board = yaml.safe_load((ROOT / "rea/spec.yaml").read_text())
    return board["board"]["design_rules"], "pofv" in board["fab"]["via_process"].lower()


def check(board, rules, filled):
    res = GateResult("board.ball_vias", "electrical", "Vias in the ball lands of U1 and UD1")
    parts = [a for a in routing.arrays(board) if a.ref in BALLS]
    found = {a.ref: sum(p.kind == "smd" and p.shape == "circle" and (p.on("F.Cu") or p.on("B.Cu")) for p in a.pads) for a in parts}
    if found != BALLS:
        res.error(f"Expected round lands {BALLS}, found {found}")
    check_array_vias(res, parts, board.vias, rules, filled, "main")
    rows = res.metrics["vias"] = []
    for p in (p for a in parts for p in a.pads):
        for v in board.vias:
            if abs(v.x - p.x) > 1 or abs(v.y - p.y) > 1:
                continue
            to_edge = p.signed_land_distance(v.x, v.y)
            if to_edge >= v.drill / 2 - 1e-9:  # the bore is off the land. Its distance is the pipeline's rule above
                continue
            land, why = min(p.w, p.h), []
            if v.size > land + 1e-6:
                why.append(f"via {v.size:g} mm is larger than the land")
            if land < v.drill + JLC_PAD_OVER_DRILL_MM - 1e-6:
                why.append(f"land under drill {v.drill:g} + {JLC_PAD_OVER_DRILL_MM} mm")
            if to_edge > -v.size / 2 + 1e-6:
                why.append("via crosses the edge of the land")
            rows.append(dict(pad=f"{p.ref}.{p.num}", land_mm=land, via_xy=[v.x, v.y], size_mm=v.size, drill_mm=v.drill, jlc=why))
            if why:
                res.error(f"[JLCPCB via in pad] {land:g} mm land: " + ", ".join(why), rows[-1]["pad"])
    return res


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    result = check(routing.load(cli.parse_args().pcb), *spec())
    print(json.dumps(asdict(result), indent=1, default=str))
    raise SystemExit(result.status not in ("PASS", "WARN"))
