"""Signal lines of a board as chains of real line sections, vias and shunts, and their coupling to the neighbours. Used by ddr_eye, usb_channel, hdmi_channel.

Lines: quasi-TEM. Impedance, delay and coupling of every width, layer and gap come from the 2-D field solution of the pipeline (rea_hardware.quasitem),
with the mask and dielectric assumptions of rea/critical.json. Losses: skin effect, doubled for roughness, and the loss factor of the laminate.
Coupling between lines is first order: the current and voltage of the neighbour, reflections included, drive the victim along every step they run
beside each other on the layer. The reaction back on the neighbour is left out. test_channel_6l.py compares this with the exact even and odd modes.
A victim couples to every neighbour within REACH_MM even if a third track lies between them: too much, never too little.
"""
from collections import defaultdict
import heapq
import json
from math import dist, exp, hypot, log, pi, sqrt
from pathlib import Path

import numpy as np
import shapely as sh

from rea_hardware import quasitem
from rea_hardware.gates import dc_drop, line_sections
from rea_hardware.gates.reference import filled_planes

ROOT = Path(__file__).resolve().parents[2]
C0, MU0, EPS0 = 2.99792458e11, 4e-7 * pi * 1e-3, 8.854e-15     # mm/s, H/mm, F/mm
RHO = 1.7241e-5 * 1.16                                         # ohm mm, 60 C
STEP_MM, REACH_MM = .2, .6
GAPS = (.08, .1, .13, .17, .23, .32, .45, .6)
DF = .019                                                      # Nan Ya NP-155 sheet, 1080 prepreg, see feed_loss.py


def config():
    return line_sections.Profile.model_validate(json.loads((ROOT / "rea/critical.json").read_text())["line_sections"])


class Fields:
    """Per mm: L, C of a line alone, Lm and Cm to a neighbour, odd-mode Z of a pair. Solved once for each geometry."""

    def __init__(self, stack, cfg=None, resolution=16):
        self.stack, self.cfg, self.resolution, self.cache = stack, cfg or config(), resolution, {}

    def _solve(self, layer, w, gap, mode):
        key = layer, round(w, 4), gap, mode
        if key not in self.cache:
            r = quasitem.solve(line_sections.section(self.stack, layer, round(w, 4), gap, self.cfg), mode, resolution=self.resolution)
            self.cache[key] = r["cap_pF_m"] * 1e-15, 1 / (C0 ** 2 * r["vacuum_pF_m"] * 1e-15)      # F/mm, H/mm
        return self.cache[key]

    def alone(self, layer, w):
        return self._solve(layer, w, None, "single")

    def pair(self, layer, w, gap):
        """(C odd, L odd, C even, L even) per mm, linear in log(gap) between the solved gaps."""
        gap = min(max(gap, GAPS[0]), GAPS[-1])
        k = min(max(np.searchsorted(GAPS, gap), 1), len(GAPS) - 1)
        a, b = GAPS[k - 1], GAPS[k]
        t = log(gap / a) / log(b / a)
        lo, hi = ([*self._solve(layer, w, g, "odd"), *self._solve(layer, w, g, "even")] for g in (a, b))
        return [p + t * (q - p) for p, q in zip(lo, hi)]

    def mutual(self, layer, w, gap):
        """(Cm, Lm) per mm, both positive."""
        co, lo, ce, le = self.pair(layer, w, gap)
        return (co - ce) / 2, (le - lo) / 2


class Line:
    """The way from one pad to another as arrays over steps of at most STEP_MM, vias at their place, off-path copper as stubs."""

    def __init__(self, board, net, start, end):
        self.net, self.board = net, board
        st = board.stack
        nodes, adj = {}, defaultdict(list)

        def node(layer, xy):
            return nodes.setdefault((layer, round(xy[0], 3), round(xy[1], 3)), len(nodes))

        vias = [v for v in board.vias if v.net == net]
        pads = [(f"{p.ref}.{p.num}", p, dc_drop.land_polygon(p)) for p in board.pads if p.net == net]
        tracks = [t for t in board.tracks if t.net == net and t.length > 0]

        def snap(layer, q):
            """The via or land that holds this end of a track, else the point itself."""
            for v in vias:
                if dist(q, (v.x, v.y)) <= v.size / 2 + .005 and layer in board.span(v):
                    return ("via", v.x, v.y)
            for name, p, land in pads:
                if p.on(layer) and land.buffer(.005).covers(sh.Point(q)):
                    return ("pad", name, 0.)
            return None

        ids = {}

        def key(layer, q):
            place = snap(layer, q)
            if place is None:
                return node(layer, q)
            if place[0] == "via":
                return node(layer, place[1:])
            return ids.setdefault(place, node(f"pad {place[1]}", (0, 0)))

        ends = defaultdict(list)
        for t in tracks:
            ends[t.layer] += [t.a, t.b]
        self.total_mm = sum(t.length for t in tracks)
        for t in tracks:
            cut = {0., 1.}
            line = sh.LineString([t.a, t.b])
            for q in ends[t.layer] + [(v.x, v.y) for v in vias if t.layer in board.span(v)] + [(p.x, p.y) for _, p, _ in pads if p.on(t.layer)]:
                if q not in (t.a, t.b) and line.distance(sh.Point(q)) <= t.w / 2:
                    cut.add(round(line.project(sh.Point(q)) / t.length, 9))
            cut = sorted(c for c in cut if 0 <= c <= 1)
            pts = [tuple(a + c * (b - a) for a, b in zip(t.a, t.b)) for c in cut]
            for a, b in zip(pts, pts[1:]):
                i, j = key(t.layer, a), key(t.layer, b)
                if i != j:
                    e = ("line", t.layer, t.w, a, b)
                    adj[i].append((j, dist(a, b), e)), adj[j].append((i, dist(a, b), ("line", t.layer, t.w, b, a)))
        # ends that lie inside another track without sharing a point
        points = [(k, n) for k, n in nodes.items() if not k[0].startswith("pad")]
        for (la, xa, ya), i in points:
            for (lb, xb, yb), j in points:
                gap = dist((xa, ya), (xb, yb))
                if i < j and la == lb and gap <= .06:                # dearer than a track, so it never replaces one
                    adj[i].append((j, 2 * gap + 1e-6, None)), adj[j].append((i, 2 * gap + 1e-6, None))
        for v in vias:
            at = [(k[0], n) for k, n in nodes.items() if k[1:] == (round(v.x, 3), round(v.y, 3)) and k[0] in st.copper]
            for a, i in at:
                for b, j in at:
                    if i != j:
                        adj[i].append((j, 1.5 * abs(st.copper.index(a) - st.copper.index(b)) / 5 + 1e-6, ("via", v, a, b)))
            for name, p, land in pads:                  # via in the land
                if land.covers(sh.Point(v.x, v.y)):
                    for a, i in at:
                        k = ids.setdefault(("pad", name, 0.), node(f"pad {name}", (0, 0)))
                        side = next(c for c in st.copper if p.on(c))
                        e = None if a == side else ("via", v, side, a)
                        adj[k].append((i, 1e-3, e)), adj[i].append((k, 1e-3, None if e is None else ("via", v, a, side)))
        a, b = (ids.get(("pad", n, 0.)) for n in (start, end))
        if a is None or b is None:
            raise ValueError(f"{net}: no track at {start if a is None else end}")
        far, back, heap = {a: 0.}, {}, [(0., a)]
        while heap:
            d, i = heapq.heappop(heap)
            if d > far[i]:
                continue
            for j, w, e in adj[i]:
                if d + w < far.get(j, 1e9) - 1e-12:
                    far[j], back[j] = d + w, (i, e)
                    heapq.heappush(heap, (d + w, j))
        if b not in far:
            raise ValueError(f"{net}: {start} and {end} are not joined")
        path, i, way = [], b, [b]
        while i != a:
            i, e = back[i]
            way.append(i)
            if e:
                path.append((way[-2], e))
        path.reverse()
        # copper off the path, by the node of the path it hangs on
        on, seen, self.stubs = set(way), set(way), []
        for i in way:
            mm, stack_ = 0., [j for j, _, e in adj[i] if j not in on]
            for j, w, e in adj[i]:
                if j not in seen and e and e[0] == "line":
                    mm += w
            todo = [j for j in stack_ if j not in seen]
            while todo:
                j = todo.pop()
                if j in seen:
                    continue
                seen.add(j)
                for k, w, e in adj[j]:
                    if k not in seen and e and e[0] == "line":
                        mm += w
                    if k not in seen:
                        todo.append(k)
            if mm > .02:
                self.stubs.append((i, mm))
        rows, self.vias, hang = [], [], []
        tail = {}
        for n, (to, e) in enumerate(path):
            if e[0] == "via":
                self.vias.append((len(rows), e[1], e[2], e[3]))
            else:
                _, layer, w, p, q = e
                mm = dist(p, q)
                k = max(1, int(np.ceil(mm / STEP_MM)))
                for s in range(k):
                    c = (s + .5) / k
                    rows.append((st.copper.index(layer), w, mm / k, p[0] + c * (q[0] - p[0]), p[1] + c * (q[1] - p[1]), (q[0] - p[0]) / mm, (q[1] - p[1]) / mm))
            tail[to] = len(rows)
        self.hang = [(tail.get(i, 0), mm) for i, mm in self.stubs]
        rows = self._merge(rows)
        self.steps = np.array(rows, float).reshape(-1, 7)
        self.mm = float(self.steps[:, 2].sum())

    def _merge(self, rows):
        """Chords of an arc as one step of at most STEP_MM, never over a via or a stub."""
        stops, out, place = {k for k, *_ in self.vias} | {k for k, _ in self.hang}, [], {0: 0}
        for k, r in enumerate(rows):
            last = out[-1] if out else None
            if last and k not in stops and last[:2] == r[:2] and last[2] + r[2] <= STEP_MM and last[5] * r[5] + last[6] * r[6] > .9:
                mm = last[2] + r[2]
                mix = [(p * last[2] + q * r[2]) / mm for p, q in zip(last[3:], r[3:])]
                size = hypot(mix[2], mix[3])
                out[-1] = (*r[:2], mm, mix[0], mix[1], mix[2] / size, mix[3] / size)
            else:
                out.append(r)
            place[k + 1] = len(out)
        self.vias = [(place[k], *v) for k, *v in self.vias]
        self.hang = [(place[k], mm) for k, mm in self.hang]
        return out

    def layer(self, k):
        return self.board.stack.copper[int(self.steps[k, 0])]


def barrels(signal, ground, reach=6., extra=None):
    """extra: H/mm in series with each ground barrel. H/mm matrix of signal barrels [(x, y, radius)] whose return shares all GND barrels within reach, by the least energy: the exact two
    dimensional answer for long parallel rods. GND planes only carry the current between the rods; what they carry through their capacitance is left out."""
    x = np.array(signal, float).reshape(-1, 3)
    g = np.array(ground, float).reshape(-1, 3)
    far = np.hypot(g[:, None, 0] - x[None, :, 0], g[:, None, 1] - x[None, :, 1]).min(axis=1)
    near = (far <= max(reach, far.min())) & (far > 1e-6)
    g = g[near]
    a = np.r_[x, g]
    d = np.hypot(a[:, None, 0] - a[None, :, 0], a[:, None, 1] - a[None, :, 1])
    np.fill_diagonal(d, a[:, 2])
    p, n, m = -MU0 / (2 * pi) * np.log(np.maximum(d, np.minimum(a[:, None, 2], a[None, :, 2]))), len(x), len(g)
    if extra is not None:
        p[n:, n:] += np.diag(np.asarray(extra, float)[near])
    # ground currents ig: all at one potential u, sum(ig) = -sum(is)
    system = np.block([[p[n:, n:], -np.ones((m, 1))], [np.ones((1, m)), np.zeros((1, 1))]])
    answer = np.linalg.solve(system, np.r_[-p[n:, :n], -np.ones((1, n))])
    return p[:n, :n] + p[:n, n:] @ answer[:m] - np.ones((n, 1)) @ answer[m:]


def rods(board):
    return [(v.x, v.y, v.drill / 2) for v in board.vias if v.net == "GND" and board.stack.copper[0] in board.span(v) and board.stack.copper[-1] in board.span(v)]


class Returns:
    """Loops of the signal barrels of a board between its planes. Where both planes of a gap are GND, the GND vias carry the return. Where one is a
    supply, only capacitors join them: joined=False takes those of the board alone (too much coupling), joined=True takes the planes as one
    (too little). Decoupling inside the chips, not published, puts the truth between the two."""
    ESL, LAND, WAY = .25e-9, .4e-9, .5e-9          # H, H, H/mm: 0201 on the makers' pages, its lands and the way to its vias over the plane (pdn.mounting gives 0.5 to 1.1 nH)

    def __init__(self, board, root, nets, joined):
        st, self.at = board.stack, {}
        self.z, y = {}, 0.
        for i, name in enumerate(st.copper):
            self.z[name] = y + st.cu_t[name] / 2
            y += st.cu_t[name] + (st.gaps[i][0] if i < len(st.gaps) else 0)
        vias = [v for v in board.vias if v.net in nets]
        self.at = {(v.net, v.x, v.y): i for i, v in enumerate(vias)}
        spots = [sh.Point(v.x, v.y) for v in vias]
        lands = {(p.ref, p.net): p for p in board.pads if p.ref.startswith("C")}
        fills = {n: filled_planes(root, n) for n in {n for _, n in lands} | {"GND"} if n}
        self.planes = {}
        for name in st.copper[1:-1]:
            count = {n: sum(f[name].distance(q) < .6 for q in spots) for n, f in fills.items() if name in f}
            if count and max(count.values()) > len(spots) / 2:
                self.planes[name] = max(count, key=lambda n: (count[n], n == "GND"))
        ground, x = rods(board), [(v.x, v.y, v.drill / 2) for v in vias]
        order = list(self.planes)
        same = barrels(x, ground)
        self.gaps = [(-1., self.z[order[0]] if order else 9., same)]
        for a, b in zip(order, order[1:]):
            m, high = same, self.z[b] - self.z[a]
            pair = {self.planes[a], self.planes[b]}
            if len(pair) == 2 and not joined:
                posts, extra = [], []
                for (ref, net), p in lands.items():
                    q = lands.get((ref, *(pair - {net}))) if net in pair else None
                    if q is not None and net == min(pair):
                        down = [min((v for v in board.vias if v.net == k.net), key=lambda v: hypot(v.x - k.x, v.y - k.y)) for k in (p, q)]
                        way = sum(hypot(v.x - k.x, v.y - k.y) for v, k in zip(down, (p, q)))
                        face = self.z[next(n for n in (st.copper[0], st.copper[-1]) if n in p.layers)]
                        posts.append(((p.x + q.x) / 2, (p.y + q.y) / 2, .075))
                        extra.append((self.ESL + self.LAND + self.WAY * way + self.descent(*down, min(abs(face - self.z[a]), abs(face - self.z[b])))) / high)
                m = barrels(x, posts, 60., extra)
            elif len(pair) == 1 and pair != {"GND"}:
                m = barrels(x, [(v.x, v.y, v.drill / 2) for v in board.vias if v.net in pair])
            self.gaps.append((self.z[a], self.z[b], m))
        if order:
            self.gaps.append((self.z[order[-1]], 99., same))

    @staticmethod
    def descent(v, q, mm):
        """H of the two vias of a capacitor, currents opposite, over the mm from its face to the first plane of the gap."""
        return mm * MU0 / pi * log(max(hypot(v.x - q.x, v.y - q.y), .2) / sqrt(v.drill * q.drill / 4))

    def __call__(self, v, a, b, q, c, d):
        """H between barrel v, passed from layer a to b, and barrel q, passed from c to d."""
        i, j = self.at[v.net, v.x, v.y], self.at[q.net, q.x, q.y]
        (l1, h1), (l2, h2) = sorted((self.z[a], self.z[b])), sorted((self.z[c], self.z[d]))
        total = sum(max(0., min(h1, h2, hi) - max(l1, l2, lo)) * m[i, j] for lo, hi, m in self.gaps)
        return float(total) * (1 if (self.z[b] > self.z[a]) == (self.z[d] > self.z[c]) else -1)


class Chain:
    """Lumped sections of one line: series Z and shunt Y of every step over the frequencies f."""

    def __init__(self, line, fields, f, via_pF=.5, mate=None, caps=()):
        """mate: the other Line of a pair, for its odd mode (half circuit), else the line alone. caps: [(x, y, farad)] to GND, put at the nearest step."""
        mates = None
        if mate is not None:
            mates = [None] * len(line.steps)
            for i, _, gap, _ in beside(line, mate):
                mates[i] = gap
        self.line, self.f, self.fields, self.caps = line, f, fields, caps
        st, w = line.board.stack, 2 * pi * f
        gnd = rods(line.board)
        z = {}
        y = 0.
        for i, name in enumerate(st.copper):
            z[name] = y + st.cu_t[name] / 2
            y += st.cu_t[name] + (st.gaps[i][0] if i < len(st.gaps) else 0)
        self.parts, self.at = [], np.zeros(len(line.steps), int)      # (kind, series Z, shunt Y); index of each step
        self.via_at = []
        shunt = defaultdict(list)
        for k, mm in line.hang:
            shunt[k].append(mm)
        lumps = defaultdict(float)
        for x, y_, farad in caps:
            k = int(np.hypot(line.steps[:, 3] - x, line.steps[:, 4] - y_).argmin())
            lumps[k + 1 if k > len(line.steps) / 2 else k] += farad
        vias = defaultdict(list)
        for k, v, a, b in line.vias:
            vias[k].append((v, a, b))
        for k in range(len(line.steps) + 1):
            for v, a, b in vias[k]:
                height = abs(z[a] - z[b])
                loop = getattr(fields, "returns", None)
                if loop:
                    L = loop(v, a, b, v, a, b)
                else:
                    L = height * float(barrels([(v.x, v.y, v.drill / 2)], gnd)[0, 0]) if height and gnd else 0.
                twin = min((q for q in mate.vias), key=lambda q: hypot(q[1].x - v.x, q[1].y - v.y), default=None) if mate is not None else None
                if L and twin is not None and hypot(twin[1].x - v.x, twin[1].y - v.y) < 2:       # the opposite current in the other barrel
                    q = twin[1]
                    L -= loop(v, a, b, *twin[1:]) if loop else height * float(barrels([(v.x, v.y, v.drill / 2), (q.x, q.y, q.drill / 2)], gnd)[0, 1])
                self.via_at.append((len(self.parts), v, height, a, b))
                self.parts.append(("shunt", None, 1j * w * via_pF * 1e-12 / 2))
                self.parts.append(("series", 1j * w * L, None))
                self.parts.append(("shunt", None, 1j * w * via_pF * 1e-12 / 2))
            if lumps[k]:
                self.parts.append(("shunt", None, 1j * w * lumps[k]))
            for mm in shunt[k]:
                i = min(k, len(line.steps) - 1)
                self.parts.append(("shunt", None, 1j * w * fields.alone(line.layer(i), line.steps[i, 1])[0] * mm))
            if k < len(line.steps):
                layer, wide, mm = line.layer(k), line.steps[k, 1], line.steps[k, 2]
                gap = mates[k] if mates is not None else None
                C, L = fields.alone(layer, wide) if gap is None else fields.pair(layer, wide, gap)[:2]
                rs = np.sqrt(pi * f * 4e-7 * pi * RHO * 1e-3)                  # ohm per square, skin effect
                R = np.maximum(2 * rs / (2 * (wide + st.cu_t[layer])) * 1.3, RHO / (wide * st.cu_t[layer]))   # twice for roughness, 1.3 for the plane
                self.at[k] = len(self.parts)
                self.parts.append(("line", (R + 1j * w * L), (1j * w * C * (1 - 1j * DF)), mm))

    def _walk(self, V, I, forward):
        """State (V, I) at every boundary, I towards the end of the line."""
        n = len(self.parts)
        vs, cs = np.empty((n + 1, len(self.f)), complex), np.empty((n + 1, len(self.f)), complex)
        order = range(n) if forward else range(n - 1, -1, -1)
        k0 = 0 if forward else n
        vs[k0], cs[k0] = V, I
        for i in order:
            p, a = self.parts[i], i if forward else i + 1
            b = i + 1 if forward else i
            sign = 1 if forward else -1
            if p[0] == "line":
                g, zc = np.sqrt(p[1] * p[2]) * p[3], np.sqrt(p[1] / p[2])
                ch, sh_ = np.cosh(g), np.sinh(g)
                vs[b] = ch * vs[a] - sign * zc * sh_ * cs[a]
                cs[b] = ch * cs[a] - sign * sh_ / zc * vs[a]
            elif p[0] == "series":
                vs[b], cs[b] = vs[a] - sign * p[1] * cs[a], cs[a]
            else:
                vs[b], cs[b] = vs[a], cs[a] - sign * p[2] * vs[a]
        return vs, cs

    def drive(self, zs, ys, yl):
        """V, I along the line for a source of 1 V behind zs, with shunt ys at the driver and yl at the receiver."""
        v, i = self._walk(np.ones(len(self.f), complex), yl * np.ones(len(self.f)), False)
        source = v[0] + zs * (i[0] + ys * v[0])
        return v / source, i / source

    def listen(self, zs, ys, yl):
        """V, I along the line for 1 A put into the receiver node: by reciprocity the answer of the receiver to a source anywhere on the line."""
        v, i = self._walk(np.ones(len(self.f), complex), -(ys + 1 / zs) * np.ones(len(self.f)), True)
        amps = v[-1] * yl - i[-1]
        return v / amps, i / amps

    def abcd(self):
        a = self._walk(np.ones(len(self.f), complex), np.zeros(len(self.f), complex), False)
        b = self._walk(np.zeros(len(self.f), complex), np.ones(len(self.f), complex), False)
        return a[0][0], b[0][0], a[1][0], b[1][0]


def beside(victim, other, reach=REACH_MM):
    """[(step of the victim, step of the other, gap mm, cosine)] of the steps on one layer that lie beside each other."""
    a, b = victim.steps, other.steps
    if not len(a) or not len(b):
        return []
    dx, dy = b[None, :, 3] - a[:, None, 3], b[None, :, 4] - a[:, None, 4]
    cos = a[:, None, 5] * b[None, :, 5] + a[:, None, 6] * b[None, :, 6]
    along = np.abs(dx * a[:, None, 5] + dy * a[:, None, 6])
    gap = np.hypot(dx, dy)
    ok = (a[:, None, 0] == b[None, :, 0]) & (along <= (a[:, None, 2] + b[None, :, 2]) / 2 + .02) & (np.abs(cos) > .3)
    across = np.where(ok, np.abs(dx * a[:, None, 6] - dy * a[:, None, 5]) - (a[:, None, 1] + b[None, :, 1]) / 2, 9)
    ok &= across <= reach
    out = []
    for i in np.flatnonzero(ok.any(axis=1)):
        j = int(np.where(ok[i], across[i] + 1e-3 * gap[i], 99).argmin())
        out.append((int(i), j, float(max(across[i, j], .05)), float(cos[i, j])))
    return out


def barrel_answers(chains, driven, heard, mutual):
    """{(victim, driven): V at the receiver of the victim for 1 V in the source of the driven line} through all barrels at once, reactions included.
    mutual: H between the barrels in the order of the chains, 0 on the diagonal and within a line taken as given. (victim, victim) is the change of its own signal."""
    where = [(n, i + 1) for n, c in chains.items() for i, *_ in c.via_at]
    f = next(iter(chains.values())).f
    nb, nf = len(where), len(f)
    if not nb:
        return {}
    own, answer, green = np.zeros((nf, nb, len(chains)), complex), np.zeros((nf, nb), complex), np.zeros((nf, nb, nb), complex)
    names = list(chains)
    for i, (n, p) in enumerate(where):
        own[:, i, names.index(n)] = driven[n][1][p]
        (vl, il), (vr, ir) = heard[n], driven[n]
        w = vr[p] * il[p] - vl[p] * ir[p]                       # the same all along the line
        answer[:, i] = il[p] * vr[-1] / w                       # receiver for 1 V in series with the barrel
        for j, (m, q) in enumerate(where):
            if m == n:
                green[:, i, j] = il[min(p, q)] * ir[max(p, q)] / w
    z = -2j * pi * f[:, None, None] * mutual                    # V in series with a barrel for the currents of the others
    amps = np.linalg.solve(np.eye(nb) - green @ z, own)
    volts = z @ amps
    out = {}
    for v, n in enumerate(names):
        mine = [i for i, (m, _) in enumerate(where) if m == n]
        for d, m in enumerate(names):
            if mine:
                out[n, m] = sum(answer[:, i] * volts[:, i, d] for i in mine)
    return out


def barrel_matrix(chains, loop):
    """H between all barrels of the chains by a Returns, 0 on the diagonal (the own loop is in the chain)."""
    v = [(q, a, b) for c in chains.values() for _, q, _, a, b in c.via_at]
    m = np.array([[0. if x is y else loop(*x, *y) for y in v] for x in v])
    return m.reshape(len(v), len(v))


def crosstalk(victim, other, fields, heard, driven, pairs=None, barrels_too=True):
    """Voltage at the receiver of the victim for 1 V in the source of the other line. heard, driven: listen() and drive() of the two chains."""
    f = victim.f
    w, out = 2 * pi * f, np.zeros(len(f), complex)
    (vh, ih), (vd, id_) = heard, driven
    for i, j, gap, cos in beside(victim.line, other.line) if pairs is None else pairs:
        layer, wide, mm = victim.line.layer(i), min(victim.line.steps[i, 1], other.line.steps[j, 1]), victim.line.steps[i, 2]
        cm, lm = fields.mutual(layer, wide, gap)
        a, b = victim.at[i], other.at[j]
        out += 1j * w * mm * (cm * (vd[b] + vd[b + 1]) / 2 * (vh[a] + vh[a + 1]) / 2 * abs(cos) + lm * cos * (id_[b] + id_[b + 1]) / 2 * (ih[a] + ih[a + 1]) / 2)
    if not barrels_too:
        return out
    loop = getattr(fields, "returns", None)
    gnd = None if loop else rods(victim.line.board)
    for a, v, high, *way in victim.via_at:              # barrels side by side, the return shared by all GND vias around
        for b, q, high2, *way2 in other.via_at:
            if hypot(v.x - q.x, v.y - q.y) < (12 if loop else 3) and (loop or gnd) and min(high, high2):
                m = loop(v, *way, q, *way2) if loop else min(high, high2) * float(barrels([(v.x, v.y, v.drill / 2), (q.x, q.y, q.drill / 2)], gnd)[0, 1])
                out += 1j * w * m * id_[b + 1] * ih[a + 1]
    return out


class Wave:
    """Periodic time grid: bits of ui_s, window of `bits` of them, harmonics up to f_max."""

    def __init__(self, ui_s, bits=16, per_ui=64):
        self.ui, self.bits, self.per = ui_s, bits, per_ui
        self.n = bits * per_ui
        self.f = np.fft.rfftfreq(self.n, ui_s / per_ui)
        self.f[0] = self.f[1] * 1e-3
        self.t = np.arange(self.n) * ui_s / per_ui

    def pulse(self, h, rise_s):
        """Answer to one bit of 1 V whose edges take rise_s, starting at t = 0 (middle of its edge)."""
        f = self.f
        x = self.ui * np.sinc(f * self.ui) * np.sinc(f * rise_s) * np.exp(-1j * pi * f * self.ui)
        x = x * np.where(f > .8 * f[-1], np.cos(pi / 2 * (f / f[-1] - .8) / .2), 1)
        return np.fft.irfft(x * h, self.n) / (self.ui / self.per)

    def fold(self, p):
        """[bits, phase]: the answer in each unit interval."""
        return p.reshape(self.bits, self.per)

    def worst(self, p):
        """Largest sum over all patterns of a disturbance, at its worst phase."""
        return float(np.abs(self.fold(p)).sum(axis=0).max())


    def around(self, p, window_s):
        """The same as a curve over the window when the edges of the neighbour stay within +- window_s of the own ones."""
        one = np.abs(self.fold(p)).sum(axis=0)
        k = int(np.ceil(window_s / (self.ui / self.per)))
        if 2 * k + 1 >= self.per:
            return np.full(self.n, one.max())
        return np.tile(np.max([np.roll(one, i) for i in range(-k, k + 1)], axis=0), self.bits)


def eye(wave, p, noise):
    """(t, E): lowest voltage of a one at each time over all patterns, over the whole window. noise: V, a number or a curve."""
    folded = np.abs(wave.fold(p)).sum(axis=0)
    isi = np.tile(folded, wave.bits) - np.abs(p)
    return wave.t, p - isi - noise


def opening(t, e, ac, dc, at):
    """(first time over the ac level, last time over the dc level) of the opening that holds the moment `at` of the strobe, or None.
    Not the highest one: with less noise the top can jump to another hump, and less noise must never cost time."""
    k = int(np.clip(np.searchsorted(t, at), 0, len(t) - 1))
    if e[k] < dc:
        return None
    a = b = k
    while a > 0 and e[a - 1] >= dc:
        a -= 1
    while b < len(e) - 1 and e[b + 1] >= dc:
        b += 1
    first = next((i for i in range(a, b + 1) if e[i] >= ac), None)
    if first is None:
        return None

    def cross(i, j, level):
        return t[i] + (t[j] - t[i]) * (level - e[i]) / (e[j] - e[i])
    return (cross(first - 1, first, ac) if first else t[0]), (cross(b, b + 1, dc) if b + 1 < len(e) else t[b])
