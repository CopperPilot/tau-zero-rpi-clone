"""Slot rings, drill edges and BGA land-to-track gaps that board.critical measured with jlc_hdi on the ten-layer board.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/process_checks.py [board.kicad_pcb]

jlc_hdi accepts only JLC's ten-layer HDI stacks, so it cannot run on JLC06101H-1080B, and neither board.jlc_6l nor
board.via_lands measures these three. The parts that do not depend on the stack are called from the same pipeline module.
Limits: section "process" of rea/critical-limits.json.
"""
import argparse
from dataclasses import asdict
import json
from pathlib import Path

from shapely import LineString, Point, STRtree

from rea_hardware import routing
from rea_hardware.gates import GateResult, hdi

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def limits():
    return json.loads((ROOT / "rea/critical-limits.json").read_text())["process"]["values"]


def check(board, cfg):
    res = GateResult("board.process", "electrical", "Slot rings, drill edges and BGA land gaps")
    hdi._plated_slots(board, res)
    hdi._slot_rings(board, res)
    for row in res.metrics["plated_slot_rings"]:  # the pipeline value is a constant, so hold it to ours as well
        if row["minimum_mm"] < cfg["slot_ring_mm"] - 1e-8 and not any(f.where == row["pad"] and f.severity == "error"
                                                                       for f in res.findings):
            res.error(f"[requirement] {row['minimum_mm']} mm plated slot ring below {cfg['slot_ring_mm']} mm", row["pad"])
    if not res.metrics["plated_slot_rings"]:
        res.error("No plated slot found: HDMI1, TYPEC1 and TYPEC2 have some")
    pads = [p for p in board.pads if p.kind == "smd" and (p.on("F.Cu") or p.on("B.Cu"))]
    hdi.drill_edges(board, pads, STRtree([p.geom() for p in pads]), res)
    risk = res.metrics["bga_trace_gap_mm"] = {}
    for ref, count in cfg["bgas"].items():
        balls = [p for p in pads if p.ref == ref]
        faces = {face for p in balls for face in ("F.Cu", "B.Cu") if p.on(face)}
        if len(balls) != count or any(p.shape != "circle" for p in balls) or len(faces) != 1:
            res.error(f"Expected {count} round lands on one face, found {len(balls)}", ref)
            continue
        tracks = [t for t in board.tracks if t.layer in faces]
        lines = [LineString([t.a, t.b]) for t in tracks]
        tree = STRtree(lines)
        reach = max((t.w for t in tracks), default=0) / 2 + cfg["bga_trace_gap_mm"]
        for p in balls:
            at = Point(p.x, p.y)
            gap = min((at.distance(lines[i]) - (p.w + tracks[i].w) / 2
                       for i in tree.query(at, predicate="dwithin", distance=p.w / 2 + reach)
                       if not p.net or tracks[i].net != p.net), default=1)
            if gap < cfg["bga_trace_gap_mm"] - 1e-8:
                risk[f"{ref}.{p.num}"] = round(gap, 7)
    if risk:
        res.error(f"[heuristic] {len(risk)} BGA lands closer than {cfg['bga_trace_gap_mm']} mm to a track", ", ".join(sorted(risk)[:8]))
    return res


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    result = check(routing.load(cli.parse_args().pcb), limits())
    print(json.dumps(asdict(result), indent=1, default=str))
    raise SystemExit(result.status not in ("PASS", "WARN"))
