"""Feed, matching parts and link margin of the 2.4 GHz antenna from the copper of a board file.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/antenna_link.py board.kicad_pcb

Known: the antenna (Abracon AANI-CH-0070-Q p2, the same figures as AANI-CH-0070 p2: 2400 to 2500 MHz, 50 ohm, return loss 7.2 dB at least, 2.8 dBi peak, total efficiency -1.6 dB on average) and
the radio (AMPAK AP6212 power and sensitivity). The 7.2 dB hold behind the maker's matching of p9 (AANI-CH-0070: p10), 5.1 pF in series and 2.2 nH to GND at the radio side,
which are taken off again. We fit the same two values as R10 and CW29, the coil at the antenna. The phase is not published, so every phase at 7.2 dB is taken there, constant over the band, and the maker's two parts,
without loss, are calculated away to get the bare antenna. That is repeated with its resonance 3.5 % lower and higher, as our board may shift it.
Not calculated: what our ground cut-out, the parts around and a case do to the antenna. That needs a three dimensional field solution or the
measurement of checklist row R9.10; no field solver is installed. So no result here is a PASS of the antenna.
The return loss of TABLES.md section 6b comes from antenna_match.py, which fits antennas to the measured curve. This tool gives feed loss and link.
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
GAMMA = 10 ** (-7.2 / 20)
MAKER = (("L", 2.2), ("C", 5.1), None)      # on the maker's board, seen from the radio
FITTED = (None, ("C", 5.1), ("L", 2.2))     # CW28, R10, CW29. Never a coil at CW28: DC path at the radio
SHIFTS = (0., -.035, .035)                 # assumed
SHUNTS = [None, *(("C", v) for v in (.3, .5, .8, 1.2, 1.8, 2.7, 3.9)), *(("L", v) for v in (1.5, 2.2, 3.3, 4.7, 6.8, 10.))]
SERIES = [None, *(("L", v) for v in (.6, 1., 1.5, 2.2, 3.3, 4.7)), *(("C", v) for v in (.8, 1.2, 1.8, 2.7, 3.9, 5.1, 6.8, 10.))]
Q_L, Q_C = 25., 150.                       # assumed for 0201 at 2.4 GHz. Murata gives the coil 20 at least at 500 MHz
TOLERANCE = {"C": .1, "L": .2}             # assumed: +-0.1 pF, +-0.2 nH, the usual narrow grade
RADIO = dict(tx=(14.5, "802.11b, 16 dBm - 1.5 dB"), rx=(-88., "1 Mbit/s, -90 dBm + 2 dB"), rx54=(-69., "54 Mbit/s, -71 dBm + 2 dB"))
PEER = dict(tx=15., rx=-90., gain=0.)      # assumed: a common router, dBm and dBi
GAIN = dict(peak=2.8, average=-1.6)        # sheet p2. The average is the total efficiency on the maker's board, its mismatch included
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


def bare(gamma, phase, f, shift=0.):
    """Impedance of the antenna itself, when the maker's board has this reflection behind its two parts. shift moves the resonance."""
    g, w = gamma * np.exp(1j * phase), 2 * pi * f * (1 - shift)
    z = 50 * (1 + g) / (1 - g)
    return 1 / (1 / z - 1 / (1j * w * MAKER[0][1] * 1e-9)) - 1 / (1j * w * MAKER[1][1] * 1e-12)


def search(first, second, f, gamma=GAMMA, phases=24, shifts=SHIFTS):
    """For each phase and shift: worst return loss at the radio as fitted, with R10 as 0 ohm, and with the best two parts, tolerances included."""
    rows = []
    for shift, k in product(shifts, range(phases)):
        za = bare(gamma, 2 * pi * k / phases, f, shift)

        def worst(c):
            q = [seen(za, first, second, c, f, s) for s in product((-1, 0, 1), repeat=3)]
            return max(float(a.max()) for a, _ in q), min(float(b.min()) for _, b in q)
        ranked = sorted((float(seen(za, first, second, c, f)[0].max()), i, c) for i, c in enumerate(product(SHUNTS, SERIES, SHUNTS)) if (c[0] is None or c[0][0] == "C") and sum(p is not None for p in c) <= 2)
        best = min((*worst(c), i, c) for i, (_, _, c) in enumerate(ranked[:12]))
        row = dict(shift=shift, phase=360 * k / phases, parts=best[3])
        for name, (g, power) in dict(fitted=worst(FITTED), zero=worst((None, None, None)), tuned=best[:2]).items():
            row[name + "_dB"], row[name + "_power_dB"] = -20 * log10(g), 10 * log10(power)
        rows.append(row)
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", type=Path)
    args = cli.parse_args()
    board = routing.load(args.pcb, args.pcb.with_suffix(".kicad_pro"))
    lines, (first, second) = feed(board, ch.Fields(board.stack), BAND)
    loss = [10 * log10(float(np.abs(2 / (a + b / 50 + c * 50 + d)).min()) ** 2) for a, b, c, d in (first, second)]
    print(f"{args.pcb.name}: feed {lines[0].mm:.2f} + {lines[1].mm:.2f} mm, loss {-loss[0]:.2f} + {-loss[1]:.2f} dB into 50 ohm at 2400 to 2483.5 MHz")
    print("The maker gives the antenna up to 2500 MHz, so all channels are inside its sheet")
    rows = search(first, second, BAND)
    low = lambda key, some=rows: min(r[key] for r in some)  # noqa: E731
    print("Return loss at the radio and power into the antenna, at worst over all phases and tolerances, antenna at the limit of its sheet (7.2 dB):")
    for shift in SHIFTS:
        some = [r for r in rows if r["shift"] == shift]
        print(f"  resonance {shift:+.1%}: as fitted {low('fitted_dB', some):.1f} dB, {low('fitted_power_dB', some):.1f} dB | R10 0 ohm, CW29 empty {low('zero_dB', some):.1f} dB, "
              f"{low('zero_power_dB', some):.1f} dB | two parts chosen after a measurement {low('tuned_dB', some):.1f} dB, {low('tuned_power_dB', some):.1f} dB")
    print(f"As fitted the best phase gives {max(r['fitted_dB'] for r in rows):.1f} dB. The values for our board need the measured impedance, for example:")
    for r in rows[:24:6]:
        print(f"  phase {r['phase']:3.0f}: {r['fitted_dB']:.1f} -> {r['tuned_dB']:.1f} dB with " + ", ".join(f"{n} {p[1]:g} {'nH' if p[0] == 'L' else 'pF'}" for n, p in zip(("CW28", "R10", "CW29"), r["parts"]) if p))
    into = low("fitted_power_dB")
    print(f"Link with the average gain {GAIN['average']} dBi (sheet), as fitted, worst phase and shift, router {PEER['tx']:g} dBm and {PEER['rx']:g} dBm (assumed), {FADE:g} dB for walls and fading (assumed):")
    for metres in (3, 10, 30):
        up = RADIO["tx"][0] + into + GAIN["average"] + PEER["gain"] - path_loss(metres) - PEER["rx"] - FADE
        down, fast = (PEER["tx"] + PEER["gain"] + into + GAIN["average"] - path_loss(metres) - RADIO[k][0] - FADE for k in ("rx", "rx54"))
        print(f"  {metres:2} m: sending {up:+.0f} dB, receiving 1 Mbit/s {down:+.0f} dB, 54 Mbit/s {fast:+.0f} dB")
    print("NOT PROVABLE: the figures above hold only if the antenna on our ground is as good as on the maker's board. Not calculated here, measured in R9.10")


if __name__ == "__main__":
    main()
