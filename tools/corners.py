"""Run from the project root. Conditional sensitivities, never a release certificate."""
from itertools import product
from math import log10
from pathlib import Path
import json

from rea_hardware.gates.loadline import Supply, solve
from envelope import rf as feed_cases

s = Supply.model_validate(json.loads(Path("rea/critical.json").read_text())["supply"])
e = json.loads(Path("rea/operating-envelope.json").read_text())
if (s.source_V, s.source_A, s.limit_A, s.external_A) != (
    e["regulated_input_V"], e["source_capability_A"], e["input_efuse_nominal_A"],
    e["usb_peripheral_A"] + e["gpio_guaranteed_A"] + e["assumptions"]["hdmi_A"]
    + e["assumptions"]["fpc_external_A"]):
    raise ValueError("Supply profile no longer matches approved envelope")

limits = []
for c in s.cases:
    row = solve(s, c)
    at_floor = s.external_A + row["local_input_W"]/s.bus_floor_V
    limits.append(dict(name=c.name, max_path_for_voltage_ohm=(s.source_V-s.bus_floor_V)/at_floor,
                       current_at_floor_A=at_floor, limit_A=row["conservative_limit_A"]))

# Linear DLDO ramp. EN threshold 1.5 V, R39 10k/R46 100k.
# Require a full VBAT before VDDIO begins as a conservative design screen.
boot = []
for delay, ramp, soft in product([-2,0,2,4,16,32], [.04,.5,2], [.6,1.2,2.4]):
    enable = ramp*1.5*1.1/3.3
    boot.append(dict(aldo_after_dldo_ms=delay, dldo_rise_ms=ramp, soft_start_ms=soft,
                     vbat_ready_ms=enable+soft, margin_ms=delay-enable-soft))

# A matched 50 ohm source driving FL1. With unknown output reflection phase,
# bound the gain to the mismatched load by the triangle inequality.
rf = []
for case in feed_cases:
    g = 10**(-case["minimum_return_loss_dB"]/20)
    for vswr, loss, line in product([1.4,2.1], [1.7,2.2], [0,.5,1]):
        out = (vswr-1)/(vswr+1)
        reflection = g*10**(-line/10)
        base = loss+line-10*log10(1-g*g)
        rf.append(dict(shift_MHz=case["resonance_shift_MHz"], Z0=case["Z0"], R=case["R_ohm"],
                       er=case["effective_er"], filter_VSWR=vswr, insertion_dB=loss,
                       feed_loss_dB=line, upper_loss_dB=base+20*log10(1+out*reflection),
                       lower_loss_dB=max(0,base+20*log10(1-out*reflection))))
print(json.dumps(dict(limits=limits, startup=boot, filter=rf),indent=2))
