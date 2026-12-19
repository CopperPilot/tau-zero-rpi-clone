"""First-order bounded screens. Run from repository root. No qualification implied."""
from itertools import product
import json
from math import log10, pi, sqrt, tan
from pathlib import Path
from rea_hardware import routing as rt
from rea_hardware.gates.protection import Profile

e = json.loads(Path("rea/operating-envelope.json").read_text())
a = e["assumptions"]
source = e["regulated_input_V"]
limit = min(e["source_capability_A"], e["input_efuse_nominal_A"])
external = e["usb_peripheral_A"] + e["gpio_guaranteed_A"] + a["fpc_external_A"] + a["hdmi_A"] + a["usb_bleed_and_ddc_A"]
protection = Profile.model_validate(json.loads(Path("rea/critical.json").read_text())["protection"])
fitted_low_A = protection.switches["U6"].limits()["min_A"]
ambient = e["maximum_ambient_C"]
power = []
for load, eta, cable, switch in product(a["local_useful_load_W"], a["efficiency"],
                                        a["source_and_cable_ohm"], a["efuse_ohm"]):
    # Constant power behind a series resistance with constant current peripheral draw.
    r = cable + switch
    b = source - r*external
    v = (b + sqrt(b*b - 4*r*load/eta))/2
    current = external + load/eta/v
    power.append(dict(load_W=load, eta=eta, cable_ohm=cable, switch_ohm=switch,
                      bus_V=v, input_A=current, headroom_A=limit-current,
                      headroom_to_fitted_low_A=fitted_low_A-current,
                      bus_margin_to_assumed_4p75_V=v-4.75,
                      heat_W=load/eta + switch*current**2))
# Steady isothermal board in free air with two large radiating faces.
area = 2*.065*.030
def rejection(t, h, eps):
    return area*(h*(t-ambient) + eps*5.670374419e-8*((t+273.15)**4-(ambient+273.15)**4))

thermal = []
for h, eps, watts in product(a["convection_W_m2K"], a["emissivity"], [1, 2, 3, 5, 7]):
    lo, hi = ambient, 400
    for _ in range(60):
        mid = (lo+hi)/2
        if rejection(mid,h,eps) < watts:
            lo = mid
        else:
            hi = mid
    thermal.append(dict(h=h, eps=eps, dissipation_W=watts, equilibrium_C=hi,
                        capacity_at_screen_W=rejection(a["surface_screen_C"],h,eps)))
# Johanson unmatched evaluation board, page 5. Magnitude alone leaves two
# resistance branches. Fit a separate series RLC Q to each shoulder.
board = rt.load(next(Path("hardware").glob("*.kicad_pcb")))
tracks = [t for t in board.tracks if t.net=="RF_LINE"]
if not tracks or any(t.layer!="F.Cu" or abs(t.w-.108)>1e-6 for t in tracks):
    raise ValueError("Re-extract feed geometry")
length = sum(((t.a[0]-t.b[0])**2 + (t.a[1]-t.b[1])**2)**.5 for t in tracks)
def reflection(z):
    return abs((z-50)/(z+50))
rf = []
for sign, shift, z0, er in product([-1,1], [-80,-40,0,40,80], [45,50,55], [2.8,3.4]):
    gamma = sign*10**(-20.709/20)
    resistance = 50*(1+gamma)/(1-gamma)
    q = []
    for f, loss in [(2370,5.100),(2530,5.437)]:
        g2 = 10**(-loss/10)
        x = sqrt((g2*(resistance+50)**2-(resistance-50)**2)/(1-g2))
        q.append(x/resistance/abs(f/2450-2450/f))
    def loss(f):
        ratio = f/(2450+shift)
        z = resistance*(1+1j*q[int(ratio>1)]*(ratio-1/ratio))
        t = tan(2*pi*f*1e6*length*.001*sqrt(er)/299792458)
        zin = z0*(z+1j*z0*t)/(z0+1j*z*t)
        return -20*log10(reflection(zin))
    if shift==0 and z0==50:
        for f, target in [(2370,5.100),(2450,20.709),(2530,5.437)]:
            if abs(loss(f)-target)>1e-6:
                raise ValueError("Fit error")
    worst, at = min((loss(i),i) for i in range(2400,2501))
    rf.append(dict(resonance_shift_MHz=shift, R_ohm=resistance, Q=q, Z0=z0, effective_er=er,
                   minimum_return_loss_dB=worst, at_MHz=at, center_dB=loss(2450)))
if __name__ == "__main__":
    print(json.dumps(dict(feed_mm=length, power=power, thermal=thermal, rf=rf),indent=2))
