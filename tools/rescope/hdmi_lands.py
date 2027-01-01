"""Mini HDMI lands of HDMI1 by width: odd-mode impedance inside the lands, what a TDR at the connector sees, and the eye at TP1. Calculated, not measured.

    PYTHONPATH=<rea-hardware>/src python3 tools/rescope/hdmi_lands.py BOARD.kicad_pcb [WIDTH_MM...]

Input: the board with its .kicad_pro; widths, else 0.20, 0.23 and 0.25. Lands 1.2 mm long at 0.4 mm pitch, GND land, line, line, GND land, GND plane under the prepreg.
Contact: none, the solder tail of 0.15 mm (XKB drawing A71-05H4-111N1) with an assumed height of 0.15 mm with its solder, or, as a bound, solder as wide as the land to the
same height. pair_link.py runs the track of 0.1 mm to the middle of the land and leaves the land out; here the land is a section of its own over its full length.
Output: tables. HDMI 1.3a sets no impedance for a source. The figures for sink and cable, 85 to 115 ohm with one excursion to 75 to 125 ohm under 250 ps (tables 4-20, 4-21), and
for the type C connector, 75 to 125 ohm (p18), are printed beside it, all at a rise of 200 ps."""
import sys
from itertools import product
from math import pi
from pathlib import Path

import numpy as np

import channel as ch
import pair_link as pl
from rea_hardware import quasitem as qt, routing, sexpr

PITCH, LONG, TAIL, HIGH = .4, 1.2, .15, .15
PINS = {"bare land": None, "contact": TAIL, "solder over the land": 0.}


def section(w, h, t, dk, pin=None, resolution=16):
    """(C F/mm, L H/mm, ohm differential) of one line in the odd mode. Half of the cross section: mirror plane, line, GND land, open side."""
    lands = [(PITCH / 2 - w / 2, PITCH / 2 + w / 2, 1.), (1.5 * PITCH - w / 2, 1.5 * PITCH + w / 2, 0.)]
    tops = [(h, h + t)] + ([] if pin is None else [(h + t, h + t + HIGH)])
    xm, ym = [0., 1.5 * PITCH + 2.], [0., h, h + t, h + t + 2.] + [y for _, y in tops]
    boxes = []
    for a, b, v in lands:
        for k, (lo, hi) in enumerate(tops):
            half = (b - a) / 2 if not k or not pin else pin / 2
            boxes.append(((a + b) / 2 - half, (a + b) / 2 + half, lo, hi, v))
            xm += boxes[-1][:2]
    x, y = (qt._axis(m, min(h, w) / resolution) for m in (xm, ym))
    X, Y = np.meshgrid(x, y)
    bc = np.full_like(X, np.nan)
    bc[0, :] = bc[:, 0] = 0
    for a, b, lo, hi, v in boxes:
        bc[(X > a - 1e-9) & (X < b + 1e-9) & (Y > lo - 1e-9) & (Y < hi + 1e-9)] = v
    er = np.where((y[:-1] + y[1:])[:, None] / 2 < h, dk, 1.) * np.ones((1, len(x) - 1))
    c, air = (float(qt._energy(x, y, e, bc).sum()) * qt.EPS0 for e in (er, np.ones_like(er)))
    return c * 1e-3, 1 / (qt.C0 ** 2 * air) * 1e-3, 2 / (qt.C0 * (c * air) ** .5)


def with_land(pair, lands, cl, t, w):
    """Puts the land over its full length in place of the track inside it."""
    f = pair.f
    for chain in pair.chains:
        line, land = chain.line, lands[chain.line.net]
        for k, step in enumerate(line.steps):
            mm, (x, y), (dx, dy) = step[2], step[3:5], step[5:7]
            inside = np.mean([abs(x + s * mm * dx - land.x) < .1 and abs(y + s * mm * dy - land.y) < LONG / 2 for s in np.linspace(-.5, .5, 201)])
            if inside and line.layer(k) == "F.Cu":
                i = chain.at[k]
                chain.parts[i] = (*chain.parts[i][:3], mm * (1 - inside) + 1e-9)
        r = 2 * np.sqrt(pi * f * 4e-7 * pi * ch.RHO * 1e-3) / (2 * (w + t)) * 1.3
        chain.parts.append(("line", r + 2j * pi * f * cl[1], 2j * pi * f * cl[0] * (1 - 1j * ch.DF), LONG))
    return pair


def main():
    path = Path(sys.argv[1])
    widths = [float(x) for x in sys.argv[2:]] or [.20, .23, .25]
    board, root = routing.load(path, path.with_suffix(".kicad_pro")), sexpr.load(path)
    stack = board.stack
    h, dk = stack.gaps[0][:2]
    t = stack.cu_t["F.Cu"]
    print(f"F.Cu {t} mm, prepreg {h} mm, dielectric constant {dk}\n\nOhm differential inside the lands")
    found = {}
    for w, (name, pin) in product(widths, PINS.items()):
        found[w, name] = section(w, h, t, dk, pin)
        fine = section(w, h, t, dk, pin, 32)[2]
        twin = qt.solve(qt.Section(w, t, h, dk, PITCH - w, guard_gap=PITCH - w), "odd", resolution=16)["modal_ohm"] * 2 if pin is None else None
        print(f"  {w:.2f} mm, {name}: {found[w, name][2]:.1f} ohm, twice as fine {fine:.1f}" + (f", quasitem.py with the GND land as an endless guard {twin:.1f}" if twin else ""))
    fields = ch.Fields(stack)
    fields.returns = ch.Returns(board, root, {n for n in board.nets() if n.startswith("HTX")}, False)
    pads = {f"{p.ref}.{p.num}": p for p in board.pads}
    cases = [("track only, as pair_link.py", None, None)] + [(f"{w:.2f} mm, {n}", w, found[w, n]) for w, n in found]
    print("\nAt the connector, SoC end matched: lowest and highest ohm, and the time under 85, 75 ohm. Then the least eye over the mask at TP1 in mV and the change against the bare 0.20 mm land")
    base = {}
    for name, pins in pl.HDMI_PAIRS.items():
        nets = [f"{name}_{s}" for s in "PN"]
        ends = [(n, next(k for k, p in pads.items() if p.net == n and p.ref == "U1"), pin) for n, pin in zip(nets, pins)]
        caps = {n: [(p.x, p.y, pl.TVS_HDMI) for p in board.pads if p.net == n and p.ref.startswith("ED")] for n in nets}
        lands = {n: pads[pin] for n, pin in zip(nets, pins)}
        for title, w, cl in cases:
            def pair(f):
                p = pl.Pair(board, fields, ends, f, caps, None)
                return p if w is None else with_land(p, lands, cl, t, w)
            out = []
            for rise in (200., 100.):
                at, z = pl.tdr(pair, 50., lambda f: 1 / 50. + 0j * f, rise)
                step, seen = at[1] - at[0], at > 50
                out.append(f"{rise:g} ps rise {z[seen].min():.1f} to {z[seen].max():.1f} ohm, {step * (z[seen] < 85).sum():.0f} / {step * (z[seen] < 75).sum():.0f} ps")
            for mode in ("720p60", "1080p60"):
                ui = 1e-7 / pl.HDMI_MODES[mode]
                wave = ch.Wave(ui, 24, 96)
                q = pair(wave.f)
                eyes = []
                for zs, pf in product(pl.SOURCE_OHM, pl.SOC_PF_HDMI):
                    hh = q.through(zs, 2j * pi * wave.f * pf * 1e-12, 1 / 50.) * (zs + 50.) / 50.
                    eyes.append(pl.mask(wave, wave.pulse(hh, pl.EDGE_HDMI * 1e-12), 400., [(.25, .75, 200.), (.15, .85, 0.)], 600.)[0])
                low = min(eyes)
                base.setdefault((name, mode), low) if w == widths[0] else None
                out.append(f"{mode} {low:+.1f} mV" + (f" ({low - base[name, mode]:+.1f})" if (name, mode) in base else ""))
            print(f"  {name} {title}: " + "; ".join(out), flush=True)


if __name__ == "__main__":
    main()
