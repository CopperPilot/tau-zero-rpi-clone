"""Reproduce a bounded discharged-board comparison. No component macromodels."""
import argparse
from itertools import product
import json
from math import isclose
from pathlib import Path
import subprocess
import tempfile


def deck(dldo_us, aldo_us, soft_us, threshold, bat_v):
    # Integrate a 1 uF capacitor from the enable crossing. Voltage in V is
    # the fraction of soft start elapsed. Ideal low-impedance sources on P8.
    return f"""P8 regulator order sensitivity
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
.measure tran io10_s when v(aldo)=0.18 rise=1
.measure tran io90_s when v(aldo)=1.62 rise=1
.measure tran bat10_s when v(bat)={0.1*bat_v} rise=1
.measure tran bat90_s when v(bat)={0.9*bat_v} rise=1
.measure tran bat3v_s when v(bat)=3 rise=1
.end
"""


def solve(executable, wd, td, ta, ss, ven):
    ref_v = .6 * (1 + 100/22)
    netlist = wd / "case.cir"
    netlist.write_text(deck(td, ta, ss, ven, ref_v))
    result = subprocess.run([executable, "-n", "-b", str(netlist)], cwd=wd, text=True,
                            capture_output=True, timeout=5, check=True)
    out = {}
    for line in result.stdout.splitlines():
        key, _, value = line.partition("=")
        if key.strip() in ("en_s", "io10_s", "io90_s", "bat10_s", "bat90_s", "bat3v_s"):
            out[key.strip()[:-1] + "us"] = round(float(value.split()[0])*1e6 - 10, 4)
    for key, expected in {"en_us": td*ven*1.1/3.3, "io10_us": ta*.1, "io90_us": ta*.9,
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
    exe = parser.parse_args().ngspice
    version = subprocess.check_output([exe, "-v"], text=True)
    with tempfile.TemporaryDirectory() as wd:
        cases = [solve(exe, Path(wd), *case)
                 for case in product((40, 500, 2000), (40, 500, 2000), (600, 1200, 2400), (1.5, 2.0))]
    # Reference spread and opposite resistor corners only.
    source = [v*(1+100*(1+t)/(22*(1-t))) for v, t in [(.588, -.01), (.6, 0), (.612, .01)]]
    print(json.dumps(dict(
        scope="P8 only. Simultaneous H616 IO/PLL ramp starts, discharged, ideal supplies. No signoff.",
        version=next(v for v in version.splitlines() if "ngspice-" in v),
        feedback_divider_V=source,
        n=len(cases),
        early_io_at_10=sum(r["io_minus_bat_10_us"] < 0 for r in cases),
        early_io_at_90=sum(r["io_minus_bat_90_us"] < 0 for r in cases),
        cases=cases), indent=2))


if __name__ == "__main__":
    main()
