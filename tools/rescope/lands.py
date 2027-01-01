"""Copper of the lands on a pair, for pair_link.py: capacitance and inductance per mm of a land between its neighbours, and where it goes in the line.

Cross section through the row of the part: every land of the same layer within REACH, own net at +1, the other line of the pair at -1, all others at 0 (also those without a
net: more capacitance, not less). GND plane under the nearest dielectric, no mask on the lands. A contact is soldered on the lands of a connector: width TAIL, height HIGH.
Assumed: the plane is whole under the lands unless of() gets an opening, HIGH, the tails of TYPEC1, TYPEC2 and J1. Left out: pours beside the lands, tolerances of copper, prepreg and etching,
and the body of the connector. The lands of U1 belong to its assumed pad and package capacitance."""
from functools import lru_cache
from math import pi

import numpy as np
import shapely as sh
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import spsolve

from rea_hardware import quasitem as qt
from rea_hardware.gates import dc_drop
from rea_hardware.gates.reference import filled_planes

if __package__:
    from . import channel as ch
else:
    import channel as ch

LOOK = 1.5                                                       # mm beyond a land in which its opening must end
REACH, HIGH, END = 1.3, .15, .03                                 # mm; END: the field at each end of a land, about .4 of the prepreg
TAIL = {"HDMI1": .15, "TYPEC1": .25, "TYPEC2": .25, "J1": .2}    # mm. HDMI1 by its drawing, the others assumed


@lru_cache(None)
def charge(rows, h, t, dk, resolution=8, slot=None):
    """C in F/mm of the first conductor at 1 V, and its L in H/mm. rows: ((x from, x to, volt, width of the contact or 0), ...), x from the middle of the first.
    slot: (x from, x to, copper of the plane mm, prepreg or core to the next plane mm, its Dk): the plane is open there and the next one whole."""
    fine, deep, below = h, 0., dk
    boxes = []
    if slot:
        a, b, cu, core, below = slot
        h += cu + core
        deep = cu + core
        boxes = [(-9., a, core, deep, 0.), (b, 9., core, deep, 0.)]
    xm, ym = [min(r[0] for r in rows) - 2., max(r[1] for r in rows) + 2.], [0., h, h + t, h + t + 2.]
    if slot:
        ym += [core, deep]
        boxes = [q for q in boxes if q[1] > xm[0] and q[0] < xm[1]]
    xm0, xm1, planes = *xm, len(boxes)
    for a, b, v, tail in rows:
        boxes.append((a, b, h, h + t, v))
        if tail:
            boxes.append(((a + b - tail) / 2, (a + b + tail) / 2, h + t, h + t + HIGH, v))
            ym.append(h + t + HIGH)
    for a, b, *_ in boxes:
        xm += [max(a, xm0), min(b, xm1)]
    x, y = (qt._axis(m, fine / resolution) for m in (xm, ym))
    X, Y = np.meshgrid(x, y)
    bc, own = np.full(X.shape, np.nan), np.zeros(X.shape, bool)
    bc[0, :] = 0
    for k, (a, b, lo, hi, v) in enumerate(boxes):
        on = (X > a - 1e-9) & (X < b + 1e-9) & (Y > lo - 1e-9) & (Y < hi + 1e-9)
        bc[on] = v
        if k == planes or k == planes + 1 and rows[0][3]:
            own |= on
    dx, dy, ids = np.diff(x)[None, :], np.diff(y)[:, None], np.arange(bc.size).reshape(bc.shape)
    out = []
    for er in (np.where((y[:-1] + y[1:])[:, None] / 2 < h, np.where((y[:-1] + y[1:])[:, None] / 2 < deep, below, dk), 1.) * np.ones((1, len(x) - 1)), np.ones((len(y) - 1, len(x) - 1))):
        across, up = er * dy / dx / 2, er * dx / dy / 2
        g = np.r_[(np.pad(across, ((1, 0), (0, 0))) + np.pad(across, ((0, 1), (0, 0)))).ravel(), (np.pad(up, ((0, 0), (1, 0))) + np.pad(up, ((0, 0), (0, 1)))).ravel()]
        i, j = np.r_[ids[:, :-1].ravel(), ids[:-1, :].ravel()], np.r_[ids[:, 1:].ravel(), ids[1:, :].ravel()]
        lap = coo_matrix((np.r_[g, g, -g, -g], (np.r_[i, j, i, j], np.r_[i, j, j, i])), shape=(bc.size,) * 2).tocsr()
        v = bc.ravel().copy()
        free = np.isnan(v)
        v[free] = spsolve(lap[free][:, free], -(lap @ np.nan_to_num(v))[free])
        out.append(float((lap @ v)[own.ravel()].sum()) * qt.EPS0 * 1e-3)
    return out[0], 1 / (qt.C0 ** 2 * out[1] * 1e6)


def box(p, wide):
    """(along the row from, to, across from, to, is the row along x). wide: {ref: width} in place of the width on the board."""
    a, b, c, d = dc_drop.land_polygon(p).bounds
    row = c - a < d - b
    lo, hi, near, far = (a, c, b, d) if row else (b, d, a, c)
    if p.ref in wide:
        lo, hi = (lo + hi - wide[p.ref]) / 2, (lo + hi + wide[p.ref]) / 2
    return lo, hi, near, far, row


def of(board, p, mate, wide=(), opening=None):
    """(C F/mm, L H/mm, length mm) of land p with the other lands of its part beside it. opening: (x0, y0, x1, y1) in the plane under it.
    Over the opening, less the height of the prepreg at each of its ends, the land sees the next plane; the means of C and L over its length are given."""
    wide = dict(wide)
    lo, hi, near, far, row = box(p, wide)
    mid = (lo + hi) / 2
    layer = board.stack.copper[0] if p.on(board.stack.copper[0]) else board.stack.copper[-1]
    tail = TAIL.get(p.ref, 0.)
    rows = [(round(lo - mid, 4), round(hi - mid, 4), 1., tail)]
    for q in board.pads:
        if q.ref != p.ref or q is p or not q.on(layer):
            continue
        a, b, c, d, along = box(q, wide)
        if along != row:
            x0, y0, x1, y1 = dc_drop.land_polygon(q).bounds
            a, b, c, d = (x0, x1, y0, y1) if row else (y0, y1, x0, x1)
        if c < (near + far) / 2 < d and min(abs(a - mid), abs(b - mid)) < REACH:
            rows.append((round(a - mid, 4), round(b - mid, 4), {p.net: 1., mate: -1.}.get(q.net, 0.), min(tail, b - a)))
    k = 0 if layer == board.stack.copper[0] else -1
    h, dk = board.stack.gaps[k][:2]
    whole = charge(tuple(rows), h, board.stack.cu_t[layer], dk)
    if opening is None:
        return *whole, far - near
    x0, y0, x1, y1 = opening
    a, b, c, d = (x0, x1, y0, y1) if row else (y0, y1, x0, x1)
    share = max(0., min(far, d - h) - max(near, c + h)) / (far - near)
    under, (core, dk2) = board.stack.copper[1 if k == 0 else -2], board.stack.gaps[1 if k == 0 else -2][:2]
    open_ = charge(tuple(rows), h, board.stack.cu_t[layer], dk, 8, (round(a - mid, 3), round(b - mid, 3), board.stack.cu_t[under], core, dk2))
    return *(share * q + (1 - share) * p for p, q in zip(whole, open_)), far - near


def opening_under(land, plane):
    """(x0, y0, x1, y1) of the rectangular opening of the plane under a land, None for a whole plane. A hole of another shape (round a via) counts as
    plane, which gives the land more capacitance than it has."""
    x0, y0, x1, y1 = land.bounds
    area = sh.box(x0 - LOOK, y0 - LOOK, x1 + LOOK, y1 + LOOK)
    if not plane.intersects(land.centroid.buffer(LOOK)):
        raise ValueError("no plane near the land")
    holes = [h for h in sh.get_parts(area.difference(plane)) if h.intersection(land).area > .02 * land.area]
    holes = [h for h in holes if h.area > .93 * sh.box(*h.bounds).area]
    return max(holes, key=lambda h: h.intersection(land).area).bounds if holes else None


def openings(board, root, nets):
    """{"REF.PIN": opening} in the saved fill of the GND plane next to the lands of the nets. Lines that run over an opening are not in it."""
    fills, out = filled_planes(root, "GND"), {}
    for p in board.pads:
        for outer, inner in ((0, 1), (-1, -2)):
            if p.net in nets and p.ref != "U1" and p.on(board.stack.copper[outer]):
                hole = opening_under(dc_drop.land_polygon(p), fills[board.stack.copper[inner]])
                if hole:
                    out[f"{p.ref}.{p.num}"] = hole
    return out


def shunts(board, fields, net, mate, skip, wide=()):
    """[(x, y, farad)] of the lands of a net off the end of the line, less the track inside them."""
    out = []
    for p in board.pads:
        if p.net != net or p.ref == "U1" or f"{p.ref}.{p.num}" in skip:
            continue
        c, _, mm = of(board, p, mate, wide, getattr(fields, "openings", {}).get(f"{p.ref}.{p.num}"))
        land = dc_drop.land_polygon(p)
        track = sum(sh.LineString([t.a, t.b]).intersection(land).length * fields.alone(t.layer, t.w)[0] for t in board.tracks if t.net == net and p.on(t.layer) and t.length)
        out.append((p.x, p.y, max(0., c * (mm + 2 * END) - track)))
    return out


def at_end(chain, board, p, mate, wide=()):
    """Puts land p, the connector end of the line, over its full length in place of the track inside it."""
    c, l, mm = of(board, p, mate, wide, getattr(chain.fields, "openings", {}).get(f"{p.ref}.{p.num}"))
    a, b, x1, y1 = dc_drop.land_polygon(p).bounds
    line, f = chain.line, chain.f
    for k, step in enumerate(line.steps):
        if not p.on(line.layer(k)):
            continue
        s = np.linspace(-.5, .5, 101) * step[2]
        x, y = step[3] + s * step[5], step[4] + s * step[6]
        inside = float(np.mean((x > a) & (x < x1) & (y > b) & (y < y1)))
        if inside:
            i = chain.at[k]
            chain.parts[i] = (*chain.parts[i][:3], chain.parts[i][3] * (1 - inside) + 1e-9)
    lo, hi, *_ = box(p, dict(wide))
    r = 2 * np.sqrt(pi * f * 4e-7 * pi * ch.RHO * 1e-3) / (2 * (hi - lo)) * 1.3
    chain.parts.append(("line", r + 2j * pi * f * l, 2j * pi * f * c * (1 - 1j * ch.DF), mm))
