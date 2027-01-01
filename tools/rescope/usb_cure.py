"""USB0 and USB1 with changed ESD parts, lands, tracks or openings in the plane, before a board with them exists: how long the impedance stays outside 70 to 110 ohm.

    PYTHONPATH=<rea-hardware>/src python3 tools/rescope/usb_cure.py BOARD.kicad_pcb [--cases]

With --cases the board as it is, with its own parts and openings, and the standing cases. The factory finishes the pair to TARGET +/-10 % (impedance table of the
order) and moves the width for it, so the finished impedance is varied and not the width.

This is the study that chose the part, made for h15f (md5 1980e4c3) with its RClamp0502A, so the list below names ED11 and ED12 alone. Study.case() takes any board.
10 pF assumed in the SoC, 0.5 pF for each open contact, ESD parts at the maximum of their sheets, TDR of pair_link.py. Per case and side: ps (limit 800) for the linear,
the double-boxcar and the Gaussian edge (pair_link.SHAPES), judged by the worst, the
ohm at the shoulder of the connector (the flattest place of the curve between 85 and 60 ohm, on its way down to the dip of the SoC), both again with 10 % more
capacitance in all lands and the ESD part, and the least eye over template 1. Near 70 ohm at the shoulder the time reacts strongly to small changes.
Left out: where a new part would stand (it takes the place of ED11, ED12 and keeps their tracks), and the tracks inside an opening (kept as over the plane)."""
from dataclasses import replace
from itertools import product
from pathlib import Path
import sys

import numpy as np

from rea_hardware import routing, sexpr

if __package__:
    from . import channel as ch, lands, pair_link as pl
else:
    import channel as ch
    import lands
    import pair_link as pl


TARGET = 90.        # differential ohm of USB in the impedance table


class Study:
    def __init__(self, path):
        self.board = routing.load(path, path.with_suffix(".kicad_pro"))
        self.fields = ch.Fields(self.board.stack)
        root, nets = sexpr.load(path), {n for n in self.board.nets() if n.startswith("USB")}
        self.fields.returns = ch.Returns(self.board, root, nets, False)
        self.openings = self.fields.openings = lands.openings(self.board, root, nets)
        self.pads = {f"{p.ref}.{p.num}": p for p in self.board.pads}

    def lands(self, net, mate, tvs, pins, esd, more, contact):
        """[(x, y, F)] of everything that hangs on one line: open contacts, ESD part, their lands. esd: (pF of the part, lands on it, pF of each land, or None: as on the board). None: the part and the lands of the board."""
        out = [(p.x, p.y, contact) for k, p in self.pads.items() if p.net == net and p.ref.startswith("TYPEC") and k not in pins]
        held = [p for p in self.board.pads if p.net == net and p.ref in tvs]
        pf, count, land = esd or (1e12 * pl.TVS_USB[held[0].ref], len(held), None)
        out += [(p.x, p.y, pf * 1e-12 * more / len(held)) for p in held]
        for p in self.board.pads:
            if p.net != net or p.ref == "U1" or f"{p.ref}.{p.num}" in pins:
                continue
            if p.ref in tvs and land is not None:
                out.append((p.x, p.y, count * land * 1e-12 * more / len(held)))
                continue
            x, y, farad = next(s for s in lands.shunts(self.board, self.fields, net, mate, pins) if s[:2] == (p.x, p.y))
            out.append((x, y, farad * more))
        return out

    @staticmethod
    def coupled(chain):
        """Differential ohm of the pair on In2: the middle value over the length of its steps."""
        at = int(abs(chain.f - 1e9).argmin())
        z, mm = zip(*sorted((2 * float(np.sqrt((q[1][at] / q[2][at]).real)), chain.line.steps[k, 2]) for k, i in enumerate(chain.at) if chain.line.layer(k) == "In2.Cu" for q in [chain.parts[i]]))
        return z[int(np.searchsorted(np.cumsum(mm), sum(mm) / 2))]

    def finish(self, chain, ohm, line_c):
        """Sets the lines to a finished impedance at the same delay: on In2 the coupled pair to ohm, on the outer layers as far off their own as ohm from TARGET."""
        inner = ohm / self.coupled(chain) if ohm else 1.
        for k, i in enumerate(chain.at):
            r = inner if chain.line.layer(k) == "In2.Cu" else ohm / TARGET if ohm else 1.
            q = chain.parts[i]
            chain.parts[i] = (q[0], q[1] * r, q[2] / r * line_c, *q[3:])

    def pair(self, port, side, esd=None, widths=None, openings=None, longer=1., shift=0., more=1., stub=None, ohm=None, line_c=1., contact=pl.CONTACT):
        """f -> pair_link.Pair of one side of a port, with the changes of case()."""
        balls, tvs, sides = pl.USB_PORTS[port]
        pins, nets = sides[side], (f"{port}_DP", f"{port}_DM")
        self.fields.openings = self.openings if openings is None else openings
        board = replace(self.board, tracks=[replace(t, w=widths.get(t.layer, t.w)) if t.net in nets else t for t in self.board.tracks]) if widths else self.board
        ends = [*zip(nets, balls, pins)]
        caps = {n: self.lands(n, m, tvs, pins, esd, more, contact) for n, m in zip(nets, nets[::-1])}

        def pair(f):
            self.fields.openings = self.openings if openings is None else openings
            kept = ch.Line.__init__

            def shorter(line, b, net, *ab):
                kept(line, b, net, *ab)
                if stub is not None:
                    self.shorten(line, net, tvs, stub)
            ch.Line.__init__ = shorter
            try:
                p = pl.Pair(board, self.fields, ends, f, {} if shift else caps, None)
            finally:
                ch.Line.__init__ = kept
            for c, (net, _, pin), (mate, *_) in zip(p.chains, ends, ends[::-1]):
                if shift:
                    self.place(c, caps[net], tvs, net, shift, f)
                kept = lands.of
                lands.of = lambda b, q, m, wide=(), opening=None: (lambda r: (r[0] * more, *r[1:]))(kept(b, q, m, wide, opening))
                try:
                    lands.at_end(c, board, self.pads[pin], mate)
                finally:
                    lands.of = kept
                if longer != 1:
                    c.parts = [(*q[:3], q[3] * longer) if q[0] == "line" and k in c.at and c.line.layer(int(np.flatnonzero(c.at == k)[0])) == "In2.Cu" else q for k, q in enumerate(c.parts)]
                if ohm or line_c != 1:
                    self.finish(c, ohm, line_c)
            return p
        return pair

    def case(self, port, side, pf=10., eye=True, **change):
        """widths: {layer: mm}. longer: factor on the length on In2. shift: ESD part with its lands moved this many mm towards the SoC.
        stub: mm of track to the ESD part that stay (None: as drawn). Returns ({shape of the edge: ps}, ohm at the shoulder, least eye).
        openings: {land: box} in place of those of the board. ohm: finished impedance of the pair on In2. line_c: factor on the capacitance of the lines.
        contact: F of each open contact."""
        pair = self.pair(port, side, **change)
        kept = {}

        def once(f):
            return kept.setdefault(len(f), None) or kept.update({len(f): pair(f)}) or kept[len(f)]
        seen = {k: pl.tdr(once, 45., lambda f: 1 / 45. + 2j * np.pi * f * pf * 1e-12, 400., shape=k) for k in pl.SHAPES}
        ps = {k: pl.outside(*v)["longest_ps"] for k, v in seen.items()}
        t, z = seen["linear"]
        soc = int(z.argmin())
        fall = (t > t[(z < 85).argmax()]) & (t < t[(z < 60).argmax()] if (z < 60).any() else t < t[soc])
        k = np.flatnonzero(fall)
        shoulder = float(z[k[np.gradient(z, t)[k].argmax()]])   # where the fall is flattest between 85 and 60 ohm
        least = None
        if eye:
            wave = ch.Wave(1e-12 * pl.BIT_USB, 16, 128)
            q = pair(wave.f)
            least = min(pl.mask(wave, wave.pulse(q.through(o, 2j * np.pi * wave.f * c * 1e-12, 1 / 45.) * (o + 45.) / 45., e / .8 * 1e-12), 360., [(.375, .625, 300.), (.075, .925, 0.)], 440.)[0]
                        for o, c, e in product((40.5, 49.5), pl.SOC_PF_USB, pl.EDGE_USB))
        return ps, shoulder, least

    def shorten(self, line, net, tvs, stub):
        """The stub that hangs nearest to the ESD part loses all but this many mm of the way to it."""
        part = [p for p in self.board.pads if p.net == net and p.ref in tvs]
        ends = {k: min(float(np.hypot(line.steps[min(k, len(line.steps) - 1), 3] - p.x, line.steps[min(k, len(line.steps) - 1), 4] - p.y)) for p in part) for k, _ in line.hang}
        if ends:
            at = min(ends, key=ends.get)
            line.hang = [(k, max(0., mm - max(0., ends[k] - stub)) if k == at else mm) for k, mm in line.hang]

    def place(self, chain, caps, tvs, net, shift, f):
        """Lumps along the line, those of the ESD part moved towards the SoC (the start of the chain)."""
        line = chain.line
        esd = {(p.x, p.y) for p in self.board.pads if p.net == net and p.ref in tvs}
        at = np.cumsum(line.steps[:, 2]) - line.steps[:, 2] / 2
        todo = []
        for x, y, farad in caps:
            k = int(np.hypot(line.steps[:, 3] - x, line.steps[:, 4] - y).argmin())
            if (x, y) in esd:
                k = int(abs(at - (at[k] - shift)).argmin())
            todo.append((int(chain.at[k]) + 1, farad))
        for i, farad in sorted(todo, reverse=True):
            chain.parts.insert(i, ("shunt", None, 2j * np.pi * f * farad))
            chain.at[chain.at >= i] += 1

    def show(self, title, sides=(("USB0", "A"), ("USB0", "B"), ("USB1", "A"), ("USB1", "B")), **k):
        cells = []
        for port, side in sides:
            ps, level, eye = self.case(port, side, **k)
            more, lower, _ = self.case(port, side, **{"more": 1.1, "eye": False, **k})
            cells.append(f"{port}{side} {' '.join(f'{v:.0f}' for v in ps.values())} / {' '.join(f'{v:.0f}' for v in more.values())} ps, {level:.1f} / {lower:.1f} ohm, {eye:+.0f} mV")
        print(f"{title:58s} | " + " | ".join(cells), flush=True)


# openings that the layout can hold (layout agent, step A of h15g): at most 0.5 mm of a line over each. TYPEC1.B6 and TYPEC2.B6: none, lines on In2 run there
IN1 = {"TYPEC1.A7": (126.64, 95.52, 128.04, 96.48), "TYPEC1.A6": (126.64, 95.52, 128.04, 96.48), "TYPEC1.B7": (126.64, 95.52, 128.04, 96.48),
       "TYPEC2.A7": (139.14, 95.52, 139.54, 96.), "TYPEC2.A6": (139.64, 95.52, 140.54, 96.4), "TYPEC2.B7": (139.64, 95.52, 140.54, 96.4)}
IN4 = {"ED11.1": (127.54, 95.5, 128.46, 95.8), "ED11.3": (127.48, 96.5, 128.46, 96.82), "ED11.4": (125.87, 96.5, 126.84, 96.82), "ED11.6": (125.86, 95.42, 126.85, 95.8),
       "ED12.1": (139.15, 94.4, 139.45, 94.88), "ED12.3": (140.15, 94.3, 140.45, 94.88), "ED12.4": (140.15, 95.52, 140.45, 96.5), "ED12.6": (139.15, 95.52, 139.45, 96.5)}


def cases(s):
    """The board as it is, with the standing cases that it has to be judged by. Its ESD parts at the maximum of pair_link.TVS_USB."""
    sides = ("USB0", "A"), ("USB0", "B"), ("USB1", "A"), ("USB1", "B")
    print("Openings read from the fill of this file: " + ("; ".join(f"{k} " + " ".join(f"{x:.2f}" for x in v) for k, v in sorted(s.openings.items())) or "none"))
    one = np.array([1e9])
    print("In2 pair as drawn, own calculation, differential ohm: " + ", ".join(f"{p}{q} " + " ".join(f"{s.coupled(c):.1f}" for c in s.pair(p, q)(one).chains) for p, q in sides))
    print("Longest time outside 70 to 110 ohm in ps with a linear, double-boxcar, Gaussian edge; limit 800, 10 pF in the SoC, 0.5 pF for an open contact if not said")
    for name, k in {"as drawn": {}, "lands and ESD part +10 %": {"more": 1.1}, "line capacitance +10 %": {"line_c": 1.1}, "open contact 1.0 pF": {"contact": 1e-12},
                    **{f"finished impedance {o:g} ohm": {"ohm": o} for o in (TARGET, .9 * TARGET, 1.1 * TARGET)},
                    **{f"{o:g} ohm, lands and ESD part +10 %": {"ohm": o, "more": 1.1} for o in (TARGET, .9 * TARGET)},
                    **{f"{o:g} ohm, open contact 1.0 pF": {"ohm": o, "contact": 1e-12} for o in (TARGET, .9 * TARGET)}}.items():
        row = [s.case(*q, eye=name == "as drawn", **k) for q in sides]
        worst = max(max(r[0].values()) for r in row)
        print(f"{name:42s} {'inside' if worst <= 800 else 'OVER  '} | " + " | ".join(f"{p}{q} " + "/".join(f"{v:.0f}" for v in r[0].values()) + (f" eye {r[2]:+.0f} mV" if r[2] is not None else "") for (p, q), r in zip(sides, row)), flush=True)

    def edge(low, high, over):
        """Where the worst edge of any path passes 800 ps. over(x): True on the bad side, which is the low end for ohm and the high end for pF."""
        for _ in range(8):
            mid = (low + high) / 2
            low, high = (low, mid) if over(mid) == over(high) else (mid, high)
        return (low + high) / 2

    def over(**k):
        return any(max(s.case(*q, eye=False, **k)[0].values()) > 800 for q in sides)
    for name, k in {"open contact 0.5 pF": {}, "open contact 1.0 pF": {"contact": 1e-12}, f"{.9 * TARGET:g} ohm": {"ohm": .9 * TARGET}}.items():
        bad = [over(pf=c, **k) for c in (3., 15.)]
        print(f"{name}: " + (f"800 ps reached with {edge(3., 15., lambda c: over(pf=c, **k)):.1f} pF in the SoC" if bad == [False, True]
                             else f"{'over' if bad[0] else 'inside'} 800 ps with 3 pF in the SoC, {'over' if bad[1] else 'inside'} with 15 pF"), flush=True)
    low, high = 72., 108.
    for name, k in {"as drawn": {}, "lands and ESD part +10 %": {"more": 1.1}}.items():
        bad = [over(ohm=o, **k) for o in (low, high)]
        print(f"{name}: " + (f"800 ps reached at a finished impedance of {edge(low, high, lambda o: over(ohm=o, **k)):.1f} ohm, over it below that" if bad == [True, False]
                             else f"{'over' if bad[0] else 'inside'} 800 ps at {low:g} ohm, {'over' if bad[1] else 'inside'} at {high:g}"), flush=True)


if __name__ == "__main__":
    s = Study(Path(sys.argv[1]))
    if sys.argv[2:] == ["--cases"]:
        cases(s)
        raise SystemExit
    s.openings = {}                                   # the study is that of a board without openings
    print("ps with a linear, double-boxcar and Gaussian edge as drawn / with 10 % more land and ESD capacitance (800 allowed), ohm at the shoulder of the connector as drawn / with 10 % more, least eye over the mask")
    h, dk = s.board.stack.gaps[-1][:2]
    one = 1e12 * lands.charge(((-.125, .125, 1., 0.),), h, s.board.stack.cu_t["B.Cu"], dk)[0] * (.3 + 2 * lands.END)      # land 0.25 x 0.30 on B.Cu, the track inside it not taken off
    dfn = (.8, 1, .116)
    thin = {"In2.Cu": .1, "F.Cu": .1, "B.Cu": .1}
    p = s.pads["ED11.1"]
    c, _, _ = lands.of(s.board, p, "USB0_DP", {"ED11": .25})
    gross = lands.of(s.board, p, "USB0_DP")[0] * (.99 + 2 * lands.END)
    inside = gross - next(q[2] for q in lands.shunts(s.board, s.fields, "USB0_DM", "USB0_DP", ()) if q[:2] == (p.x, p.y))      # the track inside the land is in the line already
    small = (.9, 2, 1e12 * (c * (.85 + 2 * lands.END) - inside))
    both = IN1 | IN4
    old = .9, 2, None                                        # RClamp0502A, maximum (p2), on the lands of the board
    s.show("1a as built", esd=old)
    s.show("1b openings in In1", openings=IN1, esd=old)
    s.show("1c openings in In1 and In4", openings=both, esd=old)
    s.show(f"1d ED lands 0.25 x 0.85 ({small[2]:.2f} pF each)", esd=small)
    s.show("1e tracks 0.10 everywhere", widths=thin, esd=old)
    s.show("1f openings In1 and In4, tracks 0.10", openings=both, widths=thin, esd=old)
    s.show("1g openings In1, ED lands 0.25 x 0.85, tracks 0.10", openings=IN1, esd=small, widths=thin)
    for w in (.09, .12, .15):
        s.show(f"   In2 tracks {w:g}", widths={"In2.Cu": w}, esd=old)
    for mm in (2., 5., 10., 20.):
        s.show(f"   ED11, ED12 {mm:g} mm nearer to the SoC", shift=mm, esd=old)
    for n in (1.25, 1.5, 2.):
        s.show(f"   In2 length times {n:g}", longer=n, esd=old)
    print(f"single parts on one land of 0.25 x 0.30, {one:.3f} pF each")
    parts = {"2 C907837, 0.8 pF, one land 0.25 x 0.675": dfn, "3 C1972960, C5148486, 0.50 pF": (.5, 1, one), "3 C1973332, 0.30 pF": (.3, 1, one), "3 C970028, 0.25 pF": (.25, 1, one), "3 C461221, 0.15 pF": (.15, 1, one)}
    for name, esd in parts.items():
        s.show(name, esd=esd)
    for name, esd in list(parts.items())[:2]:
        s.show(name + ", tracks 0.10", esd=esd, widths=thin)
        s.show(name + ", openings In1", esd=esd, openings=IN1)
        s.show(name + ", openings In1, tracks 0.10", esd=esd, openings=IN1, widths=thin)
    sides = ("USB0", "A"), ("USB0", "B"), ("USB1", "A"), ("USB1", "B")

    def most(low, high, ps):
        for _ in range(9):
            mid = (low + high) / 2
            low, high = (low, mid) if max(ps(mid).values()) > 800 else (mid, high)
        return low
    for more in (1., 1.1):
        print(f"highest pF of the part on that land, {100 * more - 100:.0f} % more: " + ", ".join(f"{most(0., 1.5, lambda c: s.case(*q, esd=(c, 1, one), more=more, eye=False)[0]):.2f}" for q in sides), flush=True)
    for name, esd in ({"as built": (.9, 2, None)} | dict(list(parts.items())[1:])).items():
        print(f"{name}: 800 ps reached with " + ", ".join(f"{most(1., 20., lambda c: s.case(*q, esd=esd, pf=c, eye=False)[0]):.1f}" for q in sides) + " pF in the SoC", flush=True)
