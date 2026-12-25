"""Score DRAM orientations: crossing-free layer count (longest chain of mutually crossing CA nets) when the bus is
projected on the axis across the U1->UD1 flow. Also for the Kononenko reference board."""
import math, sys
sys.path.insert(0, "tools/rescope")
import ddr3_map as M
import pcbnew


def chains(pairs):
    """pairs: [(name, a, b)] positions along the cut at the SoC and at the DRAM. Greedy chain count."""
    order = sorted(pairs, key=lambda p: p[1])
    layers = []
    for n, a, b in order:
        for L in layers:
            if all(not ((a > a2) != (b > b2)) or abs(a - a2) < 1e-6 or abs(b - b2) < 1e-6 for _, a2, b2 in L):
                L.append((n, a, b)); break
        else:
            layers.append([(n, a, b)])
    return len(layers)


def score(soc_xy, dram_xy, soc_c, dram_c):
    fx, fy = dram_c[0] - soc_c[0], dram_c[1] - soc_c[1]
    L = math.hypot(fx, fy); px, py = -fy / L, fx / L
    pairs = [(n, soc_xy[n][0] * px + soc_xy[n][1] * py, dram_xy[n][0] * px + dram_xy[n][1] * py) for n in soc_xy]
    return chains(pairs)


def ca_nets():
    return sorted(n for n in set(M.SOC.values()) if "DQ" not in n and "DM" not in n and "CK" not in n)


def board_pts(pcb, soc, dram, soc_map, dram_map):
    b = pcbnew.LoadBoard(pcb)
    fp = {f.GetReference(): f for f in b.GetFootprints()}
    def P(r, n):
        p = next(p for p in fp[r].Pads() if p.GetNumber() == n)
        return pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)
    s = {n: P(soc, soc_map[n]) for n in soc_map}
    d = {n: P(dram, dram_map[n]) for n in dram_map}
    c = lambda r: (pcbnew.ToMM(fp[r].GetPosition().x), pcbnew.ToMM(fp[r].GetPosition().y))
    return s, d, c(soc), c(dram), b, fp


if __name__ == "__main__":
    nets = ca_nets()
    soc_map = {n: next(k for k, v in M.SOC.items() if v == n) for n in nets}
    dram_map = {n: next(k for k, (_, v) in M.DRAM_SIGNALS.items() if v == n) for n in nets}
    s, d, sc, dc, b, fp = board_pts("hardware/tau-zero-rpi-clone.kicad_pcb", "U1", "UD1", soc_map, dram_map)
    print("tau current (rot 180):", score(s, d, sc, dc))
    # try every rotation and both sides of UD1 about its centre, and positions around U1
    ud = fp["UD1"]
    for side in ("top", "bottom"):
        for rot in (0, 90, 180, 270):
            for cx, cy in ((156.3, 106.2), (143.0, 117.0), (130.0, 105.0)):
                f = ud
                flipped = f.IsFlipped()
                if (side == "bottom") != flipped:
                    f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
                f.SetOrientationDegrees(rot); f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(cx), pcbnew.FromMM(cy)))
                d2 = {n: (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y))
                      for n in nets for p in f.Pads() if p.GetNumber() == dram_map[n]}
                print(f"UD1 {side:6s} rot {rot:3d} at ({cx},{cy}): {score(s, d2, sc, (cx, cy))} layers")
