"""First-order still-air thermal estimate for Tau Zero (R7.01).

Lumped model: SoC junction -> board (theta_JB), board -> air by natural
convection + radiation from both faces, with a fin efficiency for in-plane
spreading through the 6-layer copper. Every input is an assumption with a
low/high range; the point is the order of magnitude, not a sign-off.
Run: python3 estimate.py > estimate.json
"""
import json, math

BOARD_W, BOARD_H = 0.065, 0.030          # m
AREA = 2 * BOARD_W * BOARD_H             # both faces, m^2
K_CU = 385.0                             # W/m.K
# JLC 6L: outer 1 oz (35 um), inner 0.5 oz (17.5 um). Two solid GND planes
# (In1, In3) plus partially filled outer/inner signal layers.
KT = K_CU * (2 * 35e-6 * 0.5 + 2 * 17.5e-6 * 1.0 + 2 * 17.5e-6 * 0.6)  # W/K per square
SPREAD_LEN = 0.020                       # m, U1 to the far board edge (effective)

H = {"low": 10.0, "nom": 15.0, "high": 20.0}       # W/m^2.K conv + rad, still air
THETA_JB = {"low": 6.0, "nom": 8.0, "high": 12.0}  # C/W, 14x14 TFBGA284 typical (not from Allwinner)

# Power (W). Assumptions to be replaced by bring-up measurements.
LOADS = {
    "idle":      {"soc": 0.5, "ddr": 0.10, "pmic_loss": 0.10, "wifi": 0.05},
    "typical":   {"soc": 1.2, "ddr": 0.20, "pmic_loss": 0.20, "wifi": 0.15},
    "full_load": {"soc": 2.5, "ddr": 0.30, "pmic_loss": 0.35, "wifi": 0.35},
}
TRIPS = {"cpu_passive_c": [60, 70], "cpu_critical_c": 110, "ddr_tcase_max_c": 85,
         "ddr_tcase_extended_c": 95}
AMBIENT = [25, 40]

def theta_ba(h):
    m = math.sqrt(2 * h / KT)
    eta = math.tanh(m * SPREAD_LEN) / (m * SPREAD_LEN)
    return 1.0 / (h * AREA * eta), eta

out = {"assumptions": {"area_m2": AREA, "kt_W_per_K": round(KT, 4), "h": H,
                       "theta_jb": THETA_JB, "loads_W": LOADS, "trips": TRIPS},
       "cases": []}
for name, p in LOADS.items():
    total = sum(p.values())
    for amb in AMBIENT:
        row = {"load": name, "total_W": round(total, 2), "ambient_c": amb}
        for corner, hk, jk in (("best", "high", "low"), ("nom", "nom", "nom"), ("worst", "low", "high")):
            tba, eta = theta_ba(H[hk])
            board = amb + total * tba
            tj = board + p["soc"] * THETA_JB[jk]
            row[corner] = {"theta_ba": round(tba, 1), "fin_eff": round(eta, 2),
                           "board_c": round(board, 1), "soc_tj_c": round(tj, 1)}
        out["cases"].append(row)
print(json.dumps(out, indent=1))
