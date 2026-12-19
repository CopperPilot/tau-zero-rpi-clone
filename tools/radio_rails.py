"""Compare radio supply paths on a saved F5-compatible board using the REA mesh.

A 1 A two-terminal normalization measures mΩ. This does not prescribe a load
on any part. Other pins are open. Different rails are solved independently.
"""

import argparse
import hashlib
import json
from pathlib import Path

from rea_hardware import routing as rt
from rea_hardware import sexpr
from rea_hardware.gates.dc_drop import extract
from shapely import LineString

PATHS = {
    "RF_PA": [("U60.E7", "U60.M1"), ("U60.E7", "CW6.1"), ("U60.M1", "CW8.1")],
    "RF_135": [
        ("L3.2", "U60.C7"),
        ("L3.2", "U60.M2"),
        ("L3.2", "CW3.1"),
        ("U60.C7", "CW3.1"),
    ],
    "RF_SW": [("U60.A6", "L3.1")],
    "RF_CORE": [("U60.C6", "CW4.1")],
    "RF_LN": [("U60.D6", "CW5.1"), ("U60.D6", "FB1.1")],
    "Net-(U2-LX1)": [("U2.18", "LP1.1")],
    "+3V3": [("U60.B7", "CW2.1"), ("U60.B7", "CS15.1"), ("U60.F7", "CW2.1")],
    "GND": [
        ("U60.A7", "CW2.2"),
        ("U60.A7", "CS15.2"),
        ("U60.A7", "CW3.2"),
        ("U60.L2", "CW6.2"),
    ],
}


def measure(pcb, pitch):
    board = rt.load(pcb)
    root = sexpr.load(pcb)

    def trace(net):
        return [t for t in board.tracks if t.net == net and t.layer == "F.Cu"]

    def near(net, objects):
        return min(
            LineString([t.a, t.b]).distance(q) - t.w / 2
            for t in trace(net)
            for q in objects
        )

    pin = [p.geom() for p in board.pads if p.ref == "CW2" and p.num]
    result = {
        "sha256": hashlib.sha256(pcb.read_bytes()).hexdigest(),
        "copper_C": 85,
        "wall_um": 20,
        "feed_to_CW2_mm": near("RF_LINE", pin),
        "switch_LX1_to_LX2_mm": near(
            "Net-(U2-LX1)",
            [LineString([t.a, t.b]).buffer(t.w / 2) for t in trace("Net-(U2-LX2)")],
        ),
        "pitch_mm": {},
        "milliohm": {},
    }
    values = result["milliohm"]
    for net, endpoints in PATHS.items():
        r = {"GND": 0.4, "+3V3": 0.15}.get(net, pitch)
        result["pitch_mm"][net] = r
        m = extract(board, net, r, root=root)
        for a, z in endpoints:
            measured = m.solve({a: -1, z: 1}, a, result["copper_C"], result["wall_um"])
            values[a + " to " + z] = round(measured["drop_mV"][z], 6)
    loop = values["L3.2 to CW3.1"] + values["U60.A7 to CW3.2"]
    result.update(
        buck_loop_copper_mohm=loop,
        component_ESR_room_at_20_mohm=20 - loop,
        PA_loss_mV_by_A={
            amp: values["U60.E7 to U60.M1"] * amp for amp in (0.2, 0.45, 0.8)
        },
    )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hardware", type=Path)
    parser.add_argument("--pitch", type=float, default=0.06)
    args = parser.parse_args()
    if not 0.025 <= args.pitch <= 0.25:
        parser.error("Use a 0.025 to 0.25 mm local mesh pitch")
    (path,) = args.hardware.glob("*.kicad_pcb")
    print(json.dumps(measure(path, args.pitch), indent=2, allow_nan=False))
