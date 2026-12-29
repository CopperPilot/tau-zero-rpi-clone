"""Feed, matching parts and link margin of the 2.4 GHz antenna from the copper of a board file.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/antenna_link.py board.kicad_pcb

Known: the antenna (Johanson 2450AT07A0100001T: 2400 to 2480 MHz, 50 ohm, return loss 6 dB at least, 1.0 dBi peak and -1.5 dBi average typical) and the
radio (AMPAK AP6212 power and sensitivity). The phase of the antenna is not published, so every phase at 6 dB is taken, constant over the band.
Not calculated: what our ground cut-out, the parts around and a case do to the antenna. That needs a three dimensional field solution or the
measurement of checklist row R9.10; no field solver is installed. So no result here is a PASS of the antenna.
"""
import argparse
from itertools import product
from math import log10, pi
from pathlib import Path

import numpy as np

from rea_hardware import routing

if __package__:
    from . import channel as ch
else:
    import channel as ch

BAND = np.linspace(2.4e9, 2.4835e9, 12)
GAMMA = 10 ** (-6 / 20)
SHUNTS = [None, *(("C", v) for v in (.3, .5, .8, 1.2, 1.8, 2.7, 3.9)), *(("L", v) for v in (1.5, 2.2, 3.3, 4.7, 6.8, 10.))]
SERIES = [None, *(("L", v) for v in (.6, 1., 1.5, 2.2, 3.3, 4.7)), *(("C", v) for v in (.8, 1.2, 1.8, 2.7, 3.9, 6.8))]
Q_L, Q_C = 25., 150.                       # assumed for 0201 at 2.4 GHz
TOLERANCE = {"C": .1, "L": .2}             # assumed: +-0.1 pF, +-0.2 nH, the usual narrow grade
RADIO = dict(tx=(14.5, "802.11b, 16 dBm - 1.5 dB"), rx=(-88., "1 Mbit/s, -90 dBm + 2 dB"), rx54=(-69., "54 Mbit/s, -71 dBm + 2 dB"))
PEER = dict(tx=15., rx=-90., gain=0.)      # assumed: a common router, dBm and dBi
GAIN = dict(peak=1., average=-1.5)         # typical, sheet p1
FADE = 20.                                 # assumed: walls and fading indoors, dB


def part(p, f, shift=0.):
    """Impedance of (kind, pF or nH)."""
    kind, v = p
    v = max(v + shift * TOLERANCE[kind], .05)
    w = 2 * pi * f
    return w * v * 1e-9 * (1j + 1 / Q_L) if kind == "L" else (1 / Q_C - 1j) / (w * v * 1e-12)


def seen(antenna, abcd1, abcd2, choice, f, shifts=(0, 0, 0)):
    """Reflection at the radio, share of the power that reaches the antenna. choice: CW28, R10, CW29."""
    m = [np.ones(len(f), complex), np.zeros(len(f), complex), np.zeros(len(f), complex), np.ones(len(f), complex)]

    def times(n):
        a, b, c, d = m
        e, g, h, k = n
        m[:] = a * e + b * h, a * g + b * k, c * e + d * h, c * g + d * k
    times(abcd1)
    for p, s, series in zip(choice, shifts, (False, True, False)):
        if p:
            z = part(p, f, s)
            times((1, z, 0, 1) if series else (1, 0, 1 / z, 1))
    times(abcd2)
    a, b, c, d = m
    v, i = a * antenna + b, c * antenna + d                   # for 1 A into the antenna
    z = v / i
    g = (z - 50) / (z + 50)
    inside = np.real(antenna) / np.real(v * np.conj(i))
    return np.abs(g), inside * (1 - np.abs(g) ** 2)


def path_loss(metres, hz=2.44e9):
    return 20 * log10(4 * pi * metres * hz / 2.99792458e8)


def feed(board, fields, f):
    pads = {f"{p.ref}.{p.num}": p.net for p in board.pads}
    lines = [ch.Line(board, pads[a], a, b) for a, b in (("UW1.2", "R10.1"), ("R10.2", next(f"{p.ref}.{p.num}" for p in board.pads if p.ref == "ANT1" and p.net == pads["R10.2"])))]
    out = []
    for x in lines:
        a, b, c, d = ch.Chain(x, fields, f).abcd()
        out.append((a, b, c, d))
    return lines, out


def search(first, second, f, gamma=GAMMA, phases=16):
    """For each phase of the antenna: bare worst return loss, best pi and its worst return loss with all tolerances."""
    rows = []
    for k in range(phases):
        g = gamma * np.exp(2j * pi * k / phases)
        za = np.full(len(f), 50 * (1 + g) / (1 - g))
        bare = seen(za, first, second, (None, None, None), f)
        ranked = sorted((float(seen(za, first, second, c, f)[0].max()), i, c) for i, c in enumerate(product(SHUNTS, SERIES, SHUNTS)) if sum(p is not None for p in c) <= 2)
        best = None
        for _, _, c in ranked[:12]:
            q = [seen(za, first, second, c, f, s) for s in product((-1, 1), repeat=3)]
            worst = max(float(a.max()) for a, _ in q), min(float(b.min()) for _, b in q)
            if best is None or worst[0] < best[0]:
                best = (*worst, c)
        rows.append(dict(phase=360 * k / phases, bare_dB=-20 * log10(bare[0].max()), bare_power_dB=10 * log10(bare[1].min()), matched_dB=-20 * log10(best[0]), power_dB=10 * log10(best[1]), parts=best[2]))
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", type=Path)
    args = cli.parse_args()
    board = routing.load(args.pcb, args.pcb.with_suffix(".kicad_pro"))
    lines, (first, second) = feed(board, ch.Fields(board.stack), BAND)
    loss = [10 * log10(float(np.abs(2 / (a + b / 50 + c * 50 + d)).min()) ** 2) for a, b, c, d in (first, second)]
    print(f"{args.pcb.name}: feed {lines[0].mm:.2f} + {lines[1].mm:.2f} mm, loss {-loss[0]:.2f} + {-loss[1]:.2f} dB into 50 ohm at 2400 to 2483.5 MHz")
    print("The maker gives the antenna up to 2480 MHz: channel 13 (to 2483.5 MHz) is outside its sheet")
    rows = search(first, second, BAND)
    print(f"Antenna at the limit of its sheet (6 dB), any phase, at the radio: return loss {min(r['bare_dB'] for r in rows):.1f} dB at worst as fitted (R10 0 ohm), power into the antenna {min(r['bare_power_dB'] for r in rows):.1f} dB")
    print(f"With two parts on CW28, R10, CW29 and their tolerances: {min(r['matched_dB'] for r in rows):.1f} dB at worst over all phases, power {min(r['power_dB'] for r in rows):.1f} dB. Reachable, but the values need the measured impedance")
    for r in rows[::4]:
        print(f"  phase {r['phase']:3.0f}: {r['bare_dB']:.1f} -> {r['matched_dB']:.1f} dB with " + ", ".join(f"{n} {p[1]:g} {'nH' if p[0] == 'L' else 'pF'}" for n, p in zip(("CW28", "R10", "CW29"), r["parts"]) if p))
    into = min(r["bare_power_dB"] for r in rows)
    print(f"Link with the average gain {GAIN['average']} dBi (typical), unmatched worst phase, router {PEER['tx']:g} dBm and {PEER['rx']:g} dBm (assumed), {FADE:g} dB for walls and fading (assumed):")
    for metres in (3, 10, 30):
        up = RADIO["tx"][0] + into + GAIN["average"] + PEER["gain"] - path_loss(metres) - PEER["rx"] - FADE
        down, fast = (PEER["tx"] + PEER["gain"] + into + GAIN["average"] - path_loss(metres) - RADIO[k][0] - FADE for k in ("rx", "rx54"))
        print(f"  {metres:2} m: sending {up:+.0f} dB, receiving 1 Mbit/s {down:+.0f} dB, 54 Mbit/s {fast:+.0f} dB")
    print("NOT PROVABLE: the figures above hold only if the antenna on our ground is as good as on the maker's board. Not calculated here, measured in R9.10")


if __name__ == "__main__":
    main()
