"""Return loss of ANT1 with the matching parts of this board, from the makers' measured curves.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/antenna_match.py

Measured by the makers, on their own boards: only the size of the reflection (Abracon AANI-CH-0070 p6 behind its 5.1 pF and 2.2 nH; AANI-CH-0070-Q p5, the fitted part, prints the same curve; Johanson
2450AT07A0100001T Rev 4.1 p4 with 0 ohm). Assumed: everything else. The phase is not published, so many antenna models are fitted to the Abracon
curve and each is judged. Also assumed: Q of the parts, 1.5 or 3 mm of line on the maker's board, 1.2 and 0.65 mm on ours, and that the ground
round our antenna works as the maker's does, apart from the shift of its loop (a thin sheet, quasi static, the shift at its largest).
"""
from itertools import product

import numpy as np
from scipy.optimize import least_squares
from scipy.signal import fftconvolve
from scipy.sparse.linalg import LinearOperator, cg

# MHz, dB. Read from the drawings, +-0.1 dB; the values at 2400 to 2500 are printed there (Abracon only the two ends of its band)
ABRACON = [
    (2205, 1.05), (2217.5, 1.16), (2230, 1.28), (2242.5, 1.37), (2255, 1.5), (2267.5, 1.73), (2280, 1.88), (2292.5, 2.09), (2305, 2.34),
    (2317.5, 2.66), (2330, 3.04), (2342.5, 3.5), (2355, 4.19), (2367.5, 4.92), (2380, 5.76), (2392.5, 6.77), (2405, 8.11), (2417.5, 9.6),
    (2430, 11.08), (2442.5, 12.28), (2455, 12.29), (2467.5, 11.18), (2480, 9.44), (2492.5, 7.97), (2505, 6.8), (2517.5, 5.78), (2530, 4.87),
    (2542.5, 4.2), (2555, 3.71), (2567.5, 3.21), (2580, 2.86), (2592.5, 2.53), (2605, 2.24), (2617.5, 2), (2630, 1.81), (2642.5, 1.65),
    (2655, 1.52), (2667.5, 1.39), (2680, 1.29), (2692.5, 1.16),
]
JOHANSON = [
    (2000, 0.42), (2100, 0.62), (2200, 1.05), (2250, 1.48), (2300, 2.31), (2400, 8.095), (2450, 20.709), (2480, 12.474), (2500, 8.637),
    (2600, 2.43), (2650, 1.6), (2700, 1.16), (2800, 0.79), (3000, 0.47),
]
BAND = np.linspace(2.4e9, 2.4835e9, 8)
FITTED = (None, ("C", 5.1), ("L", 2.2))             # CW28, R10, CW29
SHIFTS = (0., .01, .019)
Q_L, Q_C, ESL = 30., 120., .25                      # 0201 at 2.4 GHz, ESL in nH


def tolerance(kind, v):
    return (.1 if v <= 3.3 else .03 * v) if kind == "L" else .1 if v < 5 else .25 if v < 10 else .05 * v


def part(kind, v, f, q, esl=0.):
    w = 2 * np.pi * f
    return w * v * 1e-9 * (1j + 1 / q) if kind == "L" else (1 / q - 1j) / (w * v * 1e-12) + 1j * w * esl * 1e-9


def line(z, mm, f, ohm=50., eps=2.9):
    t = 1j * np.tan(2 * np.pi * f * mm * 1e-3 * np.sqrt(eps) / 2.998e8)
    return ohm * (z + ohm * t) / (ohm + z * t)


def loss(z):
    return -20 * np.log10(np.abs((z - 50) / (z + 50)))


def antenna(model, f, shift=0.):
    """One resonance (parallel or series) with one more coil and capacitor of either sign."""
    kind, f0, q, r, ls, b = model
    x, w = 1j * (f / 1e9 / (f0 * (1 + shift)) - f0 * (1 + shift) / (f / 1e9)) * q, 2 * np.pi * f
    if kind == "P":
        return 1j * w * ls * 1e-9 + 1 / ((1 + x) / r + 1j * w * b * 1e-12)
    return 1 / (1 / (r * (1 + x) + 1j * w * ls * 1e-9) + 1j * w * b * 1e-12)


def models(starts=250):
    """Antennas that give Abracon's curve within 0.2 dB rms behind its parts, no two alike."""
    f, want = np.array(ABRACON).T
    f, rng, out = f * 1e6, np.random.default_rng(1), []

    def seen(m, mm):
        z = line(antenna(m, f), mm, f) + part("C", 5.1, f, 200., .35)
        return 1 / (1 / z + 1 / part("L", 2.2, f, 60.))
    for mm, kind in product((1.5, 3.), "PS"):
        got = []
        for _ in range(starts):
            r0 = 10 ** rng.uniform(.3, 3.3)
            s = [rng.uniform(2.2, 2.7), np.log(rng.uniform(8, 60)), np.log(r0), rng.uniform(-3, 5), rng.uniform(-3, 3)]

            def model(s):
                return kind, s[0], np.exp(s[1]), np.exp(s[2]), s[3], s[4]
            try:
                r = least_squares(lambda s: np.nan_to_num(loss(seen(model(s), mm)) - want, nan=50), s, max_nfev=300,
                                  bounds=([1.8, 0., -1, -8, -8], [3.2, 5.5, 9, 12, 8]))
            except ValueError:
                continue
            rms, z = np.sqrt(np.mean(r.fun ** 2)), antenna(model(r.x), f)
            if rms < .2 and (z.real > 0).all():
                got.append((rms, model(r.x), z))
        keep = []
        for g in sorted(got, key=lambda g: g[0]):
            if all(np.max(np.abs(g[2] - k[2]) / (np.abs(g[2]) + np.abs(k[2]))) > .05 for k in keep):
                keep.append(g)
        out += [m for _, m, _ in keep[:12]]
    return out


def worst(z, parts, f=BAND):
    """Least return loss at R10.1 over the band and all corners of the part tolerances."""
    def corner(t):
        def y(p, t):
            return 0 if p is None else 1 / part(p[0], p[1] + t * tolerance(*p), f, *((Q_L,) if p[0] == "L" else (Q_C, ESL)))
        cw28, r10, cw29 = parts
        x = line(z, 1.2, f)
        x = line(1 / (1 / x + y(cw29, t[2])), .65, f) + 1 / y(r10, t[1])
        return loss(1 / (1 / line(x, .6, f) + y(cw28, t[0]))).min()
    return float(min(corner(t) for t in product((-1, 1), repeat=3)))


def johanson(shift):
    """Its curve needs no phase: with 0 ohm and no shunt part the reflection at R10.1 has the size it has at the antenna."""
    f, want = np.array(JOHANSON).T

    def curve(p, f):
        f0, q, r, ls, more = p
        z = r / (1 + 1j * q * (f / f0 - f0 / f)) + 1j * 2 * np.pi * f * 1e-3 * ls + more
        return loss(z)
    p = least_squares(lambda p: curve(p, f) - want, [2450., 20, 60, 0, 1], x_scale=[10, 5, 10, 1, 1], bounds=([2000, 1, 1, -20, 0], [3000, 300, 5000, 20, 30])).x
    assert np.abs(curve(p, f) - want).max() < .15
    return float(curve(p, np.linspace(2400, 2483.5, 200) / (1 + shift)).min())


def ground_loop(wide, deep, strip, edge, h=.1, beside=12., below=10.):
    """(H, mm2) of the current round a clear area whose strip lies EDGE to STRIP mm from the board edge. One sheet without resistance."""
    nx, ny = round((2 * beside + wide) / h), round(below / h)
    x, y = np.meshgrid(np.arange(-nx, nx + 1) * h, np.arange(-ny, ny + 1) * h)
    with np.errstate(divide="ignore"):
        k = 1 / np.hypot(x, y)
    t = np.array(list(product((np.arange(6) + .5) / 6 * h, repeat=2)))
    for i, j in product(range(-3, 4), repeat=2):
        r = np.hypot(*(t[:, None] - (t + [j * h, i * h])[None]).transpose(2, 0, 1))
        k[ny + i, nx + j] = 2.9732 / h if i == j == 0 else (1 / r).mean()
    k *= 1e-10 * h * h
    x, y = np.meshgrid((np.arange(nx) + .5) * h - beside, (np.arange(ny) + .5) * h)
    hole = (x > 0) & (x < wide) & (y > strip) & (y < deep)
    free = ~hole & (y > edge)

    def flux(p):
        q = np.pad(p, 1)
        return -np.diff(fftconvolve(np.diff(q, axis=0)[:, 1:-1], k, "same"), axis=0) - np.diff(fftconvolve(np.diff(q, axis=1)[1:-1], k, "same"), axis=1)

    def fill(v):
        p = np.zeros(hole.shape)
        p[free] = v
        return p
    v, bad = cg(LinearOperator((free.sum(),) * 2, matvec=lambda v: flux(fill(v))[free], dtype=float), -flux(hole.astype(float))[free], rtol=1e-6, maxiter=3000)
    assert not bad
    p = hole + fill(v)
    return float((p * flux(p)).sum()), float(p.sum() * h * h)


def main():
    drawn = dict(Abracon=ground_loop(4.6, 3.5, .5, 0.), Johanson=ground_loop(5., 3., .8, .1))
    for name, ours in (("5.0 x 3.0 mm, copper 0.3 mm from the edge", (5., 3., .7, .3)), ("the same, 0.2 mm", (5., 3., .7, .2)), ("5.0 x 3.5 mm, 0.3 mm", (5., 3.5, .7, .3))):
        l, a = ground_loop(*ours)
        print(name + ":", ", ".join(f"against {k} {50 * (1 - l / m):+.1f} % at most, radiation {20 * np.log10(a / b):+.1f} dB" for k, (m, b) in drawn.items()))
    ants = models()
    print(f"Abracon, {len(ants)} models, CW28 {FITTED[0]}, R10 {FITTED[1]}, CW29 {FITTED[2]}. Return loss at R10.1, 2400 to 2483.5 MHz, all part corners:")
    for s in SHIFTS:
        v = [worst(antenna(m, BAND, s), FITTED) for m in ants]
        print(f"  shift {100 * s:+.1f} %: {min(v):.1f} dB at worst, {np.median(v):.1f} median, {max(v):.1f} best")
    print("Johanson, R10 0 ohm, nothing else:", ", ".join(f"{100 * s:+.1f} % {johanson(s):.1f} dB" for s in (-.041, -.028, -.02, -.01, 0., .01)))


if __name__ == "__main__":
    main()
