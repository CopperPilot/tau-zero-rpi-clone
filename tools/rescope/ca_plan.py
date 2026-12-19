"""Bus planning for the DDR3 command/address group: order nets by where they leave U1 and enter UD1, find the
minimum number of crossing-free layers (longest chain of mutually crossing nets) and a layer assignment.
Prints JSON {net: layer_index}. Run with system python3 from the repo root."""
import itertools, json, sys
sys.path.insert(0, "tools/rescope")
import ddr3_map as M
import pcbnew

b = pcbnew.LoadBoard("hardware/tau-zero-rpi-clone.kicad_pcb")
fp = {f.GetReference(): f for f in b.GetFootprints()}


def pad(r, n):
    p = next(p for p in fp[r].Pads() if p.GetNumber() == n)
    return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)


nets = sorted(n for n in set(M.SOC.values()) if "DQ" not in n and "DM" not in n)
pts = {}
for n in nets:
    sb = next(k for k, v in M.SOC.items() if v == n)
    db = next(k for k, (_, v) in M.DRAM_SIGNALS.items() if v == n)
    u, d = pad("U1", sb), pad("UD1", db)
    # exit key: y, then deeper balls (smaller x) leave below the outer ones of the same column
    pts[n] = ((round(u[1], 2), -u[0]), (round(d[1], 2), d[0]))


def cross(a, c):
    (ua, da), (uc, dc) = pts[a], pts[c]
    return (ua > uc) != (da > dc) and ua[0] != uc[0] and da[0] != dc[0]


order = sorted(nets, key=lambda n: pts[n][0])
# greedy patience assignment = optimal number of increasing chains (Dilworth): layers with no crossings
layers = []
assign = {}
for n in order:
    for i, L in enumerate(layers):
        if not any(cross(n, m) for m in L):
            L.append(n); assign[n] = i; break
    else:
        layers.append([n]); assign[n] = len(layers) - 1
print("layers needed:", len(layers), file=sys.stderr)
for i, L in enumerate(layers):
    print(i, L, file=sys.stderr)
print(json.dumps(assign))
