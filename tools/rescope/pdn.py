"""Impedance over frequency and droop of each supply rail at the balls, from the copper and the capacitors of a board file.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/pdn.py board.kicad_pcb [--json out.json] [--plot out.png] [--rail CPU]

Zones must be filled (kicad-cli pcb drc --refill-zones --save-board).

Method. The mesh is that of the DC gate (rea_hardware.gates.dc_drop.extract): every track, land, pour and barrel of the rail. Here each triangle gets
Rs(f) + j w mu0 h, where h is the distance to the nearest GND copper above and below it (both in parallel). Narrow tracks get the lower inductance of
Wheeler's fit for a strip over a plane. A barrel is a loop with the nearest GND via, mu0 H / pi x ln(s / r). A capacitor is C at bias, ESR(f), ESL of
the maker (tools/data/mlcc_impedance.json), its body and the way from its GND land to its GND via. The load current is shared equally by the balls and
the worst ball counts. GND planes are taken as one node: their inductance is in the terms above, their resistance (under 1 mOhm) is left out.

Not in it, because not published: package and on-chip capacitance of the H616 (they carry the current above some 10 to 100 MHz) and the control loops
of the regulators. A regulator is Rdc + (jwLe || Rp) with 1/(2 pi f C) = 2 pi f Le = Rp at the assumed crossover f. Each result names the slowest
crossover at which it still holds. Nothing is a PASS that rests on it alone: the verdict is then "not provable" with the condition.
"""
import argparse
from collections import defaultdict
import json
from math import log, pi
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu
import shapely as sh

from rea_hardware import routing, sexpr as sx
from rea_hardware.gates import dc_drop
from rea_hardware.gates.reference import filled_planes

MU0 = 4e-7 * pi * 1e-3   # H/mm
ROOT = Path(__file__).resolve().parents[2]
CURVES = json.loads((ROOT / "tools/data/mlcc_impedance.json").read_text())["curves"]
FREQ = np.geomspace(1e3, 1e9, 121)
FMAX = 100e6             # assumed end of the board's part. Above it package and chip decide
RISE_NS = (10., 100., 1000.)
CROSSOVER = (50e3, 300e3)   # assumed: a tenth of the 3 MHz of the AXP313A (X p18) at best, six times slower at worst

# part number: (curve, multiplier of the capacitance at bias, note)
PARTS = {
    "CL05A106MQ5NUNC": ("CL05A106MQ5NUN", None, ""), "CL05A106MP5NUNC": ("CL05A106MP5NUN", None, ""), "CL03A105MP3NSNC": ("CL03A105MP3NSN", None, ""),
    "CL10A226MQ8NRNC": ("CL10A226MQ8NRN", None, ""), "CL10A226MP8NUNE": ("CL10A226MP8NUN", None, ""), "CL10A106MA8NRNC": ("CL10A106MA8NRN", None, ""),
    "CL05A475KP5NRNC": ("CL05A475KP5NRN", None, ""),
    "GRM033C71C104KE14D": ("CL03A104KP3NNN", None, "curve of the Samsung 0201 of the same value"),
    "GRM035R61C225ME01D": ("CL03A225MP3CRN", None, "curve of the Samsung 0201 of the same value"),
    "GRM035R60J475ME15D": ("CL03A475MQ3CRN", None, "curve of the Samsung 0201 of the same value"),
    "GRM188R60J476ME15D": ("CL10A476MQ8QRN", None, "curve of the Samsung 0603 of the same value, which loses more at bias"),
    "GRM035C80J225ME01D": ("GRM035C80J225ME01", None, ""), "GRT033C81A105ME13D": ("GRT033C81A105ME13", None, ""),
    "GRM033C80J224ME90D": ("GRM033C80J224ME90", None, ""), "MSASL063BC6474KFNB33": ("MSASL063BC6474KFNB33", None, ""),
}
SIZE = {"CL03": (.6, .3), "CL05": (1., .5), "CL10": (1.6, .8), "GRM0": (.6, .3), "GRT0": (.6, .3), "MSAS": (.6, .3)}
WORST_C = .8 * .85 * .95   # tolerance 20 %, X5R 15 %, ageing 5 %
X6S = .8 * .78 * .95       # 22 % from -55 to 105 C
WORST_OF = {"GRM035C80J225ME01D": X6S, "GRT033C81A105ME13D": X6S, "GRM033C80J224ME90D": X6S, "MSASL063BC6474KFNB33": X6S / .8 * .9}   # the last one +/-10 %

# Sources as in docs/fab/electrical/TABLES.md. ripple_pp: G p9. low: lowest regulator output less the lowest allowed voltage, before copper.
# step: (A, "published" or "bound", source). "bound" is a load that no single step can exceed, not a figure for a step.
RAILS = {
    "CPU": dict(net="+0V9_VDD_CPU", volt=.95, ripple_pp=90, low=.9215 - .81, low_src="0.95 V -3 % (X p10) to 0.81 V (H p35)", source="LP2.2", sense="U2.1", load="U1",
                step=(1.8, "bound", "whole CPU maximum at 1.5 GHz, G p9. We cap at 1008 MHz"), dc_A=1.8),
    "SYS": dict(net="+0V9_VDD_SYS", volt=.9, ripple_pp=90, low=.87 - .81, low_src="0.9 V factory value expected, -30 mV (X p10), to 0.81 V (H p35)", source="LP1.2", sense="U2.16", load="U1",
                step=(1.6, "bound", "whole SYS and GPU maximum, G p9. The GPU is off"), dc_A=1.1),
    "DRAM": dict(net="+1V35_VCC_DRAM", volt=1.36, ripple_pp=125, low=1.3192 - 1.283, low_src="1.36 V -3 % (X p11) to 1.283 V (D p10)", source="LP3.2", sense="U2.4", load="UD1",
                 step=(.2, "published", "refresh, IDD5B - IDD2N = 220 - 20 mA (D p41, 1866 column)"), dc_A=.5),
    "DRAM at the SoC": dict(net="+1V35_VCC_DRAM", volt=1.36, ripple_pp=125, low=1.3192 - 1.283, low_src="as DRAM, H p35 gives 1.283 V too", source="LP3.2", sense="U2.4", load="U1",
                            step=(.17, "bound", "22 data and strobe lines, 0.68 V into 30 + 60 ohm each, all on at once. RTT 60 is MR1 = 4 of U-Boot, 30 ohm assumed"), dc_A=.2),
    "+1V8": dict(net="+1V8", volt=1.8, ripple_pp=30, low=1.746 - 1.70, low_src="1.8 V -3 % (X p11) to 1.70 V of VDD18_DRAM (H p35)", source="U2.15", sense="U2.15", load="U1",
                 step=(.1, "bound", "whole 1.8 V maximum, G p9"), dc_A=.1),
    "AVCC": dict(net="+1V8_AVCC", volt=1.8, ripple_pp=30, low=1.782 - 1.764, low_src="1.8 V -1 % (V p6) to 1.764 V (H p35)", source="U10.1", sense="U10.2", load="U1",
                 step=(.1, "bound", "whole 1.8 V maximum, G p9"), dc_A=.1),
    "VCC_IO": dict(net="+3V3_VCC_IO", volt=3.3, ripple_pp=125, low=3.201 - 2.97, low_src="3.3 V -3 % (X p12) to 2.97 V (H p35)", source="U2.12", sense="U2.12", load="U1",
                   step=(.2, "bound", "whole 3.3 V IO maximum, G p9"), dc_A=.2),
    "+3V3 radio": dict(net="+3V3", volt=3.3, ripple_pp=125, low=3.236 - 3.2, low_src="3.236 V (R40, R41 over 60 K) to 3.2 V of the CYW43438", source="L2.2", sense="R40.1", load="UW1.9",
                       step=(.32, "published", "Wi-Fi sending, C p79"), dc_A=.32, crossover=(80e3, 130e3)),
    "VCC_PG": dict(net="+3V3", volt=3.3, ripple_pp=125, low=3.236 - 2.97, low_src="3.236 V (R40, R41 over 60 K) to 2.97 V (H p35)", source="L2.2", sense="R40.1", load="U1.D7",
                   step=(.012, "bound", "SDIO at 50 MHz: 5 lines at 25 MHz and the clock, 20 pF each, 3.4 V. Mean current, not that of one edge"), dc_A=.012, crossover=(80e3, 130e3)),
    "+3V3 SD card": dict(net="+3V3", volt=3.3, ripple_pp=125, low=3.236 - 2.7, low_src="3.236 V (R40, R41 over 60 K) to 2.7 V (SD)", source="L2.2", sense="R40.1", load="TF1.4",
                         step=(.2, "published", "largest current of the SD high speed mode"), dc_A=.2, crossover=(80e3, 130e3)),
}
# SY8089 p6: 89 mV at 1.8 A with 2 x 22 uF at 1.8 V, about 27 uF left at bias: 1/(2 pi f C) = 49 mOhm, f = 120 kHz. AXP313A and TLV767 publish nothing.


def strip_share(w, h):
    """Inductance of a strip over a plane (Wheeler / Hammerstad, vacuum) as a share of the parallel plate value mu0 h / w."""
    u = w / h
    return u / (u + 1.393 + .667 * log(u + 1.444)) if u > 1 else u / (2 * pi) * log(8 / u + u / 4)


class Part:
    def __init__(self, mpn, volt, worst):
        name, _, self.note = PARTS[mpn]
        c = CURVES[name]
        self.C = c["small_uF"] * 1e-6 * np.interp(volt, *zip(*c["bias"])) * (WORST_OF.get(mpn, WORST_C) if worst else 1)
        self.esr, self.esl = c["esr_mohm"], c["esl_nH"]
        self.size = SIZE[name[:4]]

    def z(self, f, extra_H=0., extra_ohm=0.):
        mhz = f / 1e6
        # The curve's ESR holds up to its own capacitance: the dielectric loss at low frequency scales with 1/C and is left as it is
        r = np.exp(np.interp(np.log(mhz), np.log([a for a, _ in self.esr]), np.log([b for _, b in self.esr]))) * 1e-3
        l = np.interp(np.log(mhz), np.log([a for a, _ in self.esl]), [b for _, b in self.esl]) * 1e-9
        w = 2 * pi * f
        return r + extra_ohm + 1j * w * (l + extra_H) + 1 / (1j * w * self.C)


class Rail:
    """Mesh of a rail with sheet and barrel branches whose impedance follows the frequency."""

    def __init__(self, board, net, root, ground, pitch=.3):
        self.board, st = board, board.stack
        mesh = dc_drop.extract(board, net, pitch, root=root)
        self.ports, n = mesh.ports, mesh.size
        group = np.arange(n)
        if mesh.ties:
            a, b = zip(*mesh.ties)
            _, group = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)
        z, y = {}, 0.
        for i, name in enumerate(st.copper):
            z[name] = (y, y + st.cu_t[name])
            y += st.cu_t[name] + (st.gaps[i][0] if i < len(st.gaps) else 0)
        self.z = z
        fills = filled_planes(root, net)
        copper = [(t.layer, sh.LineString([t.a, t.b]).buffer(t.w / 2), t.w) for t in board.tracks if t.net == net]
        copper += [(name, dc_drop.land_polygon(p), min(p.w, p.h)) for p in board.pads if p.net == net for name in st.copper if p.on(name)]
        gnd = {name: ground.get(name) for name in st.copper}
        for g in gnd.values():
            if g is not None:
                sh.prepare(g)
        I, J, K, T, X = [], [], [], [], []
        for (layer, tri, index), (a, b, g, _) in zip(mesh.elements, mesh.edges):
            mid = sh.points(tri.mean(axis=1))
            k = st.copper.index(layer)
            gap = np.zeros(len(mid))      # sum of 1 / h
            for step in (-1, 1):
                found = np.zeros(len(mid), bool)
                m = k + step
                while 0 <= m < len(st.copper):
                    if gnd[st.copper[m]] is not None:
                        here = sh.contains(gnd[st.copper[m]], mid) & ~found
                        h = z[st.copper[m]][0] - z[layer][1] if step > 0 else z[layer][0] - z[st.copper[m]][1]
                        gap[here] += 1 / h
                        found |= here
                    m += step
            h = np.where(gap > 0, 1 / np.maximum(gap, 1e-9), y)    # no plane anywhere: the thickness of the board
            share = np.ones(len(mid))
            fill = fills.get(layer)
            loose = np.arange(len(mid)) if fill is None else np.flatnonzero(~sh.contains(fill, mid))
            mine = [(s, w) for name, s, w in copper if name == layer]
            if mine and len(loose):
                q, s = sh.STRtree([s for s, _ in mine]).query(mid[loose], predicate="intersects")
                wide = np.zeros(len(loose))
                np.maximum.at(wide, q, np.array([w for _, w in mine])[s])
                for c in np.flatnonzero(wide):
                    share[loose[c]] = strip_share(wide[c], h[loose[c]])
            I.append(group[a]), J.append(group[b])
            K.append(g / st.cu_t[layer])                    # squares
            T.append(np.full(len(a), st.cu_t[layer]))
            X.append(np.repeat(MU0 * h * share, 3))         # H per square
        self.sheet = [np.concatenate(v) for v in (I, J, K, T, X)]
        self.gnd_vias = np.array([(v.x, v.y) for v in board.vias if v.net == "GND"])
        self.gnd_r = np.median([v.drill / 2 for v in board.vias if v.net == "GND"])
        rows = []
        for a, b, g, label in mesh.barrels:                 # g = pi d 1e-3 / height
            height = 1.
            place, _, span = label.rpartition(" ")
            top, bottom = span.split("/")
            height = z[bottom][0] - z[top][0]
            d = g * height / pi * 1e3
            if place.startswith("via "):
                x, yy = map(float, place[4:].split(","))
            else:
                p = next(p for p in board.pads if f"{p.ref}.{p.num}" == place)
                x, yy = p.x, p.y
            rows.append((group[a], group[b], height, d, self.loop(x, yy, d / 2, height)))
        self.barrels = np.array(rows, float).reshape(-1, 5)
        self.n, self.group = int(group.max()) + 1, group
        ends = np.r_[self.sheet[0], self.barrels[:, 0].astype(int)], np.r_[self.sheet[1], self.barrels[:, 1].astype(int)]
        _, self.piece = connected_components(coo_matrix((np.ones(len(ends[0])), ends), shape=(self.n, self.n)), directed=False)

    def loop(self, x, y, r, height):
        s = max(np.min(np.hypot(*(self.gnd_vias - (x, y)).T), initial=5.), 2 * r)
        return MU0 * height / pi * log(s / np.sqrt(r * self.gnd_r))

    def node(self, pin):
        return self.group[self.ports[pin]]

    def solve(self, f, shunts, loads, enters, copper_C=60., wall_um=20.):
        """(V, U) per ampere without the regulator: V of each load pattern in loads, U of 1 A that enters at node enters. shunts: [(node, Z)]."""
        w, rho = 2 * pi * f, dc_drop._rho(copper_C)
        i, j, k, t, x = self.sheet
        delta = np.sqrt(2 * rho / (w * MU0))
        y = [k / (rho / np.minimum(delta, t) + 1j * w * x)]
        rows, cols = [i], [j]
        if len(self.barrels):
            a, b, h, d, l = self.barrels.T
            y.append(1 / (rho * h / (pi * d * min(wall_um * 1e-3, delta)) + 1j * w * l))
            rows.append(a.astype(int)), cols.append(b.astype(int))
        i, j, y = map(np.concatenate, (rows, cols, y))
        node, z, every = np.array([n for n, _ in shunts], int), np.array([v for _, v in shunts], complex), np.arange(self.n)
        m = coo_matrix((np.r_[y, y, -y, -y, 1 / z, np.full(self.n, 1e-6)], (np.r_[i, j, i, j, node, every], np.r_[i, j, j, i, node, every])),
                       shape=(self.n, self.n)).tocsc()
        rhs = np.zeros((self.n, len(loads) + 1), complex)
        for column, currents in enumerate(loads):
            for n, amps in currents.items():
                rhs[n, column] += amps
        rhs[enters, -1] = 1
        out = splu(m, permc_spec="MMD_AT_PLUS_A", diag_pivot_thresh=.1).solve(rhs)
        return out[:, :-1], out[:, -1]


def regulated(v, u, senses, zr):
    """The regulator feeds V(sense) / Z, so the copper before the joint of its sense track costs nothing at low frequency."""
    return v - u * (v[senses] / (zr + u[senses]))


def mounting(board, rail, ref, part, ground):
    """(H, ohm) of the body of a capacitor and of the way from its GND land to its nearest GND via, over the nearest plane."""
    pad = next(p for p in board.pads if p.ref == ref and p.net == "GND")
    layer = next(name for name in board.stack.copper if pad.on(name))
    k = board.stack.copper.index(layer)
    step = 1 if k == 0 else -1
    m = k + step
    while not (ground.get(board.stack.copper[m]) is not None and ground[board.stack.copper[m]].buffer(.3).contains(sh.Point(pad.x, pad.y))) and 0 < m < len(board.stack.copper) - 1:
        m += step
    lo, hi = sorted((k, m))
    height = rail.z[board.stack.copper[hi]][0] - rail.z[board.stack.copper[lo]][1]
    length, width = part.size
    way = np.min(np.hypot(*(rail.gnd_vias - (pad.x, pad.y)).T))
    per = MU0 * height / width * strip_share(width, height)
    # The loop of the barrels is counted at the supply via
    return per * (length + way), dc_drop._rho(60) / board.stack.cu_t[layer] * way / width, way, height


def regulator(f, crossover, C, dc_ohm=1e-3):
    rp = 1 / (2 * pi * crossover * C)
    x = 1j * 2 * pi * f * rp / (2 * pi * crossover)
    return dc_ohm + rp * x / (rp + x)


def edge(freq, z, rise_s, period=1e-3, points=2 ** 20):
    """(t, V) per ampere round an edge from 0 to 1 A that rises in rise_s, in a square wave slow enough to settle. All harmonics up to 524 MHz."""
    n = np.arange(1, points // 2 + 1)
    f = n / period
    at = np.log(f)
    zf = np.interp(at, np.log(freq), z.real) + 1j * np.interp(at, np.log(freq), z.imag)
    wave = np.zeros(points // 2 + 1, complex)
    # trapezoid: edge from 0 to 1 centred at rise / 2, back half a period later
    wave[1:] = np.where(n % 2, 1 / (1j * pi * n), 0) * np.sinc(f * rise_s) * np.exp(-1j * pi * f * rise_s) * zf
    wave[0] = .5 * z.real[0]
    return np.arange(points) * period / points, np.fft.irfft(wave, points) * points


def droop(freq, z, rise_s):
    """Largest voltage per ampere of a step that rises in rise_s."""
    t, v = edge(freq, z, rise_s)
    return float(v[: len(v) // 2].max())


def peaks(freq, z):
    a = np.abs(z)
    return [(freq[i], a[i]) for i in range(1, len(a) - 1) if a[i] > a[i - 1] and a[i] >= a[i + 1] and a[i] > 1.15 * min(a[max(0, i - 15):i + 15])]


def planes(root):
    """GND copper with gaps up to 0.7 mm closed: antipads do not take the plane away, they only narrow it."""
    return {name: fill.buffer(.35).buffer(-.35) for name, fill in filled_planes(root, "GND").items() if not fill.is_empty}


def values(root):
    out = {}
    for fp in sx.children(root, "footprint"):
        p = {q[1]: q[2] for q in sx.children(fp, "property")}
        out[p.get("Reference")] = p.get("MPN", "")
    return out


def analyse(board, root, ground, mpn, net, cases, freq=FREQ):
    """{name: result} of all the load cases of one net. cases: {name: row of RAILS}."""
    rail, first = Rail(board, net, root, ground), next(iter(cases.values()))
    enters, senses = rail.node(first["source"]), rail.node(first["sense"])
    caps = sorted({p.ref for p in board.pads if p.net == net and p.ref.startswith("C") and p.ref in mpn and mpn[p.ref]})
    if lost := [c for c in caps if mpn[c] not in PARTS]:
        raise ValueError(f"{net}: no curve for {', '.join(f'{c} {mpn[c]}' for c in lost)}")
    land = {c: next(f"{p.ref}.{p.num}" for p in board.pads if p.ref == c and p.net == net) for c in caps}
    out, balls, loads = {}, {}, []
    for name, cfg in cases.items():
        balls[name] = [p for p in rail.ports if isinstance(p, str) and (p == cfg["load"] or p.startswith(cfg["load"] + "."))]
        share = defaultdict(float)
        for b in balls[name]:
            share[rail.node(b)] += 1 / len(balls[name])
        loads.append(share)
        out[name] = dict(balls=len(balls[name]), caps={}, z={}, droop={})
    home = rail.piece[senses]
    lost = [pin for pin in [first["source"], *(b for bs in balls.values() for b in bs), *(land[c] for c in caps)] if rail.piece[rail.node(pin)] != home]
    if lost:
        raise ValueError(f"{net}: no copper from {first['sense']} to {', '.join(dict.fromkeys(lost))}")
    v, u = rail.solve(1e-3, [], loads, enters)
    for n, (name, r) in enumerate(out.items()):
        ohm = regulated(v[:, n], u, senses, 1e-9)[[rail.node(b) for b in balls[name]]].real
        r["dc_mohm"], r["dc_ball"] = float(1e3 * ohm.max()), balls[name][int(ohm.argmax())]
    for worst in (False, True):
        parts = {c: Part(mpn[c], first["volt"], worst) for c in caps}
        mount = {c: mounting(board, rail, c, parts[c], ground) for c in caps}
        total = sum(p.C for p in parts.values())
        keep = [*dict.fromkeys([senses, *(rail.node(b) for bs in balls.values() for b in bs)])]
        place = {n: i for i, n in enumerate(keep)}
        raw = [[a[keep] for a in rail.solve(f, [(rail.node(land[c]), parts[c].z(f, *mount[c][:2])) for c in caps], loads, enters)] for f in freq]
        for n, (name, cfg) in enumerate(cases.items()):
            r, nodes = out[name], [place[rail.node(b)] for b in balls[name]]
            for cross in cfg.get("crossover", CROSSOVER) + ((3e3, 10e3, 25e3, 100e3, 200e3) if worst else ()):
                z = np.array([regulated(v[:, n], u, 0, regulator(f, cross, total))[nodes] for f, (v, u) in zip(freq, raw)])
                at = int(np.abs(z[freq <= FMAX]).max(axis=0).argmax())
                r["z"][worst, cross] = z[:, at]
                r["worst_ball"] = balls[name][at]
                r["droop"][worst, cross] = {ns: droop(freq, z[:, at], ns * 1e-9) for ns in RISE_NS}
            r["caps"] = {c: dict(uF=parts[c].C * 1e6, mount_nH=mount[c][0] * 1e9, way_mm=mount[c][2], note=parts[c].note) for c in caps} | r["caps"]
            r["total_uF", worst] = total * 1e6
    return out


def balls(board, root, ground, mpn, freq=(1e6, 3e6, 1e7, 2e7, 2.5e7, 5e7, 1e8, 2e8), soc="U1", names=("+3V3 radio", "VCC_IO")):
    """{ball: |Z| in mOhm at freq} of the 3.3 V balls of the SoC, each loaded alone, worst capacitors, slow regulator. For comparing one ball with another."""
    out = {}
    for name in names:
        cfg = RAILS[name]
        net, rail = cfg["net"], Rail(board, cfg["net"], root, ground)
        ports = [p for p in rail.ports if isinstance(p, str) and p.startswith(soc + ".")]
        caps = {p.ref: rail.node(f"{p.ref}.{p.num}") for p in board.pads if p.net == net and p.ref.startswith("C") and mpn.get(p.ref) in PARTS}
        parts = {c: Part(mpn[c], cfg["volt"], True) for c in caps}
        mount, total = {c: mounting(board, rail, c, parts[c], ground)[:2] for c in caps}, sum(p.C for p in parts.values())
        for f in freq:
            v, u = rail.solve(f, [(caps[c], parts[c].z(f, *mount[c])) for c in caps], [{rail.node(b): 1.} for b in ports], rail.node(cfg["source"]))
            zr = regulator(f, min(cfg.get("crossover", CROSSOVER)), total)
            for i, b in enumerate(ports):
                out.setdefault(b, []).append(1e3 * abs(regulated(v[:, i], u, rail.node(cfg["sense"]), zr)[rail.node(b)]))
    return out


# VCC_PG, waiver draft B16. C12 has no via of its own, so its ball D7 is held by this instead.
# Ripple: H616 guide V1.0 p9, 125 mV peak to peak, 62.5 mV one way. Load: 12 mA on average, SDIO at 3.4 V (COMMON_ROWS.md). Above 20 MHz C12 alone counts
PG_BALL, PG_CAP, PG_MOHM, PG_HZ, PG_CAP_MM = "U1.D7", "C12", 62.5 / 12e-3, (1e6, 2e7), 3.


def vcc_pg(board, root, ground, mpn):
    """(highest |Z| of the ball in mOhm from 1 to 20 MHz, its frequency, mm from C12 to the ball, [what is wrong])."""
    pads, wrong = {f"{p.ref}.{p.num}": p for p in board.pads}, []
    ball, caps = pads[PG_BALL], [p for p in board.pads if p.ref == PG_CAP and p.net == pads[PG_BALL].net]
    mm = min((float(np.hypot(p.x - ball.x, p.y - ball.y)) for p in caps), default=np.inf)
    if ball.net != RAILS["VCC_PG"]["net"]:
        wrong.append(f"{PG_BALL} is on {ball.net}")
    if not caps or mpn.get(PG_CAP) not in PARTS or Part(mpn[PG_CAP], 0., False).C < .7e-7:   # the maker's small-signal value of a 100 nF part is 78 nF
        wrong.append(f"{PG_CAP} is not a capacitor of at least 100 nF on {ball.net}")
    if mm > PG_CAP_MM:
        wrong.append(f"{PG_CAP} stands {mm:.2f} mm from {PG_BALL}, at most {PG_CAP_MM:g}")
    # C12 swings with the track to the pour. The peak is sharp, so it is looked at a second time, 1 % apart
    mohm = lambda freq: np.array(balls(board, root, ground, mpn, freq, names=("+3V3 radio",))[PG_BALL])
    freq = np.geomspace(*PG_HZ, 25)
    z = mohm(freq)
    at = int(z.argmax())
    near = np.geomspace(freq[max(at - 1, 0)], freq[min(at + 1, 24)], 25)
    freq, z = np.append(freq, near), np.append(z, mohm(near))
    if not (z <= PG_MOHM).all():
        wrong.append(f"|Z| of {PG_BALL} is {z.max():.0f} mOhm at {freq[z.argmax()] / 1e6:.1f} MHz, at most {PG_MOHM:.0f}")
    return float(z.max()), float(freq[z.argmax()]), mm, wrong


def verdict(cfg, r):
    """What is allowed, what the network gives and what follows."""
    amps, kind, src = cfg["step"]
    dc_mV = r["dc_mohm"] * cfg["dc_A"]
    allowed = min(cfg["ripple_pp"] / 2, 1e3 * cfg["low"] - dc_mV)
    slow, fast = cfg.get("crossover", CROSSOVER)
    row = dict(allowed_mV=allowed, governs="ripple of G p9" if cfg["ripple_pp"] / 2 <= 1e3 * cfg["low"] - dc_mV else cfg["low_src"],
               dc_mV=dc_mV, target_mohm=allowed / amps, held={})
    for ns in RISE_NS:
        row["held"][ns] = (allowed / 1e3 / r["droop"][True, slow][ns], allowed / 1e3 / r["droop"][False, fast][ns])
    def least(ns):
        good = [c for (worst, c), d in r["droop"].items() if worst and 1e3 * amps * d[ns] <= allowed]
        return min(good, default=None)

    row["droop_mV"] = {ns: (1e3 * amps * r["droop"][False, fast][ns], 1e3 * amps * r["droop"][True, slow][ns]) for ns in RISE_NS}
    row["needs_kHz"] = {ns: (c := least(ns)) and c / 1e3 for ns in RISE_NS}
    hold, sharp, board = row["held"], RISE_NS[0], RISE_NS[1]
    best = allowed / 1e3 / r["droop"][True, fast][board]
    if allowed <= 0:
        row["result"] = "FAIL, the copper alone takes the margin"
    elif "crossover" in cfg and kind == "published" and max(row["droop_mV"][sharp]) <= allowed:
        row["result"] = "PASS on typical curves of the makers"
    elif row["needs_kHz"][board] is None:
        row["result"] = ("FAIL" if kind == "published" else "NOT PROVABLE") + f", holds {best:.3g} of {amps} A in {board:g} ns even with a regulator of {fast / 1e3:g} kHz"
    else:
        row["result"] = f"NOT PROVABLE, holds {amps} A in {board:g} ns if the regulator crosses over at {row['needs_kHz'][board]:g} kHz or more"
    row["result"] += f". In {sharp:g} ns " + (f"it holds {hold[sharp][0]:.2f} A in the worst case, the rest has to come from package and chip" if hold[sharp][0] < amps else "too")
    return row


def report(name, cfg, r, v):
    z = r["z"][True, min(cfg.get("crossover", CROSSOVER))]
    band = FREQ <= FMAX
    over = FREQ[band][np.abs(z[band]) * 1e3 > v["target_mohm"]]
    out = [f"\n{name} ({cfg['net']}), {r['balls']} pins, worst {r['worst_ball']}, {len(r['caps'])} capacitors, {r['total_uF', False]:.1f} uF at bias, {r['total_uF', True]:.1f} uF at worst",
           f"  {v['result']}",
           f"  allowed {v['allowed_mV']:.1f} mV one way ({v['governs']}; copper takes {v['dc_mV']:.1f} mV at {cfg['dc_A']} A, worst {r['dc_ball']})",
           f"  step {cfg['step'][0]} A, {cfg['step'][1].upper()}: {cfg['step'][2]}. Flat target {v['target_mohm']:.0f} mOhm, "
           + (f"exceeded from {over[0] / 1e6:.3g} to {over[-1] / 1e6:.3g} MHz (worst case)" if len(over) else "kept up to 100 MHz (worst case)")]
    out.append("  |Z| mOhm, worst case: " + ", ".join(f"{f / 1e6:g} MHz {1e3 * abs(np.interp(f, FREQ, np.abs(z))):.0f}" for f in (1e4, 1e5, 1e6, 1e7, 3e7, 1e8)))
    out.append("  antiresonances: " + (", ".join(f"{f / 1e6:.3g} MHz {1e3 * a:.0f} mOhm" for f, a in peaks(FREQ, z)) or "none"))
    for ns in RISE_NS:
        out.append(f"  rise {ns:g} ns: droop {v['droop_mV'][ns][0]:.1f} to {v['droop_mV'][ns][1]:.1f} mV, largest step held {v['held'][ns][0]:.2f} to {v['held'][ns][1]:.2f} A")
    far = sorted(r["caps"].items(), key=lambda q: -q[1]["mount_nH"])[:3]
    out.append("  mounting beside the via loop: " + ", ".join(f"{c} {d['mount_nH']:.2f} nH ({d['way_mm']:.2f} mm to a GND via)" for c, d in far))
    if notes := [f"{', '.join(c for c, d in r['caps'].items() if d['note'] == note)}: {note}" for note in dict.fromkeys(d["note"] for d in r["caps"].values()) if note]:
        out.append("  assumed: " + "; ".join(notes))
    return out


def plot(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots((len(rows) + 2) // 3, 3, figsize=(15, 4 * ((len(rows) + 2) // 3)), squeeze=False)
    for ax in axes.flat[len(rows):]:
        ax.axis("off")
    for ax, (name, (cfg, r, v)) in zip(axes.flat, rows.items()):
        slow, fast = cfg.get("crossover", CROSSOVER)
        lo, hi = (np.abs(r["z"][k]) * 1e3 for k in ((False, fast), (True, slow)))
        ax.fill_between(FREQ / 1e6, np.minimum(lo, hi), np.maximum(lo, hi), color="#2a78d6", alpha=.25, lw=0)
        ax.loglog(FREQ / 1e6, hi, color="#2a78d6", lw=2, label="worst case")
        ax.axhline(v["target_mohm"], color="#e34948", lw=1.5, ls="--", label=f"target for {cfg['step'][0]} A ({cfg['step'][1]})")
        ax.axvline(FMAX / 1e6, color="#898781", lw=1, ls=":")
        ax.set_title(f"{name}, worst pin {r['worst_ball']}", fontsize=10, loc="left")
        ax.set_xlabel("MHz"), ax.set_ylabel("mOhm"), ax.grid(alpha=.25), ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=110)


def main():
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", type=Path)
    cli.add_argument("--json", type=Path)
    cli.add_argument("--plot", type=Path)
    cli.add_argument("--rail", action="append")
    cli.add_argument("--balls", action="store_true", help="only |Z| of each 3.3 V ball of the SoC, loaded alone, and the check of VCC_PG")
    args = cli.parse_args()
    board, root = routing.load(args.pcb, args.pcb.with_suffix(".kicad_pro")), sx.load(args.pcb)
    ground, mpn, rows, bad = planes(root), values(root), {}, 0
    if args.balls:
        print("mOhm at 1, 3, 10, 20, 25, 50, 100 and 200 MHz")
        for ball, z in balls(board, root, ground, mpn).items():
            print(ball, *(f"{v:.0f}" for v in z))
        z, f, mm, wrong = vcc_pg(board, root, ground, mpn)
        print(f"{PG_BALL}: at most {z:.0f} of {PG_MOHM:.0f} mOhm from 1 to 20 MHz, at {f / 1e6:.1f} MHz. {PG_CAP} {mm:.2f} mm away", *(f"FAIL {w}" for w in wrong), sep="\n")
        raise SystemExit(bool(wrong))
    print(f"PDN of {args.pcb.name}. Results rest on typical capacitor curves. No PASS where a regulator loop is assumed")
    for net in dict.fromkeys(cfg["net"] for cfg in RAILS.values()):
        cases = {n: cfg for n, cfg in RAILS.items() if cfg["net"] == net and (not args.rail or n in args.rail)}
        if not cases:
            continue
        try:
            found = analyse(board, root, ground, mpn, net, cases)
        except ValueError as exc:
            print(f"\n{', '.join(cases)}: FAIL, not calculated: {exc}")
            bad += 1
            continue
        for name, r in found.items():
            v = verdict(cases[name], r)
            bad += v["result"].startswith("FAIL")
            rows[name] = cases[name], r, v
            print(*report(name, cases[name], r, v), sep="\n", flush=True)
    if args.plot:
        plot(rows, args.plot)
    if args.json:
        args.json.write_text(json.dumps({n: dict(verdict=v, worst_ball=r["worst_ball"], dc_mohm=r["dc_mohm"], capacitors=r["caps"], MHz=list(FREQ / 1e6),
                                                 mohm={f"{'worst' if w else 'typical'}, {c / 1e3:g} kHz": list(np.abs(z) * 1e3) for (w, c), z in r["z"].items()})
                                         for n, (_, r, v) in rows.items()}, indent=1))
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
