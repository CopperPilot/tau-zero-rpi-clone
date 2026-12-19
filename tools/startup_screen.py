"""Reproduce a bounded discharged-board comparison. No component macromodels."""
import argparse
from itertools import product
import json
from math import isclose
from pathlib import Path
import subprocess
import tempfile


def deck(dldo_us, aldo_us, soft_us, threshold, bat_v, shared=False):
    # Integrate a 1 uF capacitor from the enable crossing. Voltage in V is
    # the fraction of soft start elapsed. Ideal low-impedance sources on P8.
    io, high = ("bat", bat_v) if shared else ("aldo", 1.8)
    return f"""Radio regulator order sensitivity
Vdl dldo 0 pwl(0 0 10u 0 {10+dldo_us}u 3.3)
Val aldo 0 pwl(0 0 10u 0 {10+aldo_us}u 1.8)
R39 dldo en 10k
R46 en 0 100k
Cen en 0 5p
Bcharge 0 phase I=(v(en)>{threshold})?{1/soft_us}:0
Cphase phase 0 1u
Rleak phase 0 1g
Bbat bat 0 V={bat_v}*min(1,max(0,v(phase)))
.tran 0.5u {60+dldo_us+aldo_us+soft_us}u 0 0.5u
.measure tran en_s when v(en)={threshold} rise=1
.measure tran io10_s when v({io})={.1*high} rise=1
.measure tran io90_s when v({io})={.9*high} rise=1
.measure tran bat10_s when v(bat)={0.1*bat_v} rise=1
.measure tran bat90_s when v(bat)={0.9*bat_v} rise=1
.measure tran bat3v_s when v(bat)=3 rise=1
.end
"""


def divider(shared):
    if not shared:
        hi, lo, err = 100000, 22000, .01
    else:
        d = json.loads((Path(__file__).resolve().parents[1]/"rea/critical.json").read_text())["feedback"]["U3"]
        hi,lo,err = d["upper"]["ohm"],d["lower"]["ohm"],d["upper"]["tolerance"]
        if d["lower"]["tolerance"] != err or d["reference_V"] != [.588,.612]:
            raise ValueError("Reconcile timing sensitivity with the new divider")
    return [v*(1+hi*(1+t)/(lo*(1-t))) for v, t in [(.588, -err), (.6, 0), (.612, err)]]


def solve(executable, wd, td, ta, ss, ven, *, shared=False):
    ref_v = divider(shared)[1]
    netlist = wd / "case.cir"
    netlist.write_text(deck(td, ta, ss, ven, ref_v, shared))
    result = subprocess.run([executable, "-n", "-b", str(netlist)], cwd=wd, text=True,
                            capture_output=True, timeout=5, check=True)
    out = {}
    for line in result.stdout.splitlines():
        key, _, value = line.partition("=")
        if key.strip() in ("en_s", "io10_s", "io90_s", "bat10_s", "bat90_s", "bat3v_s"):
            out[key.strip()[:-1] + "us"] = round(float(value.split()[0])*1e6 - 10, 4)
    start, ramp = (out["en_us"], ss) if shared else (0, ta)
    for key, expected in {"en_us": td*ven*1.1/3.3, "io10_us": start+ramp*.1, "io90_us": start+ramp*.9,
                          "bat10_us": out["en_us"]+.1*ss, "bat90_us": out["en_us"]+.9*ss,
                          "bat3v_us": out["en_us"]+3/ref_v*ss}.items():
        if not isclose(out[key], expected, abs_tol=.6):
            raise ValueError(f"Cross-check failed for {key}, got {out[key]} vs {expected}")
    return dict(dldo_rise_us=td, aldo_rise_us=ta, soft_us=ss, enable_V=ven, **out,
                io_minus_bat_10_us=round(out["io10_us"]-out["bat10_us"], 4),
                io_minus_bat_90_us=round(out["io90_us"]-out["bat90_us"], 4))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--split", action="store_true", help="Replay the former 1V8 IO topology")
    args = parser.parse_args()
    exe, shared = args.ngspice, not args.split
    if shared:
        pins = json.loads((Path(__file__).resolve().parents[1]/"rea/critical.json").read_text())["startup"]["pins"]
        if {pins[k] for k in ("U60.F6", "U60.F7", "U60.B7", "L2.2")} != {"+3V3"}:
            raise ValueError("Supply split requires a new regulator order model")
    version = subprocess.check_output([exe, "-v"], text=True)
    with tempfile.TemporaryDirectory() as wd:
        cases = [solve(exe, Path(wd), *case, shared=shared)
                 for case in product((40, 500, 2000), (40, 500, 2000), (600, 1200, 2400), (1.5, 2.0))]
    # Reference spread and opposite resistor corners only.
    source = divider(shared)
    if shared and any(row[f"io_minus_bat_{n}_us"] != 0 for row in cases for n in (10, 90)):
        raise ValueError("Common rail should give identical crossings in the ideal-wire model")
    print(json.dumps(dict(
        scope="Simultaneous H616 IO/PLL ramp starts, discharged, ideal supplies. No signoff.",
        io_supply="+3V3" if shared else "+1V8",
        independent_cases=18 if shared else len(cases),
        version=next(v for v in version.splitlines() if "ngspice-" in v),
        feedback_divider_V=source,
        n=len(cases),
        early_io_at_10=sum(r["io_minus_bat_10_us"] < 0 for r in cases),
        early_io_at_90=sum(r["io_minus_bat_90_us"] < 0 for r in cases),
        cases=cases), indent=2))


if __name__ == "__main__":
    main()
