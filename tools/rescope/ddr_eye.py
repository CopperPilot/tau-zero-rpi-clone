"""Crosstalk, eye and the six timing budgets (read, write, command; setup and hold) of the DDR3L channel at 648 MHz, from the copper of a board file.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/ddr_eye.py board.kicad_pcb [--json out.json] [--net DDR_DQ3]

Each net is a chain of its real line sections and vias (channel.py). For every net and corner: the answer to one bit, the worst sum over all bit
patterns (intersymbol interference), and the worst sum over all patterns of every neighbour. Bits of the same byte the H616 sends leave within TOGETHER_PS (assumed), those of the
memory within its own tDQSQ and tQH; all others come at their worst phase. That is a bound: the
real eye is never smaller for these corners. Setup is read where the worst one crosses the AC level, hold where it leaves the DC level, as JEDEC
defines tDS and tDH. Neighbours are all DDR nets within 0.6 mm on the layer. Vias are solved all together, reactions included; tracks beside each other in first order.

The budget then takes off the memory's own needs (ddr_timing.SHEET), the shortest half clock, VREF and the jitter that crosstalk puts on strobe or clock.
What is left is for the H616: skew between its outputs, jitter, setup and hold of its receivers, steps of its delay lines, package. None of
that is published, so a budget that stays positive is "NOT PROVABLE, n ps left", never PASS. A negative one is a FAIL of the channel as such.
Where a via leaves a GND plane for a supply plane, only capacitors join them. --return gives both bounds, see channel.Returns.
Not in it: noise of the supply when many lines switch.
"""
import argparse
from collections import defaultdict
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
import re

import numpy as np

from rea_hardware import routing, sexpr

if __package__:
    from . import channel as ch, ddr_timing as dt
else:
    import channel as ch
    import ddr_timing as dt

UI = 1e-12 * dt.UI
VDDQ = 1.283                       # lowest, D p10
VREF_DC = .0135                    # 1 % of VDD, D p12
LEVEL = dict(DQ=(.135, .090), CA=(.160, .090))      # AC, DC over VREF for DDR3L-1333, D p11, p12 (tIS at AC160)
# Corners: (name, ohm of the driver, 0 to 100 % edge of the open source in ps, driver pF, receiver termination ohm or None, receiver pF)
# DRAM as receiver: RTT_NOM 60 by MR1 = 4 (dram_sun50i_h616.c), 0.9 to 1.65 of nominal at the edge of its table; CIO 1.4 to 2.3, CI 0.75 to 1.3 pF (D p42).
# DRAM as driver: RON 34 -10 % to 40 +15 % (D p23; MR1 = 4 asks RZQ/6), 1.75 to 5 V/ns into 25 ohm (D p19) = 327 to 114 ps for the open source.
# H616, assumed, nothing published: driver 30 to 60 ohm, 114 to 400 ps, 1 to 3 pF, receiver 40 to 120 ohm.
SOC_OHM, SOC_PS, SOC_PF, SOC_RTT = (30., 60.), (114., 400.), (1., 3.), (40., 120.)
WRITE = [dict(zs=r, rise=p, cs=c, rtt=t, cl=q) for r, p, (c, q), t in product(SOC_OHM, SOC_PS, ((1., 1.4), (3., 2.3)), (54., 99.))]
READ = [dict(zs=r, rise=p, cs=c, rtt=t, cl=q) for r, p, (c, q), t in product((30.9, 46.), (114., 327.), ((1.4, 1.), (2.3, 3.)), SOC_RTT)]
SOC_LEVEL = ((.135, .090), (.050, .050))            # what the receiver of the H616 needs over VREF, assumed: like the DRAM, or 50 mV
COMMAND = [dict(zs=r, rise=p, cs=c, rtt=None, cl=q) for r, p, (c, q) in product(SOC_OHM, SOC_PS, ((1., .75), (3., 1.3)))]
ONE_T = {"DDR_CS_N", "DDR_ODT", "DDR_CKE"}          # U-Boot sets 2T for the others (MSTR_2TMODE)
SOC_SIDE = dict(write=("zs", "rise"), command=("zs", "rise"), read=("rtt",))       # what the H616 decides, unpublished: a FAIL must hold for all of it
TOGETHER_PS = 100.                                  # assumed: skew between the bits of a group at the driver, package and delay steps included
VIA_PF = .5                                         # 0.3 to 0.7 pF for a 0.30/0.15 land through 1.6 mm


def set_clock(hz):
    """Another clock: every figure of the sheet that counts in clocks moves with it, the rest stays that of the DDR3L-1333 bin."""
    global UI
    old = dt.TCK
    dt.CLOCK_HZ, dt.TCK, dt.UI = hz, 1e12 / hz, .5e12 / hz
    for k in ("tQH", "half", "tDQSS"):
        dt.SHEET[k] = (dt.SHEET[k][0] * dt.TCK / old, *dt.SHEET[k][1:])
    UI = 1e-12 * dt.UI


def role(net):
    if m := re.fullmatch(r"DDR_DQ(\d+)", net):
        return "DQ", int(m[1]) // 8
    if m := re.fullmatch(r"DDR_DM(\d)", net):
        return "DQ", int(m[1])
    if m := re.fullmatch(r"DDR_DQS(\d)(?:_[PN])?", net):
        return "DQS", int(m[1])
    if re.fullmatch(r"DDR_CK(_[PN])?", net):
        return "CK", None
    if re.fullmatch(r"DDR_(A\d+|BA\d|RAS_N|CAS_N|WE_N|CS_N|ODT|CKE)", net):
        return "CA", None
    return None, None


class Bus:
    def __init__(self, board, bits=16, root=None, joined=True):
        self.board, self.fields = board, ch.Fields(board.stack)
        nets = [n for n in sorted(board.nets()) if role(n)[0]]
        self.pins = {n: {p.ref: f"{p.ref}.{p.num}" for p in board.pads if p.net == n} for n in nets}
        self.write = {n: ch.Line(board, n, self.pins[n]["U1"], self.pins[n]["UD1"]) for n in nets}
        self.read = {n: ch.Line(board, n, self.pins[n]["UD1"], self.pins[n]["U1"]) for n in nets if role(n)[0] in ("DQ", "DQS")}
        self.loop, self.matrix = None, {}
        if root is not None:
            self.loop = self.fields.returns = ch.Returns(board, root, set(nets), joined)
        self.waves = {"write": ch.Wave(UI, bits), "read": ch.Wave(UI, bits), "command": ch.Wave(2 * UI, bits // 2, 128)}
        self.chains, self.beside = {}, {}
        for kind, wave in self.waves.items():
            for n, line in (self.read if kind == "read" else self.write).items():
                if (kind == "command") == (role(n)[0] in ("CA", "CK")):
                    self.chains[kind, n] = ch.Chain(line, self.fields, wave.f, VIA_PF)
        self.other = {}

    def ends(self, kind, net, c, f):
        """(zs, ys, yl) of a net in a corner. CK has 2.2 pF and 100 ohm between its lines, near the SoC and at the DRAM (guide s2.4)."""
        w = 2j * np.pi * f
        yl = w * c["cl"] * 1e-12 + (1 / c["rtt"] if c["rtt"] else 1e-6)
        ys = w * c["cs"] * 1e-12
        if role(net)[0] == "CK":
            yl, ys = yl + 1 / 50., ys + w * 4.4e-12
        return c["zs"], ys, yl

    def near(self, kind, a, b):
        key = kind, a, b
        if key not in self.beside:
            lines = self.read if kind == "read" else self.write
            self.beside[key] = ch.beside(lines[a], lines[b])
        return self.beside[key]

    def corner(self, kind, c, victims, foreign=None):
        """{net: (answer to one bit, {neighbour: answer})}. Neighbours of another kind (commands beside data) are driven as in foreign."""
        wave = self.waves[kind]
        lines = self.read if kind == "read" else self.write
        rise = c["rise"] * 1e-12
        amp = VDDQ / 2

        def chain(n):
            if (kind, n) not in self.chains:
                source = lines[n] if n in lines else self.write[n]
                self.chains[kind, n] = ch.Chain(source, self.fields, wave.f, VIA_PF)
            return self.chains[kind, n]
        out, every = {}, {n: chain(n) for n in self.write if not (kind == "read" and "_DM" in n)}
        ends = {m: self.ends(kind, m, c if m in victims or (role(m)[0] in ("CA", "CK")) == (kind == "command") else (foreign or c), wave.f) for m in every}
        driven = {m: x.drive(*ends[m]) for m, x in every.items()}
        heard = {m: x.listen(*ends[m]) for m, x in every.items()}
        if self.loop:
            if kind not in self.matrix:
                self.matrix[kind] = ch.barrel_matrix(every, self.loop)
            through = ch.barrel_answers(every, driven, heard, self.matrix[kind])
        else:
            through = {}
        for n in victims:
            mine, noise = every[n], {}
            for m, other in every.items():
                if m == n:
                    continue
                pairs = self.near(kind, n, m) if m in lines else self.beside.setdefault((kind, n, m), ch.beside(lines[n], self.write[m]))
                h = through.get((n, m))
                if pairs or not self.loop:
                    line = ch.crosstalk(mine, other, self.fields, heard[n], driven[m], pairs, not self.loop)
                    h = line if h is None else h + line
                if h is not None:
                    noise[m] = amp * wave.pulse(h, rise)
            for m in [m for m in noise if m.endswith("_P")]:           # a pair disturbs as one: its lines carry opposite signs
                if m[:-1] + "N" in noise and n[:-2] != m[:-2]:
                    noise[m[:-2]] = noise.pop(m) - noise.pop(m[:-1] + "N")
            out[n] = amp * wave.pulse(driven[n][0][-1] + through.get((n, n), 0), rise), noise
        return out


def strobe(wave, found, p, n, rise_s):
    """(time of the crossing, jitter by crosstalk) of a differential strobe or clock that toggles every bit."""
    other = {m for net in (p, n) for m in found[net][1]} - {p, n}
    diff = found[p][0] + found[n][0] - found[p][1].get(n, 0) - found[n][1].get(p, 0)
    sign = np.repeat([1 if k % 2 == 0 else -1 for k in range(wave.bits)], wave.per)
    folded = (diff * sign).reshape(wave.bits, wave.per).sum(axis=0)       # one bit of the settled pattern 1010
    start = int(np.argmax(diff > .5 * diff.max()))                        # the bit that belongs to this pulse
    full = np.concatenate([folded * (1 if k % 2 == 0 else -1) for k in range(wave.bits)])
    k = max(range(max(0, start - wave.per), min(len(full) - 1, start + wave.per)), key=lambda i: (full[i] <= 0 < full[i + 1], -abs(i - start)))
    dt_ = wave.ui / wave.per
    slope = (full[k + 1] - full[k]) / dt_
    noise = sum(wave.worst(found[p][1].get(m, np.zeros(wave.n)) - found[n][1].get(m, np.zeros(wave.n))) for m in other)
    return (k - full[k] / (full[k + 1] - full[k])) * dt_, noise / abs(slope)


def judge(bus, kind, c, nets, clock, level, found=None):
    """{net: dict(setup, hold, ...)} in ps for one corner, one group and its strobe or clock (P, N)."""
    wave = bus.waves[kind]
    found = found or bus.corner(kind, c, [*nets, *clock], COMMAND[0] if kind != "command" else WRITE[0])
    out = {}
    if kind == "command":
        # the clock runs at two edges per 2 T bit window: take its crossing from a step answer instead of a 1010 pattern of 2 T bits
        fine = ch.Wave(UI, 16)
        at, jitter = clock_edge(bus, c, found, clock, fine)
    else:
        at, jitter = strobe(wave, found, *clock, c["rise"] * 1e-12)
    ac, dc = level
    together = 0. if kind == "read" else 1e-12 * TOGETHER_PS        # tDQSQ and tQH hold the skew between the bits of the memory already
    for n in nets:
        p, noise = found[n]
        each = {m: wave.worst(x) for m, x in noise.items()}
        total = sum(each.values())
        curve = VREF_DC + sum((wave.around(x, together if role(m) == role(n) else wave.ui) for m, x in noise.items()), np.zeros(wave.n))
        t, e = ch.eye(wave, p, curve)
        o = ch.opening(t, e, ac, dc, at + (.5e-12 * dt.TCK if kind == "command" else .5 * wave.ui))
        top = max(each, key=each.get, default=None)
        row = dict(noise_mV=1e3 * total, top=top, top_mV=1e3 * each.get(top, 0), height_mV=1e3 * (float(e.max()) + VREF_DC), 
                   setup=-999., hold=-999., width=0., jitter=jitter * 1e12)
        if o:
            a, b = (1e12 * v for v in o)
            s = 1e12 * at
            row["width"] = b - a
            if kind == "write":
                off = (dt.UI - dt.v("half")) / 2
                row["setup"] = s + dt.UI / 2 - a - dt.v("tDS") - off - row["jitter"]
                row["hold"] = b - s - dt.UI / 2 - dt.v("tDH") - off - row["jitter"]
            elif kind == "read":
                # the data are valid from tDQSQ after the strobe to tQH less jitter: the channel narrows that window at both ends
                row["setup"] = (s + dt.UI / 2) - a - dt.v("tDQSQ") - row["jitter"]
                row["hold"] = b - (s + dt.UI / 2) - (dt.UI - (dt.v("tQH") - dt.v("jitter"))) - row["jitter"]
            else:
                cycles = 1 if n in ONE_T else 2
                # launched half a clock before the edge that takes it (1T), one and a half for 2T; it stays half a clock after it
                edge = s + (cycles - .5) * dt.TCK
                end = b + (cycles - 1) * dt.TCK
                row["setup"] = edge - a - dt.v("tIS") - dt.v("jitter") - row["jitter"]
                row["hold"] = end - edge - dt.v("tIH") - dt.v("jitter") - row["jitter"]
        out[n] = row
    return out, found


def clock_edge(bus, c, found, clock, wave):
    """Crossing and jitter of CK, a square wave of two bits of UI."""
    p, n = clock
    ends = [bus.ends("command", x, c, wave.f) for x in clock]
    chains = []
    for x in clock:
        key = "clock", x
        if key not in bus.chains:
            bus.chains[key] = ch.Chain(bus.write[x], bus.fields, wave.f, VIA_PF)
        chains.append(bus.chains[key])
    driven = [a.drive(*e) for a, e in zip(chains, ends)]
    heard = [a.listen(*e) for a, e in zip(chains, ends)]
    pairs = bus.near("command", p, n), bus.near("command", n, p)
    amp, rise = VDDQ / 2, c["rise"] * 1e-12
    own = [amp * wave.pulse(d[0][-1], rise) for d in driven]
    cross = [amp * wave.pulse(ch.crosstalk(chains[i], chains[1 - i], bus.fields, heard[i], driven[1 - i], pairs[i]), rise) for i in (0, 1)]
    mock = {p: (own[0], {n: cross[0]}), n: (own[1], {p: cross[1]})}
    at, _ = strobe(wave, mock, p, n, rise)
    diff = own[0] + own[1] - cross[0] - cross[1]
    sign = np.repeat([1 if k % 2 == 0 else -1 for k in range(wave.bits)], wave.per)
    folded = (diff * sign).reshape(wave.bits, wave.per).sum(axis=0)
    slope = np.abs(np.diff(np.r_[folded, -folded[0]])).max() / (wave.ui / wave.per)
    slow = bus.waves["command"]
    other = {m for x in clock for m in found[x][1]} - set(clock)
    noise = sum(slow.worst(found[p][1].get(m, np.zeros(slow.n)) - found[n][1].get(m, np.zeros(slow.n))) for m in other)
    return at, noise / slope


def places(bus, kind, a, b):
    b = b if b in bus.write else b + "_P"
    near = min(((np.hypot(v.x - q.x, v.y - q.y), v.x, v.y) for _, v, *_ in bus.write[a].vias for _, q, *_ in bus.write[b].vias), default=None)
    return _places(bus, kind, a, b) + (f", vias {near[0]:.2f} mm apart at ({near[1]:.2f}, {near[2]:.2f})" if near and near[0] < 3 else "")


def _places(bus, kind, a, b):
    """Where two nets run beside each other: (layer, mm, least gap, x, y of the middle of the closest run)."""
    rows = bus.near(kind, a, b) if b in (bus.read if kind == "read" else bus.write) else []
    if not rows:
        return "vias"
    line = (bus.read if kind == "read" else bus.write)[a]
    by = defaultdict(list)
    for i, _, gap, _ in rows:
        by[line.layer(i)].append((gap, i))
    layer, best = max(by.items(), key=lambda q: sum(line.steps[i, 2] / g for g, i in q[1]))
    tight = min(best)[0]
    at = [i for g, i in best if g <= tight + .02]
    mid = line.steps[at[len(at) // 2]]
    return f"{layer} {sum(line.steps[i, 2] for _, i in best):.1f} mm, gap {tight:.3f} mm at ({mid[3]:.2f}, {mid[4]:.2f})"


def note(worst, rows, own, c):
    for n, row in rows.items():
        w = worst.setdefault(n, dict(setup={}, hold={}, noise=(0., "", 0.), height=1e9, width=1e9))
        for side in ("setup", "hold"):
            if own not in w[side] or row[side] < w[side][own][0]:
                w[side][own] = row[side], c, row
        w["noise"] = max(w["noise"], (row["noise_mV"], row["top"] or "", row["top_mV"]))
        w["height"], w["width"] = min(w["height"], row["height_mV"]), min(w["width"], row["width"])


def run(board, only=None, root=None, joined=True):
    bus, out = Bus(board, root=root, joined=joined), {}
    groups = {}
    for n in bus.write:
        kind, byte = role(n)
        if kind == "DQ":
            groups.setdefault(f"byte {byte}", []).append(n)
        if kind == "CA":
            groups.setdefault("commands", []).append(n)
    for name, nets in sorted(groups.items()):
        if only:
            nets = [n for n in nets if n in only]
        clock = ("DDR_CK_P", "DDR_CK_N") if name == "commands" else tuple(f"DDR_DQS{name[-1]}_{s}" for s in "PN")
        for kind, corners in (("command", COMMAND),) if name == "commands" else (("write", WRITE), ("read", READ)):
            if kind == "read":
                nets = [n for n in nets if "_DM" not in n]                  # DM only runs to the memory
            worst = {}
            for c in corners if nets else ():
                found = None
                for level in SOC_LEVEL if kind == "read" else (LEVEL["CA" if kind == "command" else "DQ"],):
                    own = (*(c[k] for k in SOC_SIDE[kind]), *((1e3 * level[0],) if kind == "read" else ()))
                    rows, found = judge(bus, kind, c, nets, clock, level, found)
                    note(worst, rows, own, c)
            out[name, kind] = worst
    return bus, out


RETURNS = {"planes": "GND and supply planes taken as one (too good)", "capacitors": "joined by the capacitors of the board alone (too bad: the published H616 board this was compared with has no eye here in most corners at 720 MHz, and its author reports that it boots there)"}


def lowest(worst, side):
    """{setting of the H616: (ps, corner, row, net)}, the worst net for each."""
    return {own: min((w[side][own] + (n,) for n, w in worst.items()), key=lambda q: q[0]) for own in next(iter(worst.values()))[side]}


def show(bus, name, kind, worst):
    print(f"\n{kind.upper()}, {name}")
    for side in ("setup", "hold"):
        print(f"  {side}")
        for own, (ps, c, row, n) in sorted(lowest(worst, side).items(), key=lambda q: q[1][0]):
            who = "terminates" if kind == "read" else "drives"
            left = f"{ps:5.0f} ps left" if ps > -999 else "no eye at the strobe"
            print(f"    H616 {who} with {own[0]:g} ohm" + (f", needs {own[1]:g} mV" if kind == "read" else f", edge {own[1]:g} ps")
                  + f": {left}, {n} (eye {row['width']:.0f} ps, {row['height_mV']:.0f} mV; crosstalk {row['noise_mV']:.0f} mV; jitter {row['jitter']:.0f} ps)")
    low = {n: {s: min(q[0] for q in w[s].values()) for s in ("setup", "hold")} for n, w in worst.items()}
    for n in sorted(worst, key=lambda n: min(low[n].values()))[:4]:
        w = worst[n]
        total, top, mv = w["noise"]
        print(f"    {n:10} setup {low[n]['setup']:5.0f}  hold {low[n]['hold']:5.0f}  smallest eye {w['width']:4.0f} ps {w['height']:4.0f} mV  crosstalk {total:4.0f} mV, most from {top} {mv:.0f} mV: {places(bus, kind, n, top) if top else '-'}")


def verdict(both):
    """both: {return case: worst}. FAIL only if every assumed setting of the H616 fails in every return case."""
    out = {}
    for side in ("setup", "hold"):
        ps = [q[0] for worst in both.values() for q in lowest(worst, side).values()]
        out[side] = "FAIL in every assumed setting" if max(ps) < 0 else "NOT PROVABLE, some settings fail" if min(ps) < 0 else "NOT PROVABLE, time left for the H616 in all settings"
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", type=Path)
    cli.add_argument("--json", type=Path)
    cli.add_argument("--net", action="append")
    cli.add_argument("--gnd-via", action="append", default=[], metavar="X,Y", help="try the board with a GND via more")
    cli.add_argument("--clock", type=float, default=dt.CLOCK_HZ / 1e6, help="MHz")
    cli.add_argument("--return", dest="joined", choices=("both", *RETURNS), default="both", help="how the return current gets from GND to a supply plane, see channel.Returns")
    args = cli.parse_args()
    set_clock(args.clock * 1e6)
    board, root = routing.load(args.pcb, args.pcb.with_suffix(".kicad_pro")), sexpr.load(args.pcb)
    like = next(v for v in board.vias if v.net == "GND")
    board.vias.extend(replace(like, x=float(q.split(",")[0]), y=float(q.split(",")[1])) for q in args.gnd_via)
    print(f"DDR3L channel of {args.pcb.name} at {dt.CLOCK_HZ / 1e6:g} MHz. Bounds over {len(WRITE)} write, {len(READ)} read and {len(COMMAND)} command corners. H616 drivers and receivers are assumed")
    found = {}
    for case in RETURNS if args.joined == "both" else (args.joined,):
        bus, out = run(board, args.net, root, case == "planes")
        print(f"\n=== Return {case}: {RETURNS[case]}. Planes at the DDR vias: {bus.fields.returns.planes}")
        for key, worst in out.items():
            if worst:
                show(bus, *key, worst)
                found.setdefault(key, {})[case] = worst
    print("\n=== Verdict")
    bad = 0
    for (name, kind), both in found.items():
        v = verdict(both)
        bad += sum(x.startswith("FAIL") for x in v.values())
        print(f"{kind} {name}: " + "; ".join(f"{side} {x}" for side, x in v.items()))
    if args.json:
        args.json.write_text(json.dumps({f"{kind} {name}, {case}": {n: {s: [dict(ps=q[0], corner=q[1]) for q in w[s].values()] for s in ("setup", "hold")}
                                                                    | dict(noise_mV=w["noise"][0], top=w["noise"][1], height_mV=w["height"], width_ps=w["width"]) for n, w in worst.items()}
                                         for (name, kind), both in found.items() for case, worst in both.items()}, indent=1))
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
