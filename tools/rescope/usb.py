"""Measure all four USB ports on the actual six-layer board. No eye-mask or compliance claim."""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import asdict
from hashlib import sha256
import json
from math import hypot
from pathlib import Path

from shapely import LineString, Point, Polygon

from rea_hardware import routing, sexpr
from rea_hardware.gates import GateResult, critical, ddr, line_sections, reference

if __package__:
    from .frame import layer
else:
    from frame import layer

ROOT = Path(__file__).resolve().parents[2]
TARGET_OHM = 90
RETURN_MM = 1.0  # Local engineering screen. See the separate H616 and USB requirements.
# Written for GND on In1 and In3. layer() turns the roles over with the mirrored plane order.
REFS = reference.Profile(layers={layer(a): layer(b) for a, b in {
                                     "F.Cu": "In1.Cu", "In2.Cu": "In3.Cu", "B.Cu": "In4.Cu", "In4.Cu": "In3.Cu"}.items()},
                         via_exit_mm=0.3, max_gap_mm=0.5)


def profile(root):
    source = json.loads((root / "rea/critical.json").read_text())
    ports = [critical.Port.model_validate(item) for item in source["usb"]]
    if len(ports) != 4 or {tuple(p.nets) for p in ports} != {
        (f"USB{i}_DP", f"USB{i}_DM") for i in range(4)
    }:
        raise ValueError("Expected all four USB pairs exactly once")
    cfg = line_sections.Profile.model_validate(source["line_sections"] | dict(
        basis="Mask and dielectric constants are engineering assumptions for this 6-layer comparison.",
        groups=["USB_DIFF"], extra_ohm={}))
    return ports, cfg


def returns(board, net, planes, result):
    rows = []
    for v in (v for v in board.vias if v.net == net):
        # Require a ground via touching both solid planes, even for a
        # front-to-back escape. Rear traces also need the local In4 fill.
        need = {layer("In1.Cu"), layer("In3.Cu")}
        if any(t.net == net and t.layer == layer("B.Cu") and
               LineString((t.a, t.b)).distance(Point(v.x, v.y)) < (t.w + v.size) / 2
               for t in board.tracks):
            need.add(layer("In4.Cu"))
        candidates = [g for g in board.vias if g.net == "GND" and need <= set(board.span(g))
                      and all(planes[layer].intersects(Point(g.x, g.y).buffer(g.size / 2))
                              for layer in need)]
        def distance(g):
            return hypot(v.x - g.x, v.y - g.y)
        g = min(candidates, key=distance, default=None)
        here = f"{net} at {v.x:.4f},{v.y:.4f}"
        row = dict(via=[v.x, v.y], layers=sorted(need), nearest=None, distance_mm=None)
        if g is None:
            result.error("No return touches the required ground fills", here)
        else:
            row.update(nearest=[g.x, g.y], distance_mm=distance(g))
            if distance(g) > RETURN_MM:
                result.error(f"Nearest return at {distance(g):.4f} mm exceeds {RETURN_MM} mm", here)
        rows.append(row)
    return rows


def measure(pcb: Path, root=ROOT):
    ports, cfg = profile(root)
    stamp = sha256(pcb.read_bytes()).hexdigest()
    raw = sexpr.load(pcb)
    board = routing.load(pcb, pcb.with_suffix(".kicad_pro"))
    timing = ddr.load(pcb)
    planes = reference.filled_planes(raw, "GND", set(REFS.layers.values()))
    for layer in REFS.layers.values():
        planes.setdefault(layer, Polygon())
    cache, rows = {}, {}
    for port in ports:
        name = "/".join(port.nets)
        result = GateResult("usb", "electrical", port.connector)
        critical.check_port(result, timing, board, port)
        result.metrics["connectivity_and_geometry"] = result.status
        result.metrics["vias"] = [sum(v.net == net for v in board.vias) for net in port.nets]
        try:
            z = line_sections._paths(board, cfg, port.nets, TARGET_OHM, cache)
        except ValueError as exc:
            result.error(str(exc), name)
        else:
            result.metrics["impedance"] = z
            if z["modeled_mm"] <= 0 or z["outside_mm"] > 0:
                result.error("Missing paired section or impedance outside modeled tolerance", name)
        for net in port.nets:
            tracks = defaultdict(list)
            for t in board.tracks:
                if t.net == net:
                    tracks[t.layer].append(LineString((t.a, t.b)))
            if not tracks or tracks.keys() - REFS.layers.keys():
                result.error("Missing tracks or unknown reference", net)
                continue
            data = reference._measure(board, net, tracks, planes, REFS)
            data["returns"] = returns(board, net, planes, result)
            if data["longest_gap_mm"] > REFS.max_gap_mm:
                result.error("Adjacent GND gap exceeds the local limit", net)
            result.metrics[net] = data
        rows[name] = asdict(result)
    if sha256(pcb.read_bytes()).hexdigest() != stamp:
        raise RuntimeError("Board changed during verification")
    return dict(board_sha256=stamp, sections=cfg.model_dump(), reference=REFS.model_dump(),
                max_return_mm=RETURN_MM, ports=rows,
                geometry_screen_passed=all(r["status"] == "PASS" for r in rows.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", type=Path, nargs="?", default=ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb")
    report = measure(parser.parse_args().pcb)
    print(json.dumps(report, indent=2, default=float, allow_nan=False))
    raise SystemExit(0 if report["geometry_screen_passed"] else 1)
