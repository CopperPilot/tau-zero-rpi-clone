"""Diagnose saved 6L supply copper under explicit loads. No return, transient or regulator model."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from rea_hardware import routing
from rea_hardware.gates.dc_drop import extract

BOARD = Path(__file__).resolve().parents[2] / "hardware/tau-zero-rpi-clone.kicad_pcb"
SOURCES = {"+3V3": "L2.2", "+0V9_VDD_SYS": "LP1.2", "+0V9_VDD_CPU": "LP2.2", "+1V8": "U2.15", "+1V8_AVCC": "U10.1",
           "+1V35_VCC_DRAM": "LP3.2", "+3V3_VCC_IO": "U2.12"}
MODULE = {"U7.12": .100, "UW1.9": .200, "UW1.22": .200}


def cases(board, net):
    if net == "+3V3":
        return {"module": MODULE, **{f"VCC_PG_{m}mA": MODULE | {"U1.D7": m / 1000}
                                    for m in (10, 50, 100)}}
    refs = {"U1", "UD1"} if net == "+1V35_VCC_DRAM" else {"U1"}
    pins = sorted({f"{p.ref}.{p.num}" for p in board.pads if p.ref in refs and p.net == net})
    if not pins:
        raise ValueError(f"No U1 loads for {net}")
    if net == "+3V3_VCC_IO":
        # Exercise the three revised via sites on the connected island.
        # Diagnostic loads only. Report isolated pull-ups separately.
        return {"20mA_each": {p: .02 for p in pins} | {"Q5.2": .002, "R39.1": .002, "RH14.1": .002}}
    if net in ("+1V8", "+1V8_AVCC"):
        return {"20mA_each": {p: .02 for p in pins}}
    return {"1A": {p: 1 / len(pins) for p in pins}}


def run(path, rails=SOURCES):
    board = routing.load(path)
    results = {}
    for net in rails:
        source = SOURCES[net]
        for pitch in (.09, .045):
            mesh = extract(board, net, pitch)
            for tag, load in cases(board, net).items():
                inputs = {source: -sum(load.values()), **load}
                solved = mesh.solve(inputs, source, 85, 20, diagnose_island=net in {"+3V3", "+3V3_VCC_IO", "+1V35_VCC_DRAM"})
                results[f"{net}/{tag}/{pitch}"] = {
                    "A": inputs, "peak_path": solved["worst_active_path"],
                    "millivolts": {pin: solved["drop_mV"][pin] for pin in load},
                    "loss_mW": solved["loss_mW"], "other_islands": solved.get("disconnected_pins", []),
                }
    return {"sha256": sha256(path.read_bytes()).hexdigest(), "models": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    parser.add_argument("--rail", choices=SOURCES, action="append")
    args = parser.parse_args()
    print(json.dumps(run(args.pcb, args.rail or SOURCES), indent=2))
