"""Loss, mismatch, skew and eye of the HDMI and USB 2.0 pairs from the copper of a board file, protection parts and stubs included.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/pair_link.py hdmi|usb board.kicad_pcb [--json out.json]

Each line of a pair is a chain of its real sections and vias in the odd mode (channel.py); the pair is the mean of its two lines, the skew their
difference. HDMI limits: specification 1.3a (table 4-16, figure 4-18, table 4-20). USB limits: specification 2.0 (7.1.2.2 templates 1, 4 and 6,
7.1.6.2). Neither maker figures of the H616 PHY nor of its package exist, so drive, edge and pad capacitance are assumed with a range, and a result
that rests on them is "NOT PROVABLE". Lands are in it (lands.py), without them only with --no-lands. Connector bodies are not: no model of the makers.
"""
import argparse
from itertools import product
import json
from pathlib import Path

import numpy as np

from rea_hardware import routing, sexpr

if __package__:
    from . import channel as ch, lands
else:
    import channel as ch
    import lands

# HDMI 1.3a: 10 bits per character. 594 MHz is HDMI 2.0, whose text is not at hand: figures for it are for information.
HDMI_MODES = {"720p60": 74.25, "1080p60": 148.5, "2160p30": 297., "2160p60": 594.}
HDMI_PAIRS = {"HTXC": ("HDMI1.11", "HDMI1.12"), "HTX0": ("HDMI1.8", "HDMI1.9"), "HTX1": ("HDMI1.5", "HDMI1.6"), "HTX2": ("HDMI1.2", "HDMI1.3")}
TVS_HDMI = .25e-12                            # TPESD0P2RF-02LS p1, maximum
SOC_PF_HDMI = (.5, 2.)                        # assumed: pad and package
SOURCE_OHM = (50., 75., 1000.)                # assumed: per line, with source termination or without (1.3a recommends one for higher speeds)
EDGE_HDMI = 75. / .6                          # ps, 0 to 100 %: 20 to 80 % in 75 ps, the fastest table 4-16 allows
USB_PORTS = {"USB0": (("U1.J20", "U1.J19"), ("ED11", "ED28"), {"A": ("TYPEC1.A6", "TYPEC1.A7"), "B": ("TYPEC1.B6", "TYPEC1.B7")}),
             "USB1": (("U1.M20", "U1.M19"), ("ED12", "ED29"), {"A": ("TYPEC2.A6", "TYPEC2.A7"), "B": ("TYPEC2.B6", "TYPEC2.B7")}),
             "USB2": (("U1.K20", "U1.K19"), ("ED15",), {"-": ("J1.6", "J1.5")}), "USB3": (("U1.L20", "U1.L19"), ("ED15",), {"-": ("J1.4", "J1.3")})}
TVS_USB = dict.fromkeys(("ED11", "ED12", "ED28", "ED29"), .15e-12) | {"ED15": .8e-12}      # one line to GND, maximum: PESD5V0R1BSF p4; RCLAMP0524P p2 (TABLES.md)
CONTACT = .5e-12                              # assumed: the open contact of the unused side of the receptacle
SOC_PF_USB = (1., 10.)                        # assumed low end; 10 pF is the most the guideline in USB 7.1.6.2 allows a transceiver
EDGE_USB = (300., 500.)                       # ps, 10 to 90 %: 500 is the least allowed at the connector, faster ones assumed for the driver
BIT_USB = 1e12 / 480e6
# The edge of the TDR, as a low pass for a rise time of 1 from 10 to 90 %. USB 7.1.6.2 asks for 400 ps and names neither the shape nor the levels; 10 to 90 %
# is what the same standard uses for its other rise times (7.1.2.1, 7.1.2.2). "boxcars": Tektronix 55W-14601-2 filters with a "double-boxcar averaging
# technique, that is equivalent to convolving the waveform with a triangular pulse" and names 400 ps for USB. The other two are assumed. Judged by the worst.
SHAPES = {"linear": lambda x: np.sinc(x / .8), "boxcars": lambda x: np.sinc(x / (2 - 2 * .2 ** .5)) ** 2, "gaussian": lambda x: np.exp(-2 * (np.pi * x / 2.5631) ** 2)}


class Pair:
    """The two lines of a pair, each in the odd mode. caps: {net: [(x, y, farad)]}."""

    def __init__(self, board, fields, ends, f, caps, wide=()):
        self.lines = [ch.Line(board, net, a, b) for net, a, b in ends]
        self.chains = [ch.Chain(x, fields, f, mate=y, caps=caps.get(x.net, ())) for x, y in zip(self.lines, self.lines[::-1])]
        if wide is not None:
            pads = {f"{p.ref}.{p.num}": p for p in board.pads}
            for c, (net, _, pin), (mate, *_) in zip(self.chains, ends, ends[::-1]):
                lands.at_end(c, board, pads[pin], mate, wide)
        self.f = f
        self.coupled = [sum(x.steps[i, 2] for i, *_ in ch.beside(x, y)) / x.mm for x, y in zip(self.lines, self.lines[::-1])]

    def through(self, zs, ys, yl):
        """Differential voltage at the far end for 1 V behind zs in each line."""
        return np.mean([c.drive(zs, ys, yl)[0][-1] for c in self.chains], axis=0)

    def back(self, ohm, y_soc):
        """Reflection seen from the connector, reference ohm per line, for the admittance y_soc at the far (SoC) end."""
        out = []
        for c in self.chains:
            a, b, cc, d = c.abcd()                          # from the SoC to the connector: turn it round
            z = (d + b * y_soc) / (cc + a * y_soc)
            out.append((z - ohm) / (z + ohm))
        return np.mean(out, axis=0)

    def delay_ps(self, ohm, rise_s=1e-10):
        """Crossing of half the final value of each line, matched ends."""
        wave = ch.Wave(4e-9, 2, 4096)
        out = []
        for line, mate, c in zip(self.lines, self.lines[::-1], self.chains):
            c = ch.Chain(line, c.fields, wave.f, mate=mate, caps=c.caps)
            p = wave.pulse(c.drive(ohm, 0, 1 / ohm)[0][-1], rise_s)[: wave.per]
            k = int(np.argmax(p > .5 * p[wave.per // 2]))
            level = .5 * p[wave.per // 2]
            out.append(1e12 * (wave.t[k - 1] + (level - p[k - 1]) / (p[k] - p[k - 1]) * wave.ui / wave.per))
        return out


def smatrix(chain, ohm):
    a, b, c, d = chain.abcd()
    den = a + b / ohm + c * ohm + d
    return (a + b / ohm - c * ohm - d) / den, 2 / den


def tdr(pair_at, ohm, y_soc, rise_10_90_ps, look_ps=8000, before_ps=500, shape="linear"):
    """(t ps, differential ohm) on the screen of a TDR at the connector. pair_at: f -> Pair. t = 0: middle of the edge at the connector.
    The record begins before_ps earlier, as USB 7.1.6.2 asks: the edge shows what lies behind the connector before its middle arrives."""
    wave = ch.Wave(20e-9, 2, 8192)                                # 2.4 ps a sample: the limits are judged by counting them
    g = pair_at(wave.f).back(ohm, y_soc(wave.f))
    rho = wave.pulse(g * SHAPES[shape](wave.f * rise_10_90_ps * 1e-12), 0.)
    step = wave.ui / wave.per * 1e12
    at = np.arange(-round(before_ps / step), round(look_ps / step))   # the record is periodic, so times before 0 are its end
    return at * step, 2 * ohm * (1 + rho[at]) / (1 - rho[at])


def screens(pair_at, ohm, y_soc, rise_10_90_ps):
    """outside() of the edge that gives the longest excursion, and the longest one in ps for every shape of the edge."""
    seen = {k: outside(*tdr(pair_at, ohm, y_soc, rise_10_90_ps, shape=k)) for k in SHAPES}
    return dict(max(seen.values(), key=lambda r: (not r["ok"], r["longest_ps"])), by_shape={k: r["longest_ps"] for k, r in seen.items()})


def mask(wave, p, low, points, over):
    """Least height over the mask in units of the settled level, over all patterns. points: [(from UI, to UI, level)] of the opening round the best centre."""
    folded = np.abs(wave.fold(p)).sum(axis=0)
    e = 2 * np.abs(wave.fold(p)).max(axis=0) - folded           # worst one at each phase, sign settled by the largest cursor
    top = folded.max()
    best = -np.inf
    for shift in range(wave.per):
        q = np.roll(e, -shift)
        best = max(best, min(float(q[int(a * wave.per): int(b * wave.per) + 1].min()) * low - level for a, b, level in points))
    return best, top * over


def hdmi(board, fields, wide=()):
    """wide: {ref: width of its lands in mm}, to try another width; None leaves every land out."""
    out = {}
    pads = {f"{p.ref}.{p.num}": p for p in board.pads}
    for name, pins in HDMI_PAIRS.items():
        nets = [f"{name}_{s}" for s in "PN"]
        ends = [(n, next(k for k, p in pads.items() if p.net == n and p.ref == "U1"), pin) for n, pin in zip(nets, pins)]
        caps = {n: [(p.x, p.y, TVS_HDMI) for p in board.pads if p.net == n and p.ref.startswith("ED")] for n in nets}
        if wide is not None:
            for n, m in zip(nets, nets[::-1]):
                caps[n] += lands.shunts(board, fields, n, m, pins, wide)

        def pair(f, caps=caps):
            return Pair(board, fields, ends, f, caps, wide)
        f = np.array([m * 5e6 for m in HDMI_MODES.values()])
        p, bare = pair(f), pair(f, {})
        s = [np.mean([smatrix(c, 50.)[i] for c in q.chains], axis=0) for q in (p, bare) for i in (0, 1)]
        sweep = pair(np.linspace(5e7, 2.97e9, 150))
        t, z = tdr(pair, 50., lambda f: 1 / 50. + 0j * f, 200.)
        delay = p.delay_ps(50.)
        row = dict(mm=[x.mm for x in p.lines], coupled=p.coupled, delay_ps=delay, skew_ps=abs(delay[0] - delay[1]), tdr=(float(z.min()), float(z[t > 50].max())), modes={})
        for k, (mode, mhz) in enumerate(HDMI_MODES.items()):
            ui = 1e-7 / mhz
            wave = ch.Wave(ui, 24, 96)
            q = pair(wave.f)
            eyes = {}
            for zs, pf in product(SOURCE_OHM, SOC_PF_HDMI):
                y = 2j * np.pi * wave.f * pf * 1e-12
                h = q.through(zs, y, 1 / 50.) * (zs + 50.) / 50.
                eyes[zs, pf] = mask(wave, wave.pulse(h, min(EDGE_HDMI * 1e-12, ui)), 400., [(.25, .75, 200.), (.15, .85, 0.)], 600.)
            inside = sweep.f <= mhz * 5e6
            back = np.abs(np.mean([smatrix(c, 50.)[0] for c in sweep.chains], axis=0))
            row["modes"][mode] = dict(return_dB=-20 * np.log10(abs(s[0][k])), worst_return_dB=float(-20 * np.log10(back[inside].max())), loss_dB=-20 * np.log10(abs(s[1][k])),
                                      bare_return_dB=-20 * np.log10(abs(s[2][k])), skew_limit_ps=.15e12 * ui, eyes=eyes)
        out[name] = row
    return out


def usb(board, fields, wide=()):
    out = {}
    pads = {f"{p.ref}.{p.num}": p for p in board.pads}
    for name, (balls, tvs, sides) in USB_PORTS.items():
        nets = f"{name}_DP", f"{name}_DM"
        for side, pins in sides.items():
            ends = [*zip(nets, balls, pins)]
            caps = {}
            for n in nets:
                # one diode for each line, in an array or alone. Its capacitance counts once, whatever number of lands it has on the line
                pins_of = [p for p in board.pads if p.net == n and p.ref in tvs]
                caps[n] = [(p.x, p.y, TVS_USB[p.ref] / len(pins_of)) for p in pins_of]
                caps[n] += [(p.x, p.y, CONTACT) for k, p in pads.items() if p.net == n and p.ref.startswith("TYPEC") and k not in pins]
            if wide is not None:
                for n, m in zip(nets, nets[::-1]):
                    caps[n] += lands.shunts(board, fields, n, m, pins, wide)

            def pair(f, caps=caps):
                return Pair(board, fields, ends, f, caps, wide)
            wave = ch.Wave(1e-12 * BIT_USB, 16, 128)
            q = pair(wave.f)
            send, take = {}, {}
            for ohm, pf, edge in product((40.5, 49.5), SOC_PF_USB, EDGE_USB):
                y = 2j * np.pi * wave.f * pf * 1e-12
                # the driver is a current source over its termination: 400 mV into 45 ohm. Template 1 at the connector, level -10 % of VHSOH
                h = q.through(ohm, y, 1 / 45.) * (ohm + 45.) / 45.
                send[ohm, pf, edge] = mask(wave, wave.pulse(h, edge / .8 * 1e-12), 360., [(.375, .625, 300.), (.075, .925, 0.)], 440.)
                g = np.mean([receive(c, 45., y + 1 / ohm) for c in q.chains], axis=0)
                got = mask(wave, wave.pulse(g, 500 / .8 * 1e-12), 1., [(.4, .6, 0.)], 1.)[0]
                take[ohm, pf, edge] = got
            f = np.array([240e6])
            s11, s21 = (np.mean([smatrix(c, 45.)[i] for c in pair(f).chains], axis=0)[0] for i in (0, 1))
            screen = {pf: screens(pair, 45., lambda f, pf=pf: 1 / 45. + 2j * np.pi * f * pf * 1e-12, 400.) for pf in SOC_PF_USB}
            delay = q.delay_ps(45.)
            out[f"{name} {side}".rstrip(" -")] = dict(mm=[x.mm for x in q.lines], stub_mm=[sum(mm for _, mm in x.hang) for x in q.lines], coupled=q.coupled, skew_ps=abs(delay[0] - delay[1]),
                                                      loss_dB=-20 * np.log10(abs(s21)), return_dB=-20 * np.log10(abs(s11)), send=send, take=take,
                                                      tdr=screen)
    return out


def receive(chain, zs, yl):
    """Voltage at the SoC for 1 V behind zs at the connector, times the divider of a matched line (2)."""
    a, b, c, d = chain.abcd()                               # reciprocal two-port, looked through from the other end: A and D change places
    return (1 + zs / 45.) / (d + b * yl + zs * (c + a * yl))


def outside(t, z, lo=70., hi=110., window=1400., longest=800.):
    """USB 7.1.6.2: (least, most ohm, ps outside 70 to 110 ohm in total, longest single excursion ps, ohm at the end, ok).
    The end is 8 ns, what the standard asks for an A connector (4 ns for a B). An excursion open at either end of the record is an error."""
    bad = (z < lo) | (z > hi)
    if bad[0] or bad[-1]:
        raise ValueError("the record cuts an excursion off")
    step = t[1] - t[0]
    runs, n = [], 0
    for x in [*bad, False]:
        if x:
            n += 1
        elif n:
            runs.append(n * step)
            n = 0
    where = t[bad]
    span = float(where[-1] - where[0]) if len(where) else 0.
    longest_run = max(runs, default=0.)
    return dict(least=float(z.min()), most=float(z.max()), span_ps=span, longest_ps=float(longest_run), end=float(z[-1]), ok=bool(span <= window and longest_run <= longest and 80 <= z[-1] <= 100))


def show_hdmi(rows):
    bad = 0
    print("HDMI. SoC driver, edge and package are assumed. TP1 mask of 1.3a: 200 mV at 0.25 to 0.75 of the bit")
    for name, r in rows.items():
        print(f"\n{name}: {r['mm'][0]:.2f} and {r['mm'][1]:.2f} mm, coupled {min(r['coupled']):.0%}, skew in the pair {r['skew_ps']:.1f} ps, impedance {r['tdr'][0]:.0f} to {r['tdr'][1]:.0f} ohm at 200 ps edges")
        for mode, m in r["modes"].items():
            worst = min(m["eyes"], key=lambda k: m["eyes"][k][0])
            best = max(v[0] for v in m["eyes"].values())
            high, top = m["eyes"][worst]
            fail = mode != "2160p60" and (m["skew_ps_left"] < 0 or best < 0)
            bad += fail
            verdict = "FAIL" if fail else "NOT SUPPORTED, under the mask in every assumed case" if best < 0 else "NOT PROVABLE" + (", limits of 1.3a used beyond their range" if mode == "2160p60" else "")
            print(f"  {mode:8} {verdict}: return loss {m['return_dB']:.1f} dB at half the bit rate ({m['bare_return_dB']:.1f} without diodes), {m['worst_return_dB']:.1f} worst below it, loss {m['loss_dB']:.2f} dB, "
                  f"skew uses {r['skew_ps'] / m['skew_limit_ps']:.0%} of {m['skew_limit_ps']:.0f} ps, eye over the mask {high:+.0f} mV at worst (source {worst[0]:g} ohm, {worst[1]:g} pF), {best:+.0f} at best, peak {top:.0f} of 780 mV")
    d = {n: np.mean(r["delay_ps"]) for n, r in rows.items()}
    spread = max(d.values()) - min(d.values())
    print(f"\nSkew between pairs {spread:.0f} ps, {max(d, key=d.get)} last. Allowed 0.2 characters: " + ", ".join(f"{mode} {2e5 / mhz:.0f} ps" for mode, mhz in HDMI_MODES.items()))
    return bad


def show_usb(rows):
    bad = 0
    print("USB 2.0 high speed. Transceiver capacitance and driver edge are assumed. Diodes at their maximum")
    for name, r in rows.items():
        ws = min(r["send"], key=lambda k: r["send"][k][0])
        bs = max(r["send"].values(), key=lambda v: v[0])[0]
        wt, bt = min(r["take"].values()), max(r["take"].values())
        t = {pf: s for pf, s in r["tdr"].items()}
        ok = [s["ok"] for s in t.values()]
        fail = bs < 0 or not any(ok) or 150 * bt < 100
        bad += fail
        print(f"\n{name}: {'FAIL' if fail else 'NOT PROVABLE'}. {r['mm'][0]:.2f} and {r['mm'][1]:.2f} mm, stubs {r['stub_mm'][0]:.2f} and {r['stub_mm'][1]:.2f} mm, coupled {min(r['coupled']):.0%}, skew {r['skew_ps']:.1f} ps, "
              f"at 240 MHz loss {r['loss_dB']:.2f} dB, return loss {r['return_dB']:.1f} dB")
        print(f"  sending, template 1 at the connector: {r['send'][ws][0]:+.0f} mV over the mask at worst ({ws[0]:g} ohm, {ws[1]:g} pF, {ws[2]:g} ps), {bs:+.0f} at best, peak {max(v[1] for v in r['send'].values()):.0f} of 475 mV")
        print(f"  receiving: the least eye of template 4 (150 mV) arrives as {150 * wt:.0f} to {150 * bt:.0f} mV at the ball. A receiver must see 150 mV (squelch lifts at 100 to 150 mV)")
        for pf, s in t.items():
            print(f"  impedance from the connector with {pf:g} pF in the SoC: {s['least']:.0f} to {s['most']:.0f} ohm, outside 70 to 110 for {s['longest_ps']:.0f} ps at once (800 allowed; "
                  + ", ".join(f"{k} edge {v:.0f}" for k, v in s["by_shape"].items()) + f"), over {s['span_ps']:.0f} ps (1400), "
                  f"end {s['end']:.0f} ohm: {'keeps' if s['ok'] else 'breaks'} 7.1.6.2")
    return bad


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("bus", choices=("hdmi", "usb"))
    cli.add_argument("pcb", type=Path)
    cli.add_argument("--json", type=Path)
    cli.add_argument("--no-lands", action="store_true", help="only the tracks, as until 1 Jan 2027")
    cli.add_argument("--wide", nargs="*", default=(), metavar="REF=MM", help="another width of the lands of a part")
    args = cli.parse_args()
    board, root = routing.load(args.pcb, args.pcb.with_suffix(".kicad_pro")), sexpr.load(args.pcb)
    fields = ch.Fields(board.stack)
    nets = {n for n in board.nets() if n.startswith("HTX" if args.bus == "hdmi" else "USB")}
    fields.returns = ch.Returns(board, root, nets, False)
    fields.openings = lands.openings(board, root, nets)
    rows = (hdmi if args.bus == "hdmi" else usb)(board, fields, None if args.no_lands else {r: float(w) for r, w in (x.split("=") for x in args.wide)})
    if args.bus == "hdmi":
        for r in rows.values():
            for m in r["modes"].values():
                m["skew_ps_left"] = m["skew_limit_ps"] - r["skew_ps"]
    print(f"{args.pcb.name}, planes at the vias {fields.returns.planes}")
    print("Openings in the plane under lands, read from the fill: " + ("; ".join(f"{k} " + " ".join(f"{x:.2f}" for x in v) for k, v in sorted(fields.openings.items())) or "none"))
    bad = (show_hdmi if args.bus == "hdmi" else show_usb)(rows)
    if args.json:
        args.json.write_text(json.dumps(rows, indent=1, default=lambda x: x.item() if hasattr(x, "item") else str(x), skipkeys=True))
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
