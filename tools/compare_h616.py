"""Run with the native reference LPDDR4 .kicad_pcb, Tau .kicad_pcb and output path."""

import collections, json, math, re, sys
from pathlib import Path
from shapely import LineString, STRtree, unary_union
from rea_hardware import routing as rt, hispeed as hs, decap
from rea_hardware.gates import ddr


def measure(p, ref):
    b = rt.load(p)
    c = ddr.load(p)
    zs = rt.filled_zones(p)
    assert zs
    memory = "U2" if ref else "UD1"
    signals = sorted(
        {
            t.net
            for t in b.tracks
            if t.net.startswith("/DRAM/S" if ref else "DDR_") or t.net.startswith("USB")
        }
    )
    # Ignore passive loads only for controller-to-memory length. Keep their copper.
    c.pads = [q for q in c.pads if q.ref in ("U1", memory)]
    for q in c.pads:
        q.dram = q.ref == memory
    c.segs = [
        hs.Seg(t.net, t.layer, t.w, t.a, t.b, math.dist(t.a, t.b))
        for t in b.tracks
        if t.net in signals
    ]
    maps = (
        {"F.Cu": "In1.Cu", "B.Cu": "In2.Cu"}
        if ref
        else {
            "F.Cu": "In1.Cu",
            "In2.Cu": "In1.Cu",
            "In3.Cu": "In4.Cu",
            "In6.Cu": "In5.Cu",
            "In7.Cu": "In8.Cu",
            "B.Cu": "In8.Cu",
        }
    )
    planes = {
        (l, n): unary_union(
            [g for ly, net, g, _ in zs if ly == l and (n == net or n == "any")]
        )
        for l in set(maps.values())
        for n in ["GND", "any", "VCC_DRAM", "+1V1_VCC_DRAM"]
    }
    valid = {
        l: unary_union([planes[l, n] for n in ("GND", "VCC_DRAM", "+1V1_VCC_DRAM")])
        for l in set(maps.values())
    }
    lines = [LineString([t.a, t.b]) for t in b.tracks]
    tree = STRtree(lines)
    data = {}
    for n in signals:
        paths = ddr.paths(c, n)
        layer, w = hs._main_layer(c.segs, n)
        pair = re.search(r"(?:CK|DQS[0-3])_?[PN]$|_D[PM]$", n)
        mate = (
            n[:-1] + ({"P": "M" if "USB" in n else "N", "N": "P", "M": "P"}[n[-1]])
            if pair
            else None
        )
        gap = hs.pair_gap(c.segs, n, mate, layer) if pair else None
        layers = collections.Counter()
        missing = ground = outside = 0
        violations = set()
        for i, t in enumerate(b.tracks):
            if t.net != n:
                continue
            line = lines[i]
            layers[t.layer] += line.length
            if t.layer in maps:
                l = maps[t.layer]
                missing += line.difference(planes[l, "any"]).length
                ground += line.difference(planes[l, "GND"]).length
                outside += line.difference(valid[l]).length
            else:
                missing += line.length
                ground += line.length
                outside += line.length
            limit = 0.254 if n.startswith("USB") else t.w * (4 if pair else 2)
            for j in tree.query(line, predicate="dwithin", distance=limit + 0.8):
                q = b.tracks[j]
                if q.net in (n, mate, "GND") or q.layer != t.layer:
                    continue
                if line.distance(lines[j]) - (q.w + t.w) / 2 < limit - 1e-5:
                    violations.add(q.net)
        data[n] = dict(
            paths=list(paths.values()),
            loads=sum(q.net == n and q.dram for q in c.pads),
            planar_mm=sum(layers.values()),
            vias=sum(v.net == n for v in b.vias),
            layers=layers,
            width=w,
            layer=layer,
            z0=hs.z0(c.st, layer, w),
            gap=gap,
            zdiff=hs.zdiff(c.st, layer, w, gap) if gap else None,
            no_fill_mm=missing,
            no_gnd_mm=ground,
            no_gnd_or_dram_mm=outside,
            neighbors=sorted(violations),
        )
    rail = "VCC_DRAM" if ref else "+1V1_VCC_DRAM"
    balls = [(q.x, q.y) for q in b.pads if q.ref == memory and q.net == rail]
    vals = decap.values(p)
    caps = {
        q.ref: [
            vals.get(q.ref),
            min(math.dist((q.x, q.y), a) for a in balls),
            q.on("F.Cu"),
        ]
        for q in b.pads
        if q.ref.startswith("C")
        and q.net == rail
        and q.on("F.Cu")
        or (q.ref.startswith("C") and q.net == rail and q.on("B.Cu"))
    }
    return dict(
        copper=b.copper,
        signals=data,
        capacitors=caps,
        clock_loads={
            q.ref: vals.get(q.ref)
            for q in b.pads
            if q.net in ("DDR_CK_P", "/DRAM/SCKP")
        },
        rails=dict(
            collections.Counter(
                q.net
                for q in b.pads
                if q.ref == memory and q.net and not q.net in signals
            )
        ),
    )


if __name__ == "__main__":
    Path(sys.argv[3]).write_text(
        json.dumps(
            {
                name: measure(Path(p), name == "reference")
                for name, p in zip(["reference", "tau"], sys.argv[1:3])
            },
            indent=2,
        )
        + "\n"
    )
