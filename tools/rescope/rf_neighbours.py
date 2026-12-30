"""Every net beside the 2.4 GHz path, UW1.2 to ANT1, and the sensitivity its noise costs. Exit code 1 when the path is not kept clear or the verdict is OPEN.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/rf_neighbours.py board.kicad_pcb

Limits, our own choice, no data sheet gives one:
GAP   no fast net (HDMI, USB, DRAM, crystal, switch node) closer to the path on the same layer, ground copper between or not. USB may come to 0.2 mm:
      the lands of TYPEC2 are fixed and the path runs between them and the balls of the SoC, and 2400 MHz is a null of 480 Mbit/s. LOSS still counts it
LOSS  all sources together, HDMI on at 1080p60, cost at most this much sensitivity in the middle case, our design target: the board adds no more noise than the receiver has itself
PLANE solid ground beside the path's layer, towards the other copper, so that only copper of the same layer counts
A net without an entry in SOURCES or STILL fails as if it was fast.

Middle case, assumed: HDMI at 1.485 Gbit/s (1080p60), random bits (a real TMDS coder gives 1.7 dB less to 2.3 dB more, by the picture; at 720p60 up to
4 dB more, because repeated characters put lines on 2450 MHz into the data too), 0.5 Vpp per wire, edges of 200 ps, the wires of a pair cancel in part. Switch nodes as
in lx_coupling.py with edges of 2 ns and the current that 4 pF of the coil draw. Noise figure of the receiver 5 dB.
Card and radio bus (SD, SDIO): 40 MHz as the firmware sets it (firmware/tests/check_built_limits.py), clocks at drive level 3. Their edge is not published, 0.3 to 2 ns is
our range. Coordinator, 30 Dec 2026: the middle case takes its geometric middle, 0.8 ns, and only that is judged. The total with 0.3 ns, the fast end, is printed beside it.
At 0.3 ns it can be over LOSS: that is stated in TABLES section 9, it is no pass.
Ceiling: edges of 75 ps (HDMI 1.3a, shortest) and 1 ns, one wire of a pair alone, a harmonic of the HDMI clock in the channel, all switch nodes in step.
Ground copper with vias between a net and the path takes 5 dB off in the middle case, nothing in the ceiling and nothing for the card and radio bus.
Not calculated: noise of the supplies, common mode of a cable or connector, what ANT1 picks up through the air.
Coupling is that of parallel lines to the end of the path at the radio. In the middle case a neighbour counts with its own length and direction, in the
ceiling every mm of path within reach counts as if the neighbour ran along it. Copper further than REACH is not summed, but the card and radio bus is, up to BUS_REACH: its clock is
4.9 mm away and was missed before. Beyond the table (2 mm) the coupling goes on falling as at its end, gap^-1.5 to -1.7, without credit for ground between.
The total with every net up to BUS_REACH, ground between credited as above, is printed too. Over LOSS it makes the verdict OPEN, not PASS
(coordinator, 30 Dec 2026), until the coupling far away is calculated and not extrapolated.
"""
import argparse
import re
from dataclasses import dataclass, replace
from math import inf, log10, pi, sin, sqrt
from pathlib import Path

import numpy as np
from shapely import LineString, Point, STRtree, shortest_line, unary_union

from rea_hardware import routing

if __package__:
    from . import lx_coupling as lx
else:
    import lx_coupling as lx

GAP, LOSS, REACH, BUS_REACH = .5, 3., 2., 25.
BUS_HZ, BUS_EDGES = 40e6, (.8e-9, .3e-9)              # both buses. Edges: middle, fast end
CLOSER = {r"USB\d_D[PM]": .2}
FORMATS = {"720p60": 74.25e6}                         # clock of a further HDMI format, printed and not judged
PATH = ("/Wi-Fi BT AP6212/RF_LINE", "/Wi-Fi BT AP6212/ANT_FEED")
CHANNELS = np.arange(2412e6, 2473e6, 5e6)
HZ, FIGURE, STEP, COIL = 2.44e9, 5., .05, 4e-12
SHIELD, STRIP, STITCH = 10 ** (-5 / 20), .1, 1.       # ground between: 5 dB (5.3 to 7.3 calculated for an ideal strip), at least 0.1 mm wide, a via within 1 mm
SPEED = 1.7e11                                       # mm/s on the surface
QUARTER = SPEED / (2 * pi * HZ)                      # mm, 11: a longer run of even coupling adds nothing


@dataclass(frozen=True)
class Source:
    kind: str                                        # bits: random data. tone: harmonics of a clock. node: switch node. slow: random data, not under GAP
    rate: float = 0.                                 # bit/s or Hz
    swing: float = 0.                                # V peak to peak, one wire
    edges: tuple = (0., 0.)                          # s, middle and ceiling
    group: str = "always"
    reach: float = REACH                             # mm, copper further away is not summed


HDMI = Source("bits", 1.485e9, .5, (200e-12, 75e-12), "HDMI")
SOURCES = {
    r"HTX\d_[PN]": HDMI,
    r"HTXC_[PN]": Source("hdmi clock", 148.5e6, .5, (200e-12, 75e-12), "HDMI"),
    r"USB\d_D[PM]": Source("bits", 480e6, .4, (500e-12, 300e-12)),
    r"DDR_CK_[PN]": Source("tone", 480e6, 1.35, (400e-12, 114e-12)),
    r"DDR_.*": Source("bits", 960e6, 1.35, (400e-12, 114e-12)),
    r"Net-\(U2-LX\d\)": Source("node", lx.FS, lx.SWING, (2e-9, 1e-9)),
    r"Net-\(U3-LX\)": Source("node", 1e6, lx.SWING, (2e-9, 1e-9)),
    r"Net-\(U8-L\d\)": Source("node", 2.1e6, lx.SWING, (2e-9, 1e-9)),          # TPS63802 p7, highest typical value
    r".*/WL_BUCK_LX": Source("node", 4e6, lx.SWING, (2e-9, 1e-9)),
    r"(WL_SDIO|SDC0)_CLK": Source("tone", BUS_HZ, 3.3, BUS_EDGES, "bus", BUS_REACH),
    r"(WL_SDIO|SDC0)_(CMD|D\d)": Source("bits", BUS_HZ, 3.3, BUS_EDGES, "bus", BUS_REACH),
    r".*/(DXIN|DXOUT)": Source("tone", 24e6, 1.8, (5e-9, 1e-9)),
    r".*/WL_XTAL_.*": Source("tone", 26e6, 1.2, (5e-9, 1e-9)),
    r".*SPI0_.*": Source("bits", 50e6, 1.8, (2e-9, 1e-9)),
    r"BT_UART_.*": Source("slow", 3e6, 3.3, (2e-9, 1e-9)),
    r"SPI1_.*": Source("bits", 50e6, 3.3, (2e-9, 1e-9)),                        # the user of the header chooses the clock
    r"GPIO_.*|UART\d_.*|PH\d+_.*|I2C\d_.*": Source("slow", 1e6, 3.3, (2e-9, 1e-9)),
    r"PMU_S(CK|DA)|HSCL|HSDA|.*/HDMI_S(CL|DA)": Source("slow", .4e6, 3.3, (2e-9, 1e-9)),
}
# direct voltage or a level that changes a few times in an hour
STILL = r"GND|\+.*|unconnected-.*|.*VBUS|.*VBUS_EN|.*_CC\d|Net-\(U1C-(~\{RESET\}|FEL|AC_VRA1)\)|Net-\(U2-RTCLDO\)|"


def room(net):
    return next((g for pattern, g in CLOSER.items() if re.fullmatch(pattern, net)), GAP)


def source(net):
    return next((s for pattern, s in SOURCES.items() if re.fullmatch(pattern, net)), None)


def sinc(x):
    return 1. if x == 0 else sin(x) / x


def level(s, edge, ceiling=False):
    """Volt rms on one wire in the worst channel of 20 MHz."""
    if s.kind in ("bits", "slow"):
        def density(f):
            wave = .5 if f / s.rate > 20 else sin(pi * f / s.rate) ** 2
            return 2 * (s.swing / 2) ** 2 / s.rate * wave / (pi * f / s.rate) ** 2 * sinc(pi * f * edge) ** 2
        return max(sqrt(np.mean([density(c + d) for d in np.linspace(-9e6, 9e6, 19)]) * lx.CHANNEL) for c in CHANNELS)
    if s.kind == "node":
        return 2 * s.swing * s.rate / (pi ** 2 * CHANNELS[0] ** 2 * edge) / sqrt(2) * sqrt(lx.CHANNEL / s.rate) * (1 if ceiling else sqrt(.5))
    if s.kind == "hdmi clock" and ceiling:           # another picture format can put a harmonic into the channel, 720p60 has one at 2450 MHz
        return 2 * s.swing / (pi * 33) * abs(sinc(pi * HZ * edge)) / sqrt(2)
    lines = [n for n in range(1, int(2.49e9 / s.rate) + 1) if CHANNELS[0] - 1e7 <= n * s.rate <= CHANNELS[-1] + 1e7]
    return max((2 * s.swing / (pi * n) * (abs(sinc(pi * n * s.rate * edge)) if s.kind == "hdmi clock" else min(1, 1 / (pi * n * s.rate * edge))) / sqrt(2)
                for n in lines if s.kind != "hdmi clock" or n % 2), default=0.)


def copper(board, layer):
    """Every net on a layer but the path itself: its copper as one shape."""
    shapes = {}
    for t in board.tracks:
        if t.layer == layer:
            shapes.setdefault(t.net, []).append(LineString((t.a, t.b)).buffer(t.w / 2))
    for v in board.vias:
        shapes.setdefault(v.net, []).append(Point(v.x, v.y).buffer(v.size / 2))
    for p in board.pads:
        if p.on(layer):
            shapes.setdefault(p.net, []).append(p.geom())
    for z in board.zones:
        if z[0] == layer:
            shapes.setdefault(z[1], []).append(z[2])
    return {net: unary_union(s) for net, s in shapes.items() if net not in PATH}


def samples(board, layer):
    """Points along the path as (mm, shape of the path there, direction). Tracks in short pieces, then its zones and lands without a track."""
    lands = [p.geom() for p in board.pads if p.net in PATH and p.on(layer)]
    out = []
    for t in board.tracks:
        if t.net in PATH and t.layer == layer and t.a != t.b:
            line = LineString((t.a, t.b))
            way = np.subtract(t.b, t.a) / line.length
            n = max(1, round(line.length / STEP))
            for k in range(n):
                p = Point(line.interpolate((k + .5) / n, normalized=True))
                out.append((line.length / n, unary_union([p.buffer(t.w / 2), *(g for g in lands if g.covers(p))]), way))
    rest = [z[2] for z in board.zones if z[1] in PATH and z[0] == layer] + [g for g in lands if not any(g.intersects(shape) for _, shape, _ in out)]
    return out + [(sqrt(g.area), g, None) for g in rest]           # areas have no direction: a neighbour counts as parallel to them


def planes(board, layer):
    """Share of the path over solid ground, for each neighbour layer of the path."""
    order = list(board.stack.copper)
    k = order.index(layer)
    path = unary_union([shape for _, shape, _ in samples(board, layer)])
    out = {}
    for n in (k - 1, k + 1):
        if 0 <= n < len(order):
            ground = unary_union([z[2] for z in board.zones if z[1] == "GND" and z[0] == order[n]])
            out[order[n]] = path.intersection(ground).area / path.area if path.area else 0.
    return out


def tables(stack, layer):
    """Coupling per mm over the gap, beside wide copper and beside a 0.1 mm line. Outer layers only."""
    order = list(stack.copper)
    if layer not in (order[0], order[-1]):
        raise ValueError(f"The path runs on {layer}: only the outer layers are calculated")
    if layer == order[-1] and (stack.gaps[-1] != stack.gaps[0] or stack.cu_t[order[-1]] != stack.cu_t[order[0]]):
        raise ValueError("The two faces of the stack differ")
    out = []
    for other in (1., .1):
        rows = np.array([lx.section(stack, g, other) for g in lx.GAPS])
        end = np.log(rows[-1, :2] / rows[-3, :2]) / np.log(lx.GAPS[-1] / lx.GAPS[-3])        # slope of the two couplings at the end of the table

        def per_mm(gap, rows=rows, end=end):
            at = [float(np.exp(np.interp(np.log(max(gap, lx.GAPS[0])), np.log(lx.GAPS), np.log(rows[:, k])))) for k in range(4)]
            more = max(1., gap / lx.GAPS[-1])
            return [at[0] * more ** float(end[0]), at[1] * more ** float(end[1]), *at[2:]]
        out.append(per_mm)
    return out


def strongest(each):
    """Sum of (mm, coupling per mm) over the strongest QUARTER. Not the mean of the whole run: weak copper far away would thin it out."""
    left, k = QUARTER, 0.
    for mm, per in sorted(each, key=lambda e: -e[1]):
        k += min(mm, left) * per
        left -= min(mm, left)
    return k


def coupling(rows, per_mm, kind):
    """Voltage at the radio for 1 V on the net: (middle, ceiling), for a line the ceiling twice. Rows are (mm of path, gap, shield)."""
    w = 2 * pi * HZ
    each = [(mm, *per_mm(gap)) for mm, gap, _ in rows]
    if kind == "node":
        cm, per = (sum(f) for f in zip(*((e[0] * e[1], e[0] * e[2] / e[4]) for e in each)))
        c, m = (sum(r[2] * e[0] * e[k] for e, r in zip(each, rows)) for k in (1, 2))
        # 1.1: the wave that returns from an antenna of 10 dB adds a tenth of the power
        return w / 2 * sqrt(1.1 * ((c * lx.OHM) ** 2 + (m * w * COIL) ** 2)), w * (cm * lx.OHM / 2 + per / 2 + lx.BACK * abs(cm * lx.OHM / 2 - per / 2))
    return (w * strongest([(e[0], e[1] * lx.OHM / 2 + e[2] / lx.OHM / 2) for e in each]),) * 2


def shield(board, layer):
    """Function (shape a, shape b): 1, or SHIELD when stitched ground copper lies between them."""
    ground = copper(board, layer).get("GND")
    vias = STRtree([Point(v.x, v.y) for v in board.vias if v.net == "GND"])

    def between(a, b):
        cut = shortest_line(a, b).intersection(ground) if ground is not None else None
        if cut is None or cut.length < STRIP or not len(vias.query(cut, predicate="dwithin", distance=STITCH)):
            return 1.
        return SHIELD
    return between


def pieces(board, layer, net, points, between, reach):
    """The line itself in short pieces as (mm, gap, share parallel to the path, shield). A pad or via counts with its size and carries no parallel current."""
    tree, out = STRtree([shape for _, shape, _ in points]), []
    if source(net).group == "bus":                   # the 5 dB were calculated for a strip close to the path, not for a line millimetres away
        def between(*_): return 1.

    def add(mm, shape, way=None):
        j = int(tree.nearest(shape))
        gap = float(points[j][1].distance(shape))
        if gap <= reach:
            out.append((mm, gap, 0. if way is None else 1. if points[j][2] is None else abs(way @ points[j][2]), between(shape, points[j][1])))
    for t in board.tracks:
        if t.net == net and t.layer == layer and t.a != t.b:
            line, way = LineString((t.a, t.b)), np.subtract(t.b, t.a)
            n = max(1, round(line.length / STEP))
            for k in range(n):
                add(line.length / n, Point(line.interpolate((k + .5) / n, normalized=True)).buffer(t.w / 2), way / line.length)
    for v in board.vias:
        if v.net == net:
            add(v.size, Point(v.x, v.y).buffer(v.size / 2))
    for p in board.pads:
        if p.net == net and p.on(layer):
            add(sqrt(p.geom().area), p.geom())
    return out


def line_middle(parts, per_mm):
    """As coupling() for a line, but summed along the neighbour: a short or crossing piece counts only with its own length and direction."""
    each = [(mm, share, cover, *per_mm(gap)) for mm, gap, share, cover in parts]
    return 2 * pi * HZ * strongest([(mm, cover * (c * lx.OHM / 2 + share * m / lx.OHM / 2)) for mm, share, cover, c, m, *_ in each])


def partner(net):
    for a, b in (("_P", "_N"), ("_DP", "_DM")):
        if net.endswith(a):
            return net[:-len(b)] + b
        if net.endswith(b):
            return net[:-len(a)] + a


def dBm(v):
    return 10 * log10(v * v / lx.OHM * 1e3) if v > 0 else -inf


def loss(volts):
    """dB for sources that add as power."""
    return lx.loss(dBm(sqrt(sum(v * v for v in volts))), FIGURE) if any(volts) else 0.


def screen(board, unknown=None, reach=REACH):
    """Rows (net, layer, gap, mm nearer than GAP, middle V, ceiling V, source) and the findings. unknown takes {net without an entry: gap}. reach: mm up to which every net is summed."""
    unknown = {} if unknown is None else unknown
    findings, rows = [], []
    layers = {t.layer for t in board.tracks if t.net in PATH}
    if not layers:
        raise ValueError("No track of the antenna path found")
    for layer in sorted(layers):
        for other, share in planes(board, layer).items():
            if share < .99:
                findings.append(f"PLANE: only {100 * share:.0f} % of the path on {layer} has ground on {other}")
        metal, points = copper(board, layer), samples(board, layer)
        nets, k = list(metal), {}
        tree = STRtree([metal[n] for n in nets])
        near = {n: [] for n in nets}
        upto = {n: max(reach, s.reach) if (s := source(n)) else REACH for n in nets}
        far = [n for n in nets if upto[n] > REACH]
        for mm, shape, _ in points:
            for j in tree.query(shape, predicate="dwithin", distance=REACH):
                if upto[nets[j]] <= REACH:
                    near[nets[j]].append((mm, float(metal[nets[j]].distance(shape)), shape))
            for n in far:
                if (gap := float(metal[n].distance(shape))) <= upto[n]:
                    near[n].append((mm, gap, shape))
        near = {n: r for n, r in near.items() if r and not re.fullmatch(STILL, n)}
        for net in [n for n in near if source(n) is None]:
            unknown[net] = min(unknown.get(net, inf), min(g for _, g, _ in near[net]))
            if min(g for _, g, _ in near[net]) < GAP:
                findings.append(f"GAP: {net} is not known to SOURCES or STILL and runs {min(g for _, g, _ in near[net]):.3f} mm beside the path on {layer}")
        near = {n: r for n, r in near.items() if source(n)}
        between = shield(board, layer)
        near = {n: [(mm, g, between(metal[n], shape) if source(n) and source(n).kind == "node" else 1.) for mm, g, shape in r] for n, r in near.items()}
        if near:
            wide, narrow = tables(board.stack, layer)
            k = {n: coupling(r, wide if source(n).kind == "node" else narrow, source(n).kind) for n, r in near.items()}
            k = {n: (c[0] if source(n).kind == "node" else min(c[0], line_middle(pieces(board, layer, n, points, between, upto[n]), narrow)), c[1]) for n, c in k.items()}
        for net, r in near.items():
            s, other, gap = source(net), partner(net), min(g for _, g, _ in r)
            middle, ceiling = k[net]
            if other:                                # the pair is one row in the sum, on its nearer wire
                far = k.get(other, (0., 0.))[0]
                middle = max(0., middle - far) if middle > far or (middle == far and net < other) else 0.
                ceiling = ceiling if k[net][1] >= k.get(other, (0., 0.))[1] else 0.
            rows.append((net, layer, gap, sum(mm for mm, g, _ in r if g < GAP), middle * level(s, s.edges[0]), ceiling * level(s, s.edges[1], True), s, middle, ceiling))
            if s.kind != "slow" and gap < room(net):
                findings.append(f"GAP: {net} runs {gap:.3f} mm beside the path on {layer}, nearer than {room(net)} mm")
    middle, ceiling = totals(rows)
    if middle > LOSS:
        findings.append(f"LOSS: {middle:.2f} dB of sensitivity in the middle case, over {LOSS:.0f} dB")
    return sorted(rows, key=lambda r: -r[4]), findings


def totals(rows, group=None):
    """(middle, ceiling) dB of all rows, or without those of one group."""
    rows = [r for r in rows if r[6].group != group]
    nodes = sum(r[5] for r in rows if r[6].kind == "node")
    return loss([r[4] for r in rows]), loss([nodes, *(r[5] for r in rows if r[6].kind != "node")])


def fast_bus(rows):
    """The rows with the card and radio bus at the fast end of its edges."""
    return [(*r[:4], r[7] * level(r[6], r[6].edges[1]), *r[5:]) if r[6].group == "bus" else r for r in rows]


def in_format(rows, clock):
    """The rows with HDMI at another pixel clock."""
    out = []
    for r in rows:
        s = r[6]
        if s.group == "HDMI":
            s = replace(s, rate=clock * (10 if s.kind == "bits" else 1))
            r = (*r[:4], r[7] * level(s, s.edges[0]), r[8] * level(s, s.edges[1], True), s, *r[7:])
        out.append(r)
    return out


def distances(board):
    """Smallest distance to the path on its layers for every source of the board, also beyond REACH."""
    out = {}
    for layer in {t.layer for t in board.tracks if t.net in PATH}:
        path = unary_union([g for _, g, _ in samples(board, layer)])
        for net, shape in copper(board, layer).items():
            if source(net):
                out[net] = min(out.get(net, inf), path.distance(shape))
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", type=Path)
    board = routing.load((pcb := cli.parse_args().pcb), pcb.with_suffix(".kicad_pro"))
    rows, findings = screen(board, unknown := {})
    print(f"{'net':44} layer   gap mm  mm < {GAP}   middle          ceiling")
    for net, layer, gap, mm, a, b, *_ in rows:
        print(f"{net:44} {layer:6} {gap:6.3f} {mm:8.2f} " + "  ".join(f"{dBm(v):6.0f} dBm {loss([v]):4.1f} dB" if v else "  in the other wire" for v in (a, b)))
    print("all together, HDMI at 1080p60: %.2f dB middle, %.1f dB ceiling" % totals(rows))
    print("the same with edges of %.1f ns on the card and radio bus, not judged: %.2f dB middle; without that bus %.2f dB"
          % (BUS_EDGES[1] * 1e9, totals(fast_bus(rows))[0], totals(rows, "bus")[0]))
    wide = screen(board, reach=BUS_REACH)[0]
    print("with every fast net up to %.0f mm away: %.2f dB middle, %.1f dB ceiling; %.2f dB with the fast bus, not judged" % (BUS_REACH, *totals(wide), totals(fast_bus(wide))[0]))
    for name, clock in FORMATS.items():
        other = in_format(rows, clock)
        parts = [f"{r[0]} {loss([r[4]]):.1f}" for r in other if r[6].kind == "hdmi clock" and r[4]]
        print(f"HDMI at {name}: %.1f dB middle, %.1f dB ceiling, of it the clock alone in the middle case: " % totals(other) + (", ".join(parts) or "none within reach"))
    print("HDMI off:     %.1f dB middle, %.1f dB ceiling" % totals(rows, "HDMI"))
    print("further than %.0f mm, not summed: " % REACH + ", ".join(f"{n} {d:.1f}" for n, d in sorted(distances(board).items(), key=lambda q: q[1]) if d > source(n).reach and source(n).kind != "slow"))
    print("within %.0f mm but not known, not summed: " % REACH + (", ".join(f"{n} {d:.2f}" for n, d in unknown.items()) or "none"))
    far = totals(wide)[0] > LOSS
    print("\n".join(findings) or (f"OPEN: with every fast net up to {BUS_REACH:.0f} mm away over {LOSS:.0f} dB" if far else "PASS"))
    return bool(findings) or far


if __name__ == "__main__":
    raise SystemExit(main())
