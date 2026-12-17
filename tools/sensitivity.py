"""Conditional budgets, not device simulation. Input is compare_h616.py JSON."""

import json, sys
from statistics import mean
from itertools import product

a = json.load(open(sys.argv[1]))["tau"]["signals"]


def delays(n):
    v = a["DDR_" + n]
    assert v["loads"] == len(v["paths"]) > 0
    return [ps for mm, ps in v["paths"]]


lanes = {}
for i in range(4):
    dqs = mean(delays(f"DQS{i}_P") + delays(f"DQS{i}_N"))
    lanes[i] = max(
        abs(delays(n)[0] - dqs)
        for n in [f"DQ{k}" for k in range(i * 8, i * 8 + 8)] + [f"DM{i}"]
    )
# Conservative cross-product over both loads rather than assuming pin order.
ca = max(
    abs(x - y)
    for n in ["CA" + str(i) for i in range(6)] + ["CS0", "CKE0"]
    for x in delays(n)
    for y in delays("CK_P") + delays("CK_N")
)
out = {
    "max_dq_dm_vs_dqs_ps": lanes,
    "ca_upper_ps": ca,
    "timing": [],
    "pdn": [],
    "usb": [],
}
for mhz, uncertainty in product([600, 672, 792], [50, 100, 150, 200]):
    ui = 500000 / mhz
    # Fixed 1600 bin masks below 1600 MT/s. Read aperture is an assumption.
    out["timing"].append(
        dict(
            ck_MHz=mhz,
            uncertainty_ps=uncertainty,
            read_ps=(0.75 * 625 - 150) / 2 - max(lanes.values()) - uncertainty,
            write_ps=(ui - 137.5) / 2 - max(lanes.values()) - uncertainty,
            ca_ps=(2 * ui - 450) / 2 - ca - uncertainty,
        )
    )
for amps, ns, uf, mohm, nh in product(
    [0.2, 0.5], [20, 100], [2, 10], [5, 30], [0.2, 1]
):
    # 10 ns current ramp. Sum of peaks is deliberately conservative.
    droop = amps * (ns / uf + mohm + 1000 * nh / 10)
    out["pdn"].append(
        dict(
            step_A=amps,
            pulse_ns=ns,
            effective_uF=uf,
            esr_mohm=mohm,
            loop_nH=nh,
            droop_mV=droop,
            low_margin_mV=40 - 11 - droop,
        )
    )
for name, v in json.load(open(sys.argv[2]))["metrics"]["usb"].items():
    stub = max(x["longest_branch_mm"] for x in v["orientations"])
    skew = max(x["skew_ps"] for x in v["orientations"])
    for slew, speed, cap in product([300, 500, 1000], [140, 180], [0.3, 2]):
        rt = 2000 * stub / speed
        out["usb"].append(
            dict(
                pair=name,
                edge_ps=slew,
                speed_mm_ns=speed,
                C_pF=cap,
                roundtrip_ps=rt,
                roundtrip_over_edge=rt / slew,
                RC_ps=45 * cap,
                skew_UI=skew / (1e6 / 480),
            )
        )
print(json.dumps(out, indent=2))
