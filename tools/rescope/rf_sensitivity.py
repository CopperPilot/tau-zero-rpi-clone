"""Explore uniform cross sections of the routed AP6212 line. No model of ANT1 or the radio."""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
from hashlib import sha256
from itertools import product
import json
from math import cos, degrees, log10, pi, sin
from pathlib import Path

from rea_hardware import sexpr as sx
from rea_hardware.quasitem import Section, solve

if __package__:
    from .antenna import BOARD, screen
else:
    from antenna import BOARD, screen


def transform(ohm, phase, load, reference=50.0):
    """Lossless ABCD transform. The sine/cosine form works at quarter wave."""
    cs, js = cos(phase), 1j * sin(phase)
    zin = (cs * load + js * ohm) / (cs + js * load / ohm)
    return (zin - reference) / (zin + reference)


def section(pcb, feed):
    stack = sx.child(sx.child(sx.load(pcb), "setup"), "stackup")
    layers = list(sx.children(stack, "layer"))
    reference = feed["profile"]["reference"]
    if reference == "In4.Cu":  # the antenna face is B.Cu, read the stack from below
        layers.reverse()
    face = "B" if reference == "In4.Cu" else "F"
    start = next(i for i, item in enumerate(layers) if sx.value(item) == face + ".Cu")
    mask, signal, dielectric, ground = layers[start-1:start+3]
    if sx.value(mask) != face + ".Mask" or sx.value(ground) != reference:
        raise ValueError("Expected an outer microstrip with adjacent return copper")
    return Section(width=feed["profile"]["width_mm"], thickness=sx.num(sx.child(signal, "thickness")),
                   height=sx.num(sx.child(dielectric, "thickness")),
                   dk=sx.num(sx.child(dielectric, "epsilon_r")),
                   mask=sx.num(sx.child(mask, "thickness")), mask_dk=3.8)


def sweep(line, length, spacing, resolution=32):
    axes = dict(width=[line.width - .015, line.width + .015],
                height=[line.height * .9, line.height * 1.1], dk=[line.dk - .2, line.dk + .2],
                mask=[.005, .015])
    frequencies = list(range(2400, 2485))
    loads = [complex(r, x) for r, x in product((25, 50, 75), (-25, 0, 25))]
    rows = []

    def simulate(case, sec, mesh):
        model = solve(sec, resolution=mesh)
        z = model["modal_ohm"]
        delay = model["delay_ps_mm"] * length
        worst = {}
        for mhz in frequencies:
            phase = 2 * pi * mhz * 1e-6 * delay
            for load in loads:
                category = "matched" if load == 50 else "unknown_load"
                gamma = abs(transform(z, phase, load))
                if category not in worst or gamma > worst[category]["magnitude"]:
                    worst[category] = dict(magnitude=gamma, mhz=mhz, phase_deg=degrees(phase),
                                           load_ohm=[load.real, load.imag],
                                           return_loss_dB=-20 * log10(gamma) if gamma else None)
        return dict(case=case, resolution=mesh, geometry=asdict(sec), delay_ps=delay,
                    effective_dk=model["effective_dk"], ohm=z, worst=worst)

    for gap in (None, spacing):
        nominal = replace(line, guard_gap=gap)
        rows.append(simulate("nominal", nominal, resolution))
        rows.append(simulate("mesh", nominal, 2 * resolution))
        for key, bounds in axes.items():
            for bound in bounds:
                rows.append(simulate(key, replace(nominal, **{key: bound}), resolution))
        for values in product(*axes.values()):
            rows.append(simulate("corner", replace(nominal, **dict(zip(axes, values, strict=True))), resolution))

    def extremes(key):
        return [min(key(r) for r in rows), max(key(r) for r in rows)]

    return dict(
        interpretation="Sensitivity samples only. Geometry, material and load ranges are engineering assumptions.",
        assumptions=[
            "PEC rectangles, 2D isotropic dielectrics, uniform lossless line, 50 ohm source reference.",
            "All lengths are mm. Board stack supplies nominal copper, prepreg and mask. Mask Dk 3.8 assumed.",
            "Two lateral cases. Isolated trace or hypothetical symmetric continuous grounded guards at the closest switch gap.",
            "The actual switch is active copper. Neither case predicts injected noise or bounds that coupling.",
            "Resistive and reactive test loads at R10.1 combine all unknown downstream effects into a lumped impedance.",
            "No extracted module, bends, launches, 0 ohm jumper, antenna, enclosure, radiation, interference or loss model.",
        ],
        axes=axes, guard_gap_mm=[None, spacing], load_ohm=[[z.real, z.imag] for z in loads],
        frequencies_mhz=frequencies, length_mm=length, sections=len(rows),
        samples=len(frequencies) * len(loads) * len(rows),
        ohm=extremes(lambda a: a["ohm"]), delay_ps=extremes(lambda a: a["delay_ps"]),
        worst={s: max((a["worst"][s] | {"ohm": a["ohm"], "case": a["case"], "geometry": a["geometry"]}
                       for a in rows), key=lambda a: a["magnitude"]) for s in ("matched", "unknown_load")},
        rows=rows,
    )


def measure(pcb=BOARD):
    test = screen(pcb)
    if test["status"] != "PASS":
        raise ValueError("Incomplete or unsupported feed geometry")
    feed = test["metrics"]["rf_path"]
    gap = min(row["gap_mm"] for row in feed["isolation"].values())
    return dict(board_sha256=sha256(pcb.read_bytes()).hexdigest(), ends=feed["profile"]["endpoints"],
                **sweep(section(pcb, feed), feed["length_mm"], gap))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    print(json.dumps(measure(parser.parse_args().pcb), indent=2, allow_nan=False))
