"""Dimensioned overlay of every footprint on a board: our lands over the maker's land, drawn from numbers.

    python3 tools/land_overlays.py BOARD.kicad_pcb [-o rea/reviews/02.03]

Needs KiCad's pcbnew. Our lands come from the board file, the makers' from tools/land_makers.py. Ours are moved and turned (never mirrored) onto the maker's, pin by pin name,
so a wrong number, view or pitch shows as a difference. Writes one SVG per footprint, index.md and measured.json, and prints what changed since the measured.json that was there.
Exit 1: a footprint without an entry, a pin that does not match, or a difference over the accepted limit.
"""
import argparse
import hashlib
import json
import math
import re
import sys
from html import escape
from pathlib import Path

import pcbnew

sys.path.insert(0, str(Path(__file__).resolve().parent))
from land_makers import BALL_LEAST, JOINTS, LEAST, MAKERS, PINS  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SAME = .05  # mm on one edge: about what etching and the makers' own +/-0.05 leave open
PLACE = .05  # mm each way. ASSUMED: JLCPCB publishes no placement error. KiCad's IPC generator takes 0.05 as well
ETCH = .10, .025  # a land edge moves in by 10 % of the narrow side, 0.025 at most. ASSUMED for lands: JLCPCB publishes +/-20 % for a track's width only (jlcpcb.com/capabilities/pcb-capabilities)
SLACK = .005  # a miss of IPC's goal by less is not reported
HOLE = .08  # a plated hole ends up to 0.08 smaller, same page
KIND = {"maker": "maker's land", "ipc": "IPC-7351 method, no land from the maker", "library": "library land, no land from the maker", "package": "package outline, no land from the maker", "none": "no part"}


def natural(s):
    return [int(x) if x.isdigit() else x for x in re.findall(r"\d+|\D+", s)]


def spans(refs):
    out = []
    for r in sorted(refs, key=natural):
        m = re.match(r"(.*?)(\d+)$", r)
        p, n = (m[1], int(m[2])) if m else (r, None)
        if out and out[-1][0] == p and n is not None and out[-1][2] == n - 1:
            out[-1][2] = n
        else:
            out.append([p, n, n])
    return " ".join(p if a is None else f"{p}{a}" if a == b else f"{p}{a}-{b}" for p, a, b in out)


def polygon(pad, layer):
    s = pcbnew.SHAPE_POLY_SET()
    pad.TransformShapeToPolygon(s, layer, 0, 50, pcbnew.ERROR_INSIDE)
    if not s.OutlineCount():
        return []
    o = s.Outline(0)
    return [(o.CPoint(i).x, o.CPoint(i).y) for i in range(o.PointCount())]


def area(p):
    return abs(sum(p[i - 1][0] * p[i][1] - p[i][0] * p[i - 1][1] for i in range(len(p)))) / 2


def box(points):
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def frame(f):
    """Board point (nm) to the part's own frame, seen from the part's top side, mm."""
    a, o, s = math.radians(f.GetOrientationDegrees()), f.GetPosition(), -1 if f.IsFlipped() else 1
    return lambda p: (s * ((p[0] - o.x) * math.cos(a) - (p[1] - o.y) * math.sin(a)) / 1e6, ((p[0] - o.x) * math.sin(a) + (p[1] - o.y) * math.cos(a)) / 1e6)


def read(f):
    """Lands of one footprint and a hash that does not depend on place, side or rotation."""
    side = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu
    mask, paste = (pcbnew.B_Mask, pcbnew.B_Paste) if f.IsFlipped() else (pcbnew.F_Mask, pcbnew.F_Paste)
    to, sign, base = frame(f), -1 if f.IsFlipped() else 1, f.GetOrientationDegrees()
    pads, shape = [], []
    for p in f.Pads():
        drill, rel = p.GetDrillSize(), p.GetFPRelativePosition()
        turn = (p.GetOrientationDegrees() - base) * sign
        npth = p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
        poly = [to(q) for q in polygon(p, side if p.IsOnLayer(side) else p.GetPrincipalLayer())]
        margin = p.GetSolderPasteMargin(paste) if p.IsOnLayer(paste) else None
        e = dict(name=p.GetNumber(), poly=poly, copper=p.IsOnLayer(side) and not npth, npth=npth, at=to((p.GetPosition().x, p.GetPosition().y)),
                 mask=p.GetSolderMaskExpansion(mask) / 1e6 if p.IsOnLayer(mask) else None)
        if margin is not None:
            b = box(poly)
            e["paste"] = max(0, b[2] - b[0] + 2 * margin.x / 1e6) * max(0, b[3] - b[1] + 2 * margin.y / 1e6) / ((b[2] - b[0]) * (b[3] - b[1])) * area(poly)
        if drill.x:
            q = turn % 180 > 45 and turn % 180 < 135
            e["hole"] = (drill.y, drill.x) if q else (drill.x, drill.y)
            e["hole"] = tuple(v / 1e6 for v in e["hole"])
        pads.append(e)
        size = [round(v / 1e3) for v in (p.GetSize().x, p.GetSize().y, drill.x, drill.y)]
        shape.append((p.GetNumber(), round(sign * rel.x / 1e3), round(rel.y / 1e3), round(turn) % 180, size, int(p.GetShape()), round(area(poly), 3),
                      None if e["mask"] is None else round(e["mask"], 3), None if margin is None else [round(margin.x / 1e3), round(margin.y / 1e3)]))

    def turned(k):
        out = []
        for n, x, y, t, *rest in shape:
            for _ in range(k):
                x, y = -y, x
            out.append([n, x, y, (t + 90 * k) % 180, *rest])
        return json.dumps(sorted(out, key=str))
    return pads, hashlib.sha256(min(turned(k) for k in range(4)).encode()).hexdigest()[:16]


def rects(p):
    """Rectangles of a maker's pad."""
    if isinstance(p[1], list):
        return p[1]
    _, x, y, w, h = p[:5]
    return [(x - w / 2, y - h / 2, x + w / 2, y + h / 2)]


def edges(p):
    r = rects(p)
    return box([(a, b) for a, b, _, _ in r] + [(c, d) for _, _, c, d in r])


def turn(p, k):
    for _ in range(k):
        p = -p[1], p[0]
    return p


def fit(pairs):
    """Rotation and shift that bring our boxes onto the maker's with the smallest largest edge error. pairs = (points, box)."""
    best = None
    for k in range(4):
        moved = [(box([turn(q, k) for q in pts]), m) for pts, m in pairs]
        t = []
        for i in (0, 1):
            d = [(m[i] + m[i + 2] - b[i] - b[i + 2]) / 2 for b, m in moved]
            t.append((min(d) + max(d)) / 2)
        worst = max(abs(b[i] + t[i % 2] - m[i]) for b, m in moved for i in range(4))
        if best is None or worst < best[0] - 1e-6:
            best = worst, k, t
    return best


def compare(pads, m):
    """Dict with the transform, the largest edge differences and faults."""
    faults, named = [], {}
    for p in pads:
        if p["name"] and p["copper"]:
            if p["name"] in named:
                faults.append(f"pad {p['name']} twice")
            named[p["name"]] = p
    theirs = {p[0]: p for p in m.get("pads") or m.get("term") or []}
    if m.get("subset"):
        if len(named) != m["subset"]:
            faults.append(f"{len(named)} pads, the maker has {m['subset']}")
        theirs = {n: p for n, p in theirs.items() if n in named}
    holes = [p for p in pads if p.get("hole")]
    if theirs:
        if set(theirs) != set(named):
            faults.append("pins differ: " + " ".join(sorted(set(theirs) ^ set(named), key=natural)))
        both = [n for n in theirs if n in named]
        pairs = [(named[n]["poly"], edges(theirs[n])) for n in both]
    else:
        both, pairs = [], []
        want = {h[0]: h for h in m["holes"]}
        if set(want) != {p["name"] for p in holes}:
            faults.append("holes differ")
        for p in holes:
            if p["name"] in want:
                _, x, y, w, h = want[p["name"]]
                a, b = p["hole"]
                pairs.append(([(p["at"][0] - a / 2, p["at"][1] - b / 2), (p["at"][0] + a / 2, p["at"][1] + b / 2)], (x - w / 2, y - h / 2, x + w / 2, y + h / 2)))
    if not pairs:
        return dict(faults=faults + ["nothing to compare"], rot=0, shift=(0, 0), worst=None)
    worst, k, t = fit(pairs)
    move = lambda p: (turn(p, k)[0] + t[0], turn(p, k)[1] + t[1])  # noqa: E731
    out = dict(rot=k * 90, shift=t, move=move, worst=worst, faults=faults, named=named, theirs=theirs)
    if m.get("abc"):
        a, b = (box([move(q) for q in named[n]["poly"]]) for n in "12")
        ours = b[0] - a[2], a[2] - a[0], a[3] - a[1]
        out["abc"] = [(n, v, lo, hi) for n, v, (lo, hi) in zip(("gap", "length", "width"), ours, m["abc"])]
    in_range = out["in_range"] = bool(m.get("abc")) and all(lo - .005 <= v <= hi + .005 for _, v, lo, hi in out["abc"])
    if m["kind"] == "package":  # terminals: how far our land goes past them
        reach = []
        for n in both:
            b, e = box([move(q) for q in named[n]["poly"]]), edges(theirs[n])
            reach.append(min(e[0] - b[0], e[1] - b[1], b[2] - e[2], b[3] - e[3]))
        out["reach"] = min(reach)
        if out["reach"] < -SAME / 2:
            faults.append(f"terminal {-out['reach']:.3f} beyond the land")
    elif not in_range and worst > max(SAME, m.get("limit", 0)) + .001:
        faults.append(f"edge differs by {worst:.3f}, accepted {max(SAME, m.get('limit', 0)):.3f}")
    gaps = []
    if m.get("holes") and theirs:
        left = [(move(p["at"]), p["hole"] if k % 2 == 0 else p["hole"][::-1], p["name"]) for p in holes]
        for n, x, y, w, h in m["holes"]:
            same = [q for q in left if q[2] == n]
            if not same:
                faults.append(f"hole {n or 'of a post'} missing")
                continue
            q = min(same, key=lambda q: math.hypot(q[0][0] - x, q[0][1] - y))
            gaps.append((math.hypot(q[0][0] - x, q[0][1] - y), q[1][0] - w, q[1][1] - h))
        if gaps:
            out["holes"] = max(g[0] for g in gaps), min(min(g[1:]) for g in gaps), max(max(g[1:]) for g in gaps)
            if out["holes"][0] > .1 or out["holes"][1] < -.02:
                faults.append(f"holes: {out['holes'][0]:.3f} off place, {out['holes'][1]:+.3f} in size")
    return out


def keep_out(board, f, m, r):
    """Copper of others in areas the maker wants free."""
    a, o, s = math.radians(f.GetOrientationDegrees()), f.GetPosition(), -1 if f.IsFlipped() else 1
    layer = pcbnew.B_Cu if f.IsFlipped() else pcbnew.F_Cu
    found = {}
    for x0, y0, x1, y1 in m["keep"]:
        zone = pcbnew.SHAPE_POLY_SET()
        zone.NewOutline()
        for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            q = turn((q[0] - r["shift"][0], q[1] - r["shift"][1]), (4 - r["rot"] // 90) % 4)
            x, y = s * q[0], q[1]
            zone.Append(pcbnew.VECTOR2I(int(o.x + 1e6 * (x * math.cos(a) + y * math.sin(a))), int(o.y + 1e6 * (y * math.cos(a) - x * math.sin(a)))))
        items = [(("via" if t.Type() == pcbnew.PCB_VIA_T else "track"), t) for t in board.GetTracks() if t.IsOnLayer(layer)]
        items += [(f"pad {g.GetReference()}.{p.GetNumber()}", p) for g in board.GetFootprints() if g.GetReference() != f.GetReference() for p in g.Pads() if p.IsOnLayer(layer)]
        items += [("zone", z) for z in board.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(layer)]
        for kind, i in items:
            if kind == "zone":
                c = pcbnew.SHAPE_POLY_SET(i.GetFilledPolysList(layer))
            else:
                c = pcbnew.SHAPE_POLY_SET()
                i.TransformShapeToPolygon(c, layer, 0, 50, pcbnew.ERROR_INSIDE)
            c.BooleanIntersection(zone)
            if c.Area() > 1e8:
                k = kind, i.GetNetname().split("/")[-1]
                found[k] = found.get(k, 0) + c.Area() / 1e12
    return [f"{k} {n}, {v:.2f} mm2" for (k, n), v in sorted(found.items())]


def cut(poly, axis, at):
    """Least and largest place along the axis where the line across = at crosses the land."""
    hits = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        u, v = a[1 - axis] - at, b[1 - axis] - at
        if u * v < 0 or (u == 0) != (v == 0):
            hits.append(a[axis] + (b[axis] - a[axis]) * u / (u - v))
    return (min(hits), max(hits)) if hits else None


def stack(name, pads, m, r):
    """Least toe, heel, side and overlap over all terminals. "worst" adds every tolerance, "ipc" adds them as IPC-7351 does (root of squares)."""
    spec, out = JOINTS.get(name), dict(text=[], below=[], faults=[], src=[])
    if name in PINS and r.get("move"):
        pins, src = PINS[name]
        gaps = []
        for n, w, h in pins:
            for p in pads:
                if p.get("hole") and p["name"] == n:
                    a, b = p["hole"] if r["rot"] % 180 == 0 else p["hole"][::-1]
                    gaps.append(min(a - w, b - h) - HOLE)
        out["hole"] = min(gaps)
        out["src"].append(src)
        if out["hole"] <= 0:
            out["faults"].append(f"pin does not pass the smallest hole ({out['hole']:+.3f})")
    if not spec or not r.get("named"):
        return out
    if isinstance(spec, dict):
        low, nominal, high = spec["ball"]
        land = min(b[2] - b[0] for b in (box(p["poly"]) for p in r["named"].values()))
        e = min(land * ETCH[0], ETCH[1])
        out.update(ball=(land / nominal, (land - 2 * e) / high, (land + 2 * e) / low), rule="IPC-7352 3-11, collapsing ball")
        out["src"].append(spec["src"])
        if land / nominal < BALL_LEAST - .001:
            out["below"].append(f"land {land:.3f}, least {BALL_LEAST * nominal:.3f}")
        return out
    least = dict(worst=[None] * 3, ipc=[None] * 3, lap=None)

    def keep(kind, i, v, n):
        if v is not None and (least[kind][i] is None or v < least[kind][i][0] - 1e-9):
            least[kind][i] = v, n
    rules = []
    for g in spec:
        ax, pos = g["axis"], g.get("pos", 0)
        goal = LEAST.get(g["rule"])
        rules.append(goal[0] if goal else None)
        out["src"].append(g["src"])
        for n in g["pads"]:
            if n not in r["named"]:
                continue
            poly = [r["move"](q) for q in r["named"][n]["poly"]]
            e0 = edges(r["theirs"][n])
            mid = (e0[0] + e0[2]) / 2, (e0[1] + e0[3]) / 2
            across = g.get("at", {}).get(n, mid[1 - ax])
            way = g.get("out") or (1 if mid[ax] > 0 else -1)
            along = cut(poly, ax, across + 1e-7)
            if along is None:
                out["faults"].append(f"pad {n} is not under its terminal")
                continue
            outer, inner = max(way * along[0], way * along[1]), min(way * along[0], way * along[1])
            b = box(poly)
            e = min(ETCH[0] * min(b[2] - b[0], b[3] - b[1]), ETCH[1])
            slip = PLACE + pos
            fixed = (2 * e) ** 2 + (2 * PLACE) ** 2 + (2 * pos) ** 2
            two = [None] * 3
            lap = None
            if g["span"]:
                lo, hi = g["span"]
                both = (2 if n in ("5", "6") and g["length"] is None and not g.get("out") else 1)  # a bar runs from end to end: both ends count
                reach = min(outer, -inner) if both == 2 else outer
                keep("worst", 0, reach - e - slip - hi / 2, n)
                two[0] = (2 * reach - lo - math.sqrt((hi - lo) ** 2 + fixed)) / 2
                if g["length"]:
                    a, z = g["length"]
                    keep("worst", 1, lo / 2 - z - inner - e - slip, n)
                    tol = math.sqrt((hi - lo) ** 2 + 2 * (z - a) ** 2)
                    two[1] = ((lo + hi) / 2 - a - z + tol / 2 - 2 * inner - math.sqrt(tol ** 2 + fixed)) / 2
                    lap = min(min(o + d, outer - e) - max(o - t + d, inner + e) for o in (lo / 2, hi / 2) for t in (a, z) for d in (-slip, slip))
                    if least["lap"] is None or lap < least["lap"][0]:
                        least["lap"] = lap, n
                    if lap <= 0:
                        out["faults"].append(f"terminal {n} can miss its land")
                where = way * (lo + hi) / 4 - way * (sum(g["length"]) / 4 if g["length"] else .05)
            else:
                where = mid[ax]
            wide = cut(poly, 1 - ax, where)
            if wide is None:
                wide = cut(poly, 1 - ax, mid[ax] + 1e-7)
            near = min(across - wide[0], wide[1] - across)
            keep("worst", 2, near - e - slip - g["width"][1] / 2, n)
            two[2] = (2 * near - g["width"][0] - math.sqrt((g["width"][1] - g["width"][0]) ** 2 + fixed)) / 2
            for i in range(3):
                keep("ipc", i, two[i], n)
    goal = LEAST.get(spec[0]["rule"])  # one rule per footprint
    if goal:
        for i, word in enumerate(("toe", "heel", "side")):
            v = least["ipc"][i]
            if v and v[0] < goal[i + 1] - SLACK:
                out["below"].append(f"{word} {v[0]:+.3f} (pad {v[1]}), least {goal[i + 1]:+.2f}")
    out.update(least, rule="; ".join(sorted({x for x in rules if x})))
    return out


def own_land(m, r):
    return m["kind"] == "maker" and r["worst"] is not None and (r["worst"] <= SAME + .001 or r["in_range"])


def stack_text(k, own=False):
    """Verdict and numbers of the stack: (toe, heel, side, overlap, verdict)."""
    if k.get("ball"):
        a, b, c = k["ball"]
        cells = [f"land is {100 * a:.0f} % of the ball", f"{100 * b:.0f} to {100 * c:.0f} % over all tolerances", "-", "-"]
    elif k.get("worst"):
        f = lambda i: "not given" if k["worst"][i] is None else f"{k['worst'][i][0]:+.3f} / {k['ipc'][i][0]:+.3f}"  # noqa: E731
        cells = [f(0), f(1), f(2), "not given" if k["lap"] is None else f"{k['lap'][0]:.3f}"]
    else:
        cells = ["-"] * 4
    hole = [f"{k['hole']:+.3f}"] if "hole" in k else ["-"]
    if k["faults"]:
        verdict = "FAULT: " + "; ".join(k["faults"])
    elif k["below"]:
        verdict = "BELOW IPC least" + (", with the maker's own land: " if own else ": ") + "; ".join(k["below"])
    elif k.get("rule"):
        verdict = "at or above IPC least"
    elif k.get("worst") or "hole" in k:
        verdict = "no published least"
    else:
        verdict = "no part"
    return cells + hole, verdict


def draw(title, sub, pads, m, r, text):
    """The SVG."""
    move = r.get("move", lambda p: p)
    ours = [dict(p, poly=[move(q) for q in p["poly"]], at=move(p["at"])) for p in pads]
    lands = [p for p in ours if p["copper"]]
    theirs, term = r.get("theirs", {}), [p for p in m.get("term", []) if not m.get("subset") or p[0] in r["named"]]
    body = None
    if m.get("body"):
        w, h = m["body"]
        body = -w / 2, -h / 2, w / 2, h / 2
    elif m.get("body_ours"):
        a = m["body_ours"]
        body = box([move(a[:2]), move(a[2:])])
    corners = [q for p in ours for q in p["poly"]] + [q for p in theirs.values() for q in (edges(p)[:2], edges(p)[2:])]
    x0, y0, x1, y1 = box(corners + ([body[:2], body[2:]] if body else []))
    s = min(500 / (x1 - x0), 420 / (y1 - y0))
    ox, oy = 340 - s * (x0 + x1) / 2, 330 - s * (y0 + y1) / 2
    X, Y = (lambda v: round(ox + s * v, 2)), (lambda v: round(oy + s * v, 2))
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1130 640" font-family="DejaVu Sans, Arial, sans-serif" font-size="12">', '<rect width="1130" height="640" fill="#fff"/>',
         f'<text x="16" y="26" font-size="17" font-weight="bold">{escape(title)}</text>', f'<text x="16" y="46" fill="#444">{escape(sub)}</text>']

    def rect(b, style):
        o.append(f'<rect x="{X(b[0])}" y="{Y(b[1])}" width="{round(s * (b[2] - b[0]), 2)}" height="{round(s * (b[3] - b[1]), 2)}" {style}/>')
    for k in m.get("keep", []):
        rect(k, 'fill="#f5c542" fill-opacity=".25" stroke="#b8860b" stroke-dasharray="2 3"')
    if body:
        rect(body, 'fill="none" stroke="#000" stroke-width="1.2"')
    for p in lands:
        o.append(f'<polygon points="{" ".join(f"{X(a)},{Y(b)}" for a, b in p["poly"])}" fill="#d62728" fill-opacity=".38"/>')
    for p in term:
        for b in rects(p):
            if p[-1] == "o":
                o.append(f'<circle cx="{X(p[1])}" cy="{Y(p[2])}" r="{round(s * p[3] / 2, 2)}" fill="none" stroke="#666" stroke-dasharray="3 2"/>')
            else:
                rect(b, 'fill="none" stroke="#666" stroke-dasharray="3 2"')
    if m["kind"] != "package":
        for p in theirs.values():
            if p[-1] == "o":
                o.append(f'<circle cx="{X(p[1])}" cy="{Y(p[2])}" r="{round(s * p[3] / 2, 2)}" fill="none" stroke="#1f4fd6" stroke-width="1.3"/>')
            elif len(rects(p)) == 2:  # L: both rectangles share a corner region, outline of the union
                pts = union(*rects(p))
                o.append(f'<polygon points="{" ".join(f"{X(a)},{Y(b)}" for a, b in pts)}" fill="none" stroke="#1f4fd6" stroke-width="1.3"/>')
            else:
                rect(rects(p)[0], 'fill="none" stroke="#1f4fd6" stroke-width="1.3"')

    def slot(c, w, h, style):
        q = min(w, h) / 2 * s
        o.append(f'<rect x="{X(c[0] - w / 2)}" y="{Y(c[1] - h / 2)}" width="{round(s * w, 2)}" height="{round(s * h, 2)}" rx="{round(q, 2)}" {style}/>')
    for p in ours:
        if p.get("hole"):
            slot(p["at"], *(p["hole"] if r.get("rot", 0) % 180 == 0 else p["hole"][::-1]), 'fill="#fff" stroke="#d62728"')
    for _, x, y, w, h in m.get("holes", []):
        slot((x, y), w, h, 'fill="none" stroke="#1f4fd6" stroke-width="1.3"')
    first = m.get("first", "1")
    for p in lands:
        b = box(p["poly"])
        if p["name"] == first:
            cx, cy = X((b[0] + b[2]) / 2), Y((b[1] + b[3]) / 2)
            o.append(f'<circle cx="{cx}" cy="{cy}" r="9" fill="none" stroke="#0a7d28" stroke-width="2.5"/>')
        if len(lands) <= 48 and p["name"]:
            size = max(6, min(12, s * min(b[2] - b[0], (b[3] - b[1])) * .8, s * (b[2] - b[0]) * 1.6 / len(p["name"])))
            o.append(f'<text x="{X((b[0] + b[2]) / 2)}" y="{round(Y((b[1] + b[3]) / 2) + size * .35, 2)}" font-size="{round(size, 1)}" text-anchor="middle">{escape(p["name"])}</text>')

    # dimension lines: centre to centre above and left, over all lands below and right
    def span(items, i):
        c = [(b[i] + b[i + 2]) / 2 for b in items]
        return min(c), max(c), min(b[i] for b in items), max(b[i + 2] for b in items)
    mine = [box(p["poly"]) for p in lands] or [box(p["poly"]) for p in ours]
    other = [edges(p) for p in theirs.values()] if m["kind"] != "package" else []
    if not other and m.get("holes"):
        other = [(x - w / 2, y - h / 2, x + w / 2, y + h / 2) for _, x, y, w, h in m["holes"]]
        mine = [(p["at"][0] - p["hole"][0] / 2, p["at"][1] - p["hole"][1] / 2, p["at"][0] + p["hole"][0] / 2, p["at"][1] + p["hole"][1] / 2) for p in ours if p.get("hole")]
    name = {"maker": "maker", "ipc": "IPC", "library": "library"}.get(m["kind"], "")
    left, top, right, bottom = X(x0), Y(y0), X(x1), Y(y1)
    for i, at, a, b in ((0, top - 24, 0, 1), (0, bottom + 24, 2, 3), (1, left - 24, 0, 1), (1, right + 24, 2, 3)):
        u = span(mine, i)
        if u[b] - u[a] < .01:
            continue
        label = f"{u[b] - u[a]:.3f}"
        if other:
            v = span(other, i)
            label += f" ({name} {v[b] - v[a]:.3f})"
        label += " centres" if a == 0 else " over all"
        if i == 0:
            o.append(f'<path d="M{X(u[a])} {at}H{X(u[b])}M{X(u[a])} {at - 5}v10M{X(u[b])} {at - 5}v10" stroke="#333" fill="none"/>')
            o.append(f'<text x="{round((X(u[a]) + X(u[b])) / 2, 1)}" y="{round(at - 6 if a == 0 else at + 16, 1)}" text-anchor="middle">{label}</text>')
        else:
            x, y = round(at - 6 if a == 0 else at + 15, 1), round((Y(u[a]) + Y(u[b])) / 2, 1)
            o.append(f'<path d="M{at} {Y(u[a])}V{Y(u[b])}M{at - 5} {Y(u[a])}h10M{at - 5} {Y(u[b])}h10" stroke="#333" fill="none"/>')
            o.append(f'<text x="{x}" y="{y}" text-anchor="middle" transform="rotate(-90 {x} {y})">{label}</text>')
    y = 78
    legend = [('fill="#d62728" fill-opacity=".38"', "our copper (board file)")]
    if m["kind"] in ("maker", "ipc", "library"):
        legend.append(('fill="none" stroke="#1f4fd6" stroke-width="1.3"', KIND[m["kind"]] if theirs else "maker's holes"))
    if term:
        legend.append(('fill="none" stroke="#666" stroke-dasharray="3 2"', "terminal or ball of the part"))
    if body:
        legend.append(('fill="none" stroke="#000"', ("box the body can take, " if m.get("body_ours") else "body ") + f"{body[2] - body[0]:.2f} x {body[3] - body[1]:.2f}" + (" (rea/assembly-bodies.json)" if m.get("body_ours") else "")))
    if m.get("keep"):
        legend.append(('fill="#f5c542" fill-opacity=".25" stroke="#b8860b" stroke-dasharray="2 3"', "no conductive traces (maker)"))
    if any(p["name"] == first for p in lands):
        legend.append(('fill="none" stroke="#0a7d28" stroke-width="2.5" rx="7"', f"pin {first}"))
    for style, label in legend:
        o.append(f'<rect x="680" y="{y - 11}" width="22" height="14" {style}/>')
        for n, line in enumerate(wrap(label, 48)):
            o.append(f'<text x="710" y="{y + 15 * n}">{escape(line)}</text>')
        y += 20 + 15 * n
    y += 8
    for line in text:
        bold = line.startswith("*")
        for n, part in enumerate(wrap(line.lstrip("*"), 54)):
            o.append(f'<text x="680" y="{y}"{" font-weight=" + chr(34) + "bold" + chr(34) if bold else ""}>{escape(part)}</text>')
            y += 16
        y += 3
    o.append("</svg>")
    return "\n".join(o) + "\n"


def union(a, b):
    """Outline of two rectangles that form an L (b is the longer leg, a shares one end of it)."""
    pts = {(x, y) for r in (a, b) for x in (r[0], r[2]) for y in (r[1], r[3])}
    x = sorted({p[0] for p in pts}), sorted({p[1] for p in pts})
    inside = lambda px, py: any(r[0] < px < r[2] and r[1] < py < r[3] for r in (a, b))  # noqa: E731
    lines = {}
    xs, ys = x
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            if inside((xs[i] + xs[i + 1]) / 2, (ys[j] + ys[j + 1]) / 2):
                c = [(xs[i], ys[j]), (xs[i + 1], ys[j]), (xs[i + 1], ys[j + 1]), (xs[i], ys[j + 1])]
                for u, v in zip(c, c[1:] + c[:1]):
                    if (v, u) in lines:
                        del lines[v, u]
                    else:
                        lines[u, v] = 1
    follow = dict(lines.keys())
    out = [next(iter(follow))]
    while follow[out[-1]] != out[0]:
        out.append(follow[out[-1]])
    return out


def wrap(s, n):
    out = [""]
    for w in s.split():
        if out[-1] and len(out[-1]) + len(w) + 1 > n:
            out.append(w)
        else:
            out[-1] = (out[-1] + " " + w).strip()
    return out


def size(p):
    b = box(p["poly"])
    return f"{b[2] - b[0]:.3f} x {b[3] - b[1]:.3f}"


def report(pads, m, r, k):
    """Lines beside the drawing and the short text for the index."""
    t = [f"*Source: {m['src']}"]
    if m.get("ipc"):
        t.append(f"Blue land: {m['ipc']}")
    if m["kind"] == "none":
        return t + ["Not compared"], "", "no part"
    if r["worst"] is None:
        return t + ["*FAULT: " + "; ".join(r["faults"])], "", "FAULT: " + "; ".join(r["faults"])
    named, theirs, short = r["named"], r["theirs"], []
    first = m.get("first", "1")
    if first in theirs and first in named:
        e = edges(theirs[first])
        b = box([r["move"](q) for q in named[first]["poly"]])
        t.append(f"Pad {first}: ours {b[2] - b[0]:.3f} x {b[3] - b[1]:.3f}, " + ("terminal" if m["kind"] == "package" else "theirs") + f" {e[2] - e[0]:.3f} x {e[3] - e[1]:.3f}")
    if m["kind"] == "package":
        short.append(f"land reaches {r['reach']:+.3f} past the terminal at its nearest edge")
    elif r["in_range"]:
        short.append("gap, length and width in the maker's range")
    else:
        short.append(f"largest edge difference {r['worst']:.3f}")
        centre = []
        for n, p in theirs.items():
            if n in named:
                b, e = box([r["move"](q) for q in named[n]["poly"]]), edges(p)
                centre.append(math.hypot((b[0] + b[2] - e[0] - e[2]) / 2, (b[1] + b[3] - e[1] - e[3]) / 2))
        if centre:
            short.append(f"centres within {max(centre):.3f}")
    if r.get("holes"):
        h = r["holes"]
        short.append(f"holes within {h[0]:.3f}, size {h[1]:+.3f} to {h[2]:+.3f}")
    for n, v, lo, hi in r.get("abc", []):
        t.append(f"{n}: ours {v:.3f}, maker {lo:.2f} to {hi:.2f}" + ("" if lo - .005 <= v <= hi + .005 else ", outside"))
    t.append("*" + "; ".join(short) + " mm")
    mk = sorted({round(p["mask"], 3) for p in pads if p["copper"] and p["mask"] is not None})
    if mk:
        t.append("Mask opening past the land: " + ", ".join(f"{v:+.3f}" for v in mk))
    share = {}
    apertures = [p for p in pads if not p["copper"] and not p["npth"] and "paste" in p]
    for p in pads:
        if p["copper"] and "hole" not in p:
            b, a = box(p["poly"]), p.get("paste", 0)
            a += sum(q["paste"] for q in apertures if b[0] < q["at"][0] < b[2] and b[1] < q["at"][1] < b[3])
            share.setdefault(round(100 * a / area(p["poly"])), []).append(p["name"])
    if share:
        t.append("Paste, share of the land: " + ", ".join(f"{k} % ({len(v)} pads)" if len(v) > 3 else f"{k} % (pad {' '.join(v)})" for k, v in sorted(share.items())))
    rings = [(min(b[2] - b[0] - p["hole"][0], b[3] - b[1] - p["hole"][1]) / 2, p["name"]) for p in pads if p["copper"] and p.get("hole") for b in [box(p["poly"])]]
    if rings:
        t.append(f"Smallest annular ring {min(rings)[0]:.3f} (pad {min(rings)[1]})")
    if m.get("tol"):
        t.append("Maker's tolerance: " + m["tol"])
    cells, against = stack_text(k, r and own_land(m, r))
    if k.get("ball"):
        t.append(f"Stack: {cells[0]}, {cells[1]}")
    elif k.get("worst"):
        t.append(f"Stack, all tolerances added / as IPC adds them: toe {cells[0]}, heel {cells[1]}, side {cells[2]}")
    if "hole" in k:
        t.append(f"Least play of a pin in its hole {cells[4]}")
    t.append(f"Stack against IPC: {against}")
    if m.get("note"):
        t.append("Note: " + m["note"])
    if r.get("keep"):
        t.append("Copper in the hatched areas: " + "; ".join(r["keep"]))
    if r["faults"]:
        verdict = "FAULT: " + "; ".join(r["faults"])
    elif r["worst"] <= SAME + .001 or r["in_range"] or m["kind"] == "package":  # own_land() asks the same of a maker's land
        verdict = "fits"
    else:
        verdict = "accepted, see note"
    if m.get("unproven") and not r["faults"]:
        verdict = m["unproven"]
    t.append("*Result: " + verdict)
    return t, "; ".join(short), verdict


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("board", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=ROOT / "rea/reviews/02.03")
    a = ap.parse_args()
    board = pcbnew.LoadBoard(str(a.board))
    digest = hashlib.sha256(a.board.read_bytes()).hexdigest()
    groups = {}
    for f in sorted(board.GetFootprints(), key=lambda f: natural(f.GetReference())):
        pads, key = read(f)
        name = f.GetFPIDAsString().split(":")[-1]
        g = groups.setdefault(name, {}).setdefault(key, dict(refs=[], codes=set(), pads=pads, part=f))
        g["refs"].append(f.GetReference())
        if f.HasField("LCSC") and f.GetFieldText("LCSC"):
            g["codes"].add(f.GetFieldText("LCSC"))
    a.out.mkdir(parents=True, exist_ok=True)
    state = a.out / "measured.json"
    old = json.loads(state.read_text())["footprints"] if state.exists() else None
    new, rows, stacks, bad, below = {}, [], [], 0, 0
    for name, variants in groups.items():
        for i, (key, g) in enumerate(sorted(variants.items(), key=lambda v: natural(v[1]["refs"][0]))):
            label = name + (f"_{'abcdefgh'[i]}" if len(variants) > 1 else "")
            m = MAKERS.get(name, dict(kind="none", src="NO ENTRY in tools/land_makers.py"))
            r = compare(g["pads"], m) if m["kind"] != "none" else {}
            if m.get("keep") and r.get("move"):
                r["keep"] = keep_out(board, g["part"], m, r) or ["none"]
            k = stack(name, g["pads"], m, r) if r else dict(faults=[], below=[], src=[])
            text, short, verdict = report(g["pads"], m, r, k)
            cells, against = stack_text(k, r and own_land(m, r))
            if k["faults"] and not verdict.startswith("FAULT"):
                verdict = "FAULT: " + "; ".join(k["faults"])
            below += bool(k["below"])
            if m["kind"] != "none":
                stacks.append((natural(g["refs"][0]), f"| {spans(g['refs'])} | {' | '.join(cells)} | {k.get('rule') or '-'} | {against} | {'; '.join(dict.fromkeys(k['src']))} |"))
            if name not in MAKERS:
                verdict = "FAULT: no entry in tools/land_makers.py"
            bad += verdict.startswith("FAULT")
            refs, codes = spans(g["refs"]), " ".join(sorted(g["codes"], key=natural))
            sub = f"{refs if len(refs) < 100 else refs[:100].rsplit(' ', 1)[0] + ' ...'}   {len(g['refs'])} on the board"
            file = re.sub(r"[^\w.-]", "_", label) + ".svg"
            (a.out / file).write_text(draw(label, sub, g["pads"], m, r, text))
            new[label] = dict(geometry=key, refs=refs, codes=codes, file=file, difference=None if not r or r["worst"] is None else round(r["worst"], 3), verdict=verdict, stack=" / ".join(cells) + ": " + against)
            rows.append((natural(g["refs"][0]), f"| {refs} | {codes or '-'} | [{label}]({file}) | {KIND[m['kind']]} | {m['src']} | {short or '-'} | {verdict} |", r.get("keep")))
    for f in a.out.glob("*.svg"):
        if f.name not in {v["file"] for v in new.values()}:
            f.unlink()
    state.write_text(json.dumps(dict(board=a.board.name, sha256=digest, footprints=dict(sorted(new.items()))), indent=1) + "\n")
    rows.sort(key=lambda r: [str(x).zfill(6) for x in r[0]])
    keep = [f"- {k}" for r in rows for k in r[2] or []]
    (a.out / "index.md").write_text("\n".join([
        "# Land overlays", "", f"Written by `tools/land_overlays.py {a.board.name}`. Do not edit. Board sha256 `{digest}`.", "",
        "Red: our copper from the board file. Blue: the land in the source, drawn from the numbers in `tools/land_makers.py`. No picture of a maker is copied.",
        "Ours is moved and turned onto the maker's pin by pin name, never mirrored. All numbers in mm, seen from the top of the part.",
        f"\"fits\" = no edge differs by more than {SAME}, or, for a package outline, the land covers the terminal, or gap, length and width lie in the range the maker gives. \"accepted\" = more, looked at, reason in the drawing.", "",
        "| Refs | Codes | Drawing | Compared with | Source | Result | Verdict |", "|---|---|---|---|---|---|---|", *[r[1] for r in rows], "",
        "## Tolerance stack", "",
        "How far the land reaches past the terminal: toe = outer end, heel = inner end, side = nearest flank. Smallest value of each footprint. Negative = the terminal reaches past the land.",
        f"First number: every tolerance added in the bad direction. Second: added as IPC-7351 does, by the root of the squares. Only the second is compared with IPC's least goal, misses under {SLACK} are not reported.",
        "Overlap = the shortest length of a terminal that still lies on its land, every tolerance added.", "",
        "- Part: least and largest size from the sheet named in the last column.",
        f"- Land: each edge moves in by {100 * ETCH[0]:.0f} % of the narrow side, {ETCH[1]} at most. **Assumed.** JLCPCB publishes +/-20 % for the width of a track (jlcpcb.com/capabilities/pcb-capabilities), nothing for lands.",
        f"- Placement: {PLACE} each way. **Assumed.** JLCPCB publishes no figure. KiCad's IPC generator also takes 0.05.",
        f"- Holes: {HOLE} smaller than drawn at the most (JLCPCB, same page, +0.13 / -0.08).",
        "- IPC's least goals are second hand: KiCad's footprint generator quotes IPC-7351B and IPC-7352 table by table. The standards were not at hand.", "",
        "| Refs | Toe | Heel | Side | Overlap | Play in hole | IPC table | Against IPC's least | Size of the terminal from |", "|---|---|---|---|---|---|---|---|---|",
        *[x[1] for x in sorted(stacks, key=lambda r: [str(x).zfill(6) for x in r[0]])], "", "## TF1", "",
        "Copper on the part's side inside the areas TF1's maker wants free of traces (TF1's own pads left out):", "", *(keep or ["- not checked"]), ""]))
    print(f"{a.board.name} {digest[:12]}: {len(new)} footprints, {sum(len(g['refs']) for v in groups.values() for g in v.values())} parts, {bad} faults, {below} below IPC's least")
    if old is None:
        print("first run, nothing to compare with")
    else:
        changes = 0
        for n in sorted(set(old) | set(new)):
            if n not in old or n not in new:
                what = ["new" if n in new else "gone"]
            else:
                what = [f"{k} changed" + (f": {old[n][k]} -> {new[n][k]}" if k not in ("geometry", "stack") else "") for k in ("geometry", "refs", "codes", "difference", "verdict", "stack") if old[n].get(k) != new[n][k]]
            if what:
                changes += 1
                print(f"  {n}: {'; '.join(what)}")
        print(f"{changes} footprints changed since the last run")
    for n, v in new.items():
        if v["verdict"].startswith("FAULT"):
            print(f"  {n} ({v['refs']}): {v['verdict']}")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
