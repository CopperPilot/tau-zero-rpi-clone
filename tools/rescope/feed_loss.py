"""Loss per mm of the antenna feed at 2.4835 GHz on JLC06161H-1080A. Behind the draft row on its length in docs/fab/COMMON_ROWS.md.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/feed_loss.py

Conductor: the inductance rule of Wheeler, every wall set back, copper 1.72e-8 ohm m, twice the smooth value for roughness (the most Hammerstad's formula gives).
Dielectric: the share of the prepreg in the field, from two solutions, Df 0.019 for 1080 at 1 to 10 GHz (Nan Ya NP-155FTL/FR/FB sheet, July 2022, p6; its Dk
3.91 for 1080MR is the figure JLCPCB gives for this prepreg). Df 0.03 of the solder mask is assumed. Worst case: 15 um narrower, 10 % thinner, 15 um mask, 85 C.
"""
from dataclasses import replace
from math import pi, sqrt
from rea_hardware.quasitem import Section, solve
C, MU0, HZ = 2.99792458e11, 4e-7 * pi, 2.4835e9   # mm/s


def loss(w, t, h, dk, df, rho, mask, resolution=48):
    """(ohm, effective Dk, dB/mm in the dielectric, in smooth copper, in rough copper)"""
    s = Section(width=w, thickness=t, height=h, dk=dk, mask=mask, mask_dk=3.8)

    def run(**change):
        return solve(replace(s, **change), resolution=resolution)

    def henry(n):
        return run(width=w - 2 * n, thickness=t - 2 * n, height=h + 2 * n, dk=1., mask_dk=1.)["modal_ohm"] / (C * 1e-3)

    base, d, n = run(), .05, .002
    ohm, ee = base["modal_ohm"], base["effective_dk"]
    dielectric = 8.686 * pi * HZ / (C * sqrt(ee)) * (dk * df * (run(dk=dk + d)["effective_dk"] - ee) + 3.8 * .03 * (run(mask_dk=3.8 + d)["effective_dk"] - ee)) / d
    resistance = sqrt(pi * HZ * MU0 * rho) / MU0 * (henry(n) - henry(0.)) / (n * 1e-3)      # ohm/m
    copper = 8.686 * resistance / (2 * ohm) * 1e-3
    return ohm, ee, dielectric, copper, 2 * copper


if __name__ == "__main__":
    for name, case in {"nominal": (.122, .035, .0764, 3.91, .019, 1.72e-8, .01), "worst": (.107, .035, .0764 * .9, 3.91, .019, 1.72e-8 * 1.24, .015)}.items():
        z, ee, ad, ac, rough = loss(*case)
        print(f"{name}: {z:.1f} ohm, dielectric {ad:.4f}, copper {ac:.4f} smooth and {rough:.4f} rough, together {ad + rough:.4f} dB/mm. 1.0 dB at {1 / (ad + rough):.1f} mm")
