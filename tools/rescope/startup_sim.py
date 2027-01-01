"""Start-up and fault behaviour of the 5 V tree, simulated with the ngspice library that KiCad installs.

No maker's models: each part is a behavioural source built from data sheet numbers (listed in PARTS). It answers what the rails and the plug
current do in the millisecond range. It does not show ringing, loop stability or anything inside the SoC. The result is a calculation, not a measurement.

    python3 tools/rescope/startup_sim.py [--library /path/to/libngspice.so.0] [--json out.json]
"""
import argparse
import ctypes
import ctypes.util
import itertools
import json

PARTS = {
    "U6 slew": "TPS25947 (SLVSFC9C, May 2026) p12 0.5 V/ms (2.7 V in) and 0.61 (12 V) with 3.3 nF, typical; p11 dVdt current 0.81/2.21/3.82 uA for the spread",
    "U6 limit": "2.299 A lowest, 2.964 highest (tools/rescope/five_volt.py); on-resistance 28.2 typical, 45 mOhm highest (p9). Foldback under 1.9 V out is left out",
    "U8": "TPS63802 p6: starts at 3.83 to 4.32 V on +5V, limit rises in 224 us; 2.6 A out at 4.3 V in is an estimate; 90 % efficiency assumed",
    "U9": "TPS22950 p6, p7: 34 mOhm typical, limit 0.545 to 0.99 A after 5 us, 600 us rise",
    "U3": "SY8089 p4: 1.2 ms soft start; 90 % assumed",
    "PMIC": "Constant power from the time the rails are up. Order and time are not published: 2 ms after 3.5 V on +5V, rising in 1 ms, assumed. It also charges the core rails, C x V x dV/dt",
    "CP26": "100 uF +/-20 %, 0.07 Ohm at most (T520B107M010ATE070, KEMET T2076 of 2026-12-03, p24). With 0.02 Ohm the lowest +5V of a start is up to 0.05 V higher, the other results are the same within 0.02 V, but for a board that already falls",
    "U4": "the same part as U9, on when a cable is attached (TPS22950 SLVSFJ2B p6, p7)",
    "Droop": "Load: 10 uF beside 44 Ohm, USB 2.0 7.2.4.1. Lag of U8 2 us, set so that a step of 0.1 to 1 A dips 0.2 V as in TPS63802 p25; 4 us as the bad case. "
             "Two contacts of 30 mOhm and 20 nH, or a 1 m cable with 0.46 Ohm and 1 uH more: assumed",
}

# Farad. Nominal values for the inrush, bias-corrected ones for the dips (TABLES.md section 2b).
# core: VDD_CPU 54 and VDD_SYS 81 uF (C54 = 47 uF; CS5, CS7, CS22 = 2.2 uF), charged to 0.94 V through the PMIC.
NOMINAL = dict(bus=10.1e-6, five=152e-6, bulk=100e-6, u8=96e-6, u3=145e-6, core=136e-6)
BIASED = dict(bus=4.8e-6, five=48.4e-6, bulk=80e-6, u8=25e-6, u3=54e-6, core=118e-6)

# Watt, at the input of the converters: 5.77 W useful at 80 %, planned for all rails together (TABLES.md 1c). A: TYPEC2 0.5 A and HDMI 0.061 A.
PEAK = dict(core=(5.77 - 1.88) / .8, three=1.88 / .8, u8_load=.561)
IDLE = dict(core=1.0, three=.3, u8_load=.0055)


class Complex(ctypes.Structure):
    _fields_ = [("re", ctypes.c_double), ("im", ctypes.c_double)]


class Vector(ctypes.Structure):
    _fields_ = [("name", ctypes.c_char_p), ("type", ctypes.c_int), ("flags", ctypes.c_short), ("real", ctypes.POINTER(ctypes.c_double)),
                ("comp", ctypes.POINTER(Complex)), ("length", ctypes.c_int)]


class Spice:
    def __init__(self, library=None):
        self.lib = ctypes.CDLL(library or ctypes.util.find_library("ngspice") or "libngspice.so.0")
        self.lib.ngGet_Vec_Info.restype = ctypes.POINTER(Vector)
        text = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
        leave = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
        self.log = []
        self.keep = (text(lambda s, i, p: self.log.append(s.decode(errors="replace")) or 0), text(lambda s, i, p: 0), leave(lambda *a: 0))
        self.lib.ngSpice_Init(self.keep[0], self.keep[1], self.keep[2], None, None, None, None)

    def run(self, deck, names):
        self.log.clear()
        lines = [x.encode() for x in deck.strip().splitlines()]
        array = (ctypes.c_char_p * (len(lines) + 1))(*lines, None)
        if self.lib.ngSpice_Circ(array) or self.lib.ngSpice_Command(b"run"):
            raise RuntimeError("\n".join(self.log[-15:]))
        out = {}
        for name in names:
            v = self.lib.ngGet_Vec_Info(name.encode())
            if not v or not v.contents.length:
                raise RuntimeError(f"{name}: " + "\n".join(self.log[-15:]))
            out[name] = v.contents.real[:v.contents.length]
        self.lib.ngSpice_Command(b"destroy all")
        self.lib.ngSpice_Command(b"remcirc")
        return out


def deck(volt=5.0, path=.105, slew=.55, limit=2.63, ron=.0282, c=NOMINAL, load=IDLE, accessory_uF=0, accessory_A=0, u8_start=4.32, u8_stop=3.47,
         peak=None, peak_ms=20, short_ms=None, u9_limit=.764, u8_max=2.6, unplug_ms=None, end_ms=40, extra="", eff=.9, pmic_ms=2, rail_ms=1, bulk_esr=.07):
    """All loads are drawn only while the supply of their converter is high enough. eff: U8 and U3. pmic_ms: from 3.5 V on +5V to the first rail. rail_ms: rise of the core rails."""
    fault = short_ms if short_ms is not None else end_ms * 10
    peak = peak or load
    step = {k: f"({load[k]}+v(w)*{peak[k] - load[k]})" for k in load}
    source = f"pwl(0 0 0.1m 0 0.11m {volt} {unplug_ms}m {volt} {unplug_ms + .001}m 0)" if unplug_ms else f"pwl(0 0 0.1m 0 0.11m {volt})"
    return f"""* 5 V tree
Vs s 0 {source}
Bplug s p I=max(0,min(50,(v(s)-v(p))/{path}))
Vplug p bus 0
C5 bus 0 {c['bus']} ic=0
* U6. Node g is the slew-limited reference. The switch blocks reverse current
Bg 0 g I=(v(bus)>2.64 && v(g)<v(bus)+0.3)?{slew * 1e3}*1u:0
Cg g 0 1u ic=0
Rg g 0 1g
Bef bus five I=min({limit},max(0,(min(v(g),v(bus))-v(five))/{ron}))
Cfive five 0 {c['five']} ic=0
Rbulk five bulk {bulk_esr}
Cbulk bulk 0 {c['bulk']} ic=0
Rleak five 0 100k
* PMIC and U3: state ramps, then constant power
* w: 0 with the SoC in reset, 1 with every load at its peak
Vw w 0 pwl(0 0 {peak_ms}m 0 {peak_ms + 1}m 1)
Bt 0 t I=(v(five)>3.5 && v(t)<{pmic_ms + 2})?1000*1u:((v(five)<2.6 && v(t)>0.01)?-0.1:0)
Ct t 0 1u ic=0
Rt t 0 1g
Bcore five 0 I=(v(five)>2.6)?min(1,max(0,v(t)-{pmic_ms}))*{step['core']}/max(v(five),2.6)+((v(t)>{pmic_ms} && v(t)<{pmic_ms + rail_ms})?{c['core']}*.94*.94/{rail_ms}m*(v(t)-{pmic_ms})/{rail_ms}/{eff}/max(v(five),2.6):0):0
Bthree five 0 I=(v(five)>2.7)?(min(1,max(0,(v(t)-{pmic_ms + .5})/1.2))*{step['three']}+((v(t)>{pmic_ms + .5} && v(t)<{pmic_ms + 1.7})?{c['u3']}*3.318*3.318/1.2m*min(1,max(0,(v(t)-{pmic_ms + .5})/1.2))/{eff}:0))/max(v(five),2.7):0
* U8
* la: on over u8_start, off under u8_stop, and after a stop u8_start is needed again (EN of the TPS63802, p6)
Bla 0 la I=(v(five)>{u8_start})?1-v(la):((v(five)<{u8_stop})?-v(la):0)
Cla la 0 1u ic=0
Rla la 0 1g
Bs8 0 s8 I=(v(la)>0.5)?((v(s8)<1)?1/224u*1u:0):((v(s8)>0.001)?-0.1:0)
Cs8 s8 0 1u ic=0
Rs8 s8 0 1g
B8 0 eight I=(v(s8)>0.001)?min({u8_max}*v(s8),max(0,(5.045-v(eight))*40)):0
B8in five 0 I=(v(s8)>0.001)?min({u8_max}*v(s8),max(0,(5.045-v(eight))*40))*max(v(eight),0.3)/{eff}/max(v(five),3.47):0
C8 eight 0 {c['u8']} ic=0
Bload eight 0 I=(v(eight)>4)?{step['u8_load']}:0
* U9 and what hangs on J1 and DP40. The limit is off for 5 us after the short
Bs9 0 s9 I=(v(eight)>1.8 && v(s9)<1)?1/600u*1u:0
Cs9 s9 0 1u ic=0
Rs9 s9 0 1g
Vf f 0 pwl(0 0 {fault}m 0 {fault + .0001}m 1)
Vh h 0 pwl(0 0 {fault}m 0 {fault + .0001}m 1 {fault + .005}m 1 {fault + .0051}m 0)
B9 eight acc I=min((v(h)>0.5)?200:{u9_limit},max(0,(min(v(eight),5.2*v(s9))-v(acc))/0.034))
Cacc acc 0 {4.6e-6 + accessory_uF * 1e-6} ic=0
Bacc acc 0 I=(v(acc)>1)?{accessory_A}:0
Bshort acc 0 I=(v(f)>0.5)?v(acc)/0.02:0
{extra}
.options reltol=1e-3 abstol=1e-7 method=gear
.tran 2u {end_ms}m 0 5u uic
.end"""


def attach(limit=.99, port_uF=0, device_uF=10, device_A=.5):
    """U4 turns on at 30 ms, with a capacitor behind it and a device that starts at 4 V. For the argument extra of deck()."""
    return f"""Vat at 0 pwl(0 0 30m 0 30.001m 1)
Bs4 0 s4 I=(v(at)>0.5 && v(s4)<1)?1/600u*1u:0
Cs4 s4 0 1u ic=0
Rs4 s4 0 1g
B4 eight usb I=min({limit},max(0,(min(v(eight),5.2*v(s4))-v(usb))/0.034))
Cusb usb 0 {(.1 + port_uF + device_uF) * 1e-6} ic=0
Bdev usb 0 I=(v(usb)>4)?{device_A}:0
Rdev usb 0 1k"""


# Owner decision 3 of 29 Dec, docs/fab/electrical/TABLES.md section 8 row 6: dip of +5V1 in V, time in us that it is over 330 mV. Anything worse is a new question
ACCEPTED_DROOP = (2.8, 30.)
CUTOFF = 5.9     # V, highest threshold of U8's overvoltage protection (TPS63802 8.5; typical 5.7, least 5.5). No reaction time is published
# Energy left in the coil when U8 stops: 0.57 uH at 5.75 A (TPS63802 8.3 and 8.5, highest) into FIVE1 = 11.3 uF at CUTOFF. By hand, not in the simulation.
COIL_V = (CUTOFF ** 2 + .57e-6 * 5.75 ** 2 / 11.3e-6) ** .5 - CUTOFF
RECOMMENDED, ABSOLUTE = 5.5, 6.0       # V at VIN and VOUT of U4, U5, U9 (TPS22950 7.3, 7.1). VOUT of U8: 6 V absolute too (TPS63802 8.1)
CABLE = {"plugged in directly": (.06, 20e-9), "1 m cable": (.524, 1e-6)}


# Farad left at 5 V, least: tolerance, -15 % X5R, -5 % age, the maker's small-signal curve at bias. C46, C47, C49 (CL10A226MP8NUNE) 8.2 uF together;
# C50, CC7, CU4 (CL05A106MP5NUNC) 1.03 uF each. CP27 100 nF: 24 nF, no curve of its maker at hand, taken is a Samsung 0201 of the same value.
FIVE1, FIVE1_TYPICAL, CP27, TUNED = 11.3e-6, 19e-6, .024e-6, 8.2e-6     # TUNED: the response of U8 was set to TI's plot with this value and stays as it is


def droop(spice, cable, lag=4e-6, bulk_uF=0, esr=.035, at_port=False, load="usb", c=FIVE1, volt=4.95, top=2.6, ron=.034, level=.33, cutoff=None, wind=1., low=0., ti=None, weaker=1.):
    """The test load of USB 2.0 7.2.4.1 on TYPEC2 while VBUS is already on. Returns (dip of +5V1 in V, time in us that it is over 330 mV,
    highest +5V1 in V, time in us that it is over RECOMMENDED, longest single dip in us). The time over 330 mV is the sum of all dips, as it was in the 30 us that the
    owner accepted on 29 Dec: 14.3 us and, 127 us later, 15.4 us of the model of that day.
    U4 passes everything for 5 us (typical, no maximum published) and holds its highest limit then. load="step": U8 alone, 0.1 to 1 A, "release": back. level: the time is counted under volt - level.
    top: most that U8 gives; TI's typical curve for 5 V out (TPS63802 figure 10-2) has 3.4 to 3.5 A at 5.0 V in and 4 A at 5.5 V. 4.6: with the boost limit at 5.75 A instead of 5. ron: U4.
    ti, weaker: integral time in s (4 lags if not given) and a factor on the gain.
    wind: how far the integral part can run up, in units of top. 1: it stops at the current limit. low: the same downwards, 0: it stops at no current. TI publishes neither.
    cutoff: (V, s) of U8's overvoltage protection. TI gives 5.5 to 5.9 V and no reaction time, so the time is assumed. None: no protection."""
    idle = dict(usb=.061, step=.1, release=1.)[load]
    ohm, henry = CABLE[cable]
    bulk = f"Rb {'u' if at_port else 'e'} b {esr}\nCb b 0 {bulk_uF * 1e-6} ic={volt}" if bulk_uF else ""
    device = (f"Bd u x I=v(s)*(v(u)-v(x))/0.001\nRx x y {ohm}\nLx y d {henry} ic=0\nCd d 0 10u ic=0\nRd d 0 44\nRo x 0 1meg"
              if load == "usb" else f"Bd e 0 I={'-' if load == 'release' else ''}v(s)*0.9")
    gain = TUNED / lag * weaker
    stop, watch = "1", ""
    if cutoff:      # a matched line gives half of +5V1, later by the reaction time
        stop, watch = f"(2*v(o2)>{cutoff[0]}?0:1)", f"Bo o0 0 V=v(e)\nRo1 o0 o1 1k\nTo o1 0 o2 0 z0=1k td={cutoff[1]}\nRo2 o2 0 1k"
    d = spice.run(f"""* droop of +5V1
* U8: proportional and integral part, one lag, a highest current
Bi 0 i I=((v(i)>={wind * top} && v(e)<{volt}) || (v(i)<={-low * top} && v(e)>{volt}))?0:{gain / (ti or 4 * lag)}*({volt}-v(e))*1e-3
Ci i 0 1m ic={idle}
Ri i 0 1g
Bc 0 ic I=min({top},max(0,v(i)+({volt}-v(e))*{gain}))
Rc ic 0 1
Cl ic 0 {lag / 2} ic={idle}
B8 0 e I=v(ic)*{stop}
{watch}
C8 e 0 {c} ic={volt}
Bb e 0 I={idle}
{bulk}
Vh h 0 pwl(0 0 0.02m 0 0.0201m 1 0.025m 1 0.0251m 0)
B4 e u I=min((v(h)>0.5)?200:0.99,max(0,(v(e)-v(u))/{ron}))
Cu u 0 {CP27} ic={volt}
Ru u 0 1meg
Vs s 0 pwl(0 0 0.02m 0 0.02001m 1)
{device}
.options reltol=1e-3 method=gear
.tran 0.02u 0.4m 0 0.02u uic
.end""", ("time", "e"))
    rows = [(t, v) for t, v in zip(d["time"], d["e"]) if t > 19e-6]
    step = [(b[0] - a[0], a[1]) for a, b in zip(rows, rows[1:])]
    dips = [sum(dt for dt, _ in g) for under, g in itertools.groupby(step, lambda x: x[1] < volt - level) if under]
    return round(volt - min(v for t, v in rows), 2), round(1e6 * sum(dips), 1), round(max(v for t, v in rows), 2), round(1e6 * sum(dt for dt, v in step if v > RECOMMENDED), 1), round(1e6 * max(dips, default=0), 1)


def hot_plug_faults(rows):
    """The cases that are worse than the owner accepted. rows: {name: (dip, time)}."""
    return [f"{name}: dip {dip} V, {us} us over 330 mV. Accepted are {ACCEPTED_DROOP[0]} V and {ACCEPTED_DROOP[1]:.0f} us"
            for name, (dip, us, *_) in rows.items() if not (dip <= ACCEPTED_DROOP[0] and us <= ACCEPTED_DROOP[1])]


def analyse(d, start=0.0, floor_from=None):
    t = d["time"]
    inside = [i for i, x in enumerate(t) if x >= start]
    floor = [i for i, x in enumerate(t) if x >= (floor_from if floor_from is not None else start)]
    up = next((t[i] for i in range(len(t)) if d["five"][i] >= .95 * max(d["five"])), None)
    return dict(plug_peak_A=round(max(d["vplug#branch"][i] for i in inside), 3), five_min_V=round(min(d["five"][i] for i in floor), 3),
                five_end_V=round(d["five"][-1], 3), eight_min_V=round(min(d["eight"][i] for i in floor), 3), eight_end_V=round(d["eight"][-1], 3),
                acc_end_V=round(d["acc"][-1], 3), five_up_ms=round(up * 1e3, 1))


# 4.845 V is meant at the plug, so only contacts and board copper (36 mOhm) follow. The other cases start at the source, with a 69 mOhm cable.
LOW = dict(volt=4.845, path=.036, ron=.045, limit=2.299)


def part(x):
    """Loads between idle (0) and the peak (1)."""
    return {k: IDLE[k] + x * (PEAK[k] - IDLE[k]) for k in PEAK}


FAST, SLOW = .61 * 3.82 / 2.21, .5 * .81 / 2.21
# Name: (arguments of deck, time from which the plug current and the dips are read)
CASES = {
    "start, nominal": (dict(), 1e-3),
    "start, fastest slew, 5.355 V, capacitors +20 %": (dict(volt=5.355, slew=FAST, c={k: v * 1.2 for k, v in NOMINAL.items()}, u8_start=3.83), 1e-3),
    "start, slowest slew": (dict(slew=SLOW, end_ms=60), 1e-3),
    "start, accessory with 100 uF and 0.52 A": (dict(accessory_uF=100, accessory_A=.52, u9_limit=.545), 1e-3),
    "start, then every load to its peak at 20 ms, 4.845 V, lowest limit": (dict(LOW, peak=PEAK), 1e-3),
    "start with every load at its peak from the first moment, 4.845 V, lowest limit (cannot happen: the SoC is in reset)": (dict(LOW, load=PEAK), 1e-3),
    "short on J1, board idle": (dict(short_ms=30, c=BIASED, u9_limit=.99), 30e-3),
    "short on J1, board at its peak, 4.845 V, lowest limit": (dict(LOW, peak=PEAK, short_ms=30, c=BIASED, u9_limit=.99), 30e-3),
    "short on J1, board at its peak, 5.1 V, nominal limits": (dict(volt=5.1, peak=PEAK, short_ms=30, c=BIASED), 30e-3),
    "short on J1, board at 60 % of its peak, 5.1 V, nominal limits": (dict(volt=5.1, peak=part(.6), short_ms=30, c=BIASED), 30e-3),
    "short on J1, board at 40 % of its peak, 4.845 V, lowest limit": (dict(LOW, peak=part(.4), short_ms=30, c=BIASED, u9_limit=.99), 30e-3),
    # C212682 is 150 uF +/-20 %. The loads before it are those of the board without the 0.5 A of TYPEC2
    **{f"device attached to TYPEC2, {k}, board at {x:.0%} of its peak, 4.845 V, lowest limit": (
        dict(LOW, peak=dict(part(x), u8_load=.061), c=BIASED, extra=attach(port_uF=uF)), 30e-3)
       for k, uF in (("as it is", 0), ("180 uF behind U4", 180)) for x in (.6, 1)},
    "plug pulled, board at its peak": (dict(peak=PEAK, c=BIASED, unplug_ms=30, end_ms=32), 30e-3),
    "plug pulled, board idle": (dict(c=BIASED, unplug_ms=30, end_ms=36), 30e-3),
}


# The assumed numbers that a start depends on, from one end to the other.
# PMIC: 3 start steps at most 32 ms apart (AXP313A v1.0 p18), so its first rail may come at once or late. The worst case is between 0 and 1 ms, where the
# rails of the PMIC and U3 start while U8 still charges its output, so that range has steps of 0.05 ms, and of 0.02 ms from 0.3 to 0.6. eff: the low end is the worst; 95 % gives a higher +5V. u8_max: an estimate, 2.6 A, and well to both sides of it.
# load: idle, or half of the peak at 70 % efficiency from the first moment, more than a SoC in reset takes.
# caps "low": CP26 -20 %, the ceramics on +5V by their value at 5 V, those of U8 and U3 by the charge they take up to their voltage.
# u8: (start, stop) of one U8 on +5V. Both come from the same divider R52, R53, so the highest start goes with 3.94 V, or 3.70 V if the chip has a wide
# hysteresis; the lowest start with 3.47 V. 4.09 with 3.94 V is a chip with a small hysteresis, which the data sheet allows because it gives no smallest one: it starts most often.
# An efficiency of 70 % is outside this sweep: see TABLES.md section 2f.
LOW_CAPS = dict(NOMINAL, bulk=80e-6, five=48.4e-6, u8=69e-6, u3=123e-6)
SWEEP = dict(eff=(.75,), pmic_ms=(*sorted({round(.05 * i, 2) for i in range(21)} | {round(.02 * i, 2) for i in range(15, 31)}), 1.2, 1.4, 1.6, 1.8, 2, 6, 64), u8_max=(1.7, 2.1, 2.2, 2.6, 3.2, 4), load=("idle", "half of the peak"), caps=("nominal", "low"),
             u8=((4.32, 3.94), (4.32, 3.70), (4.09, 3.94), (3.83, 3.47)))
HOLD_V = 3.94          # U8 stays on (TPS63802 EN through R52, R53, docs/WAIVERS.md). U3 needs 3.69 V, U10 3.3 V, the PMIC 3.0 V


def sweep(spice, volt=4.845, bulk_esr=.07, cap_sets=None, **only):
    """[dict(corner, dip, first_dip, starts, five, eight)] of a start at the lowest plug voltage and the lowest limit of U6. dip: lowest +5V after it has passed
    93 % of the plug voltage, None if it never does. first_dip: lowest from the first start of U8 on. starts: how often U8 starts. five, eight: at the end.
    ``only`` narrows SWEEP, ``cap_sets`` adds sets of capacitors by name."""
    rows, sets = [], {"nominal": NOMINAL, "low": LOW_CAPS} | (cap_sets or {})
    space = SWEEP | only
    for values in itertools.product(*space.values()):
        x = dict(zip(space, values))
        watt = {k: v * .8 / .7 for k, v in part(.5).items()} if x["load"] != "idle" else IDLE
        d = spice.run(deck(**dict(LOW, volt=volt, eff=x["eff"], pmic_ms=x["pmic_ms"], u8_max=x["u8_max"], load=watt, end_ms=90 if x["pmic_ms"] > 10 else 30, bulk_esr=bulk_esr,
                                  c=sets[x["caps"]], u8_start=x["u8"][0], u8_stop=x["u8"][1])), ("time", "five", "eight", "la"))
        up = next((i for i, v in enumerate(d["five"]) if v > .93 * volt), None)
        begins = [i for i, (a, b) in enumerate(zip(d["la"], d["la"][1:])) if a <= .5 < b]
        rows.append(dict(corner=x, dip=min(d["five"][up:]) if up is not None else None, first_dip=min(d["five"][begins[0]:]) if begins else None, starts=len(begins),
                         five=d["five"][-1], eight=d["eight"][-1]))
    return rows


def start_faults(rows):
    """The corners in which a start fails: +5V under what U8 needs, or +5V1 not up at the end."""
    return [f"{r['corner']}: lowest +5V {r['dip']}, end {r['five']:.2f} V, +5V1 {r['eight']:.2f} V, {r['starts']} starts of U8"
            for r in rows if r["dip"] is None or not r["dip"] >= HOLD_V or not r["eight"] > 5]


LAGS = 2e-6, 4e-6
# U8's control. TI publishes neither its gain nor its time constants. TPS63802 figures 10-24 and 10-25 (forced PWM, 3.3 V out, 0.1 to 1 A): 0.19 to 0.20 V, back in about
# 25 to 30 us, no rebound; "as TI's step" follows them. Figures 10-21 to 10-23 (MODE low, as on the board) dip 0.11 to 0.14 V, which would be a stronger control.
# "weaker": the divider passes 3.3/5 of an error at 5 V out.
CONTROL = {"lag 2 us": dict(lag=2e-6), "lag 4 us": dict(lag=4e-6), "as TI's step": dict(lag=2e-6, ti=14e-6), "as TI's step, weaker": dict(lag=2e-6, ti=14e-6, weaker=.66)}
WIND = 1., 1.5, 2.       # assumed: TI names no bound for the integral part
# The same downwards, in units of -top, assumed too. It decides whether +5V1 dips a second time after the overshoot. TPS63802 9.4.2 stops switching when the demand
# falls under the skip threshold, but names no lowest demand; 9.4.1.1 has negative targets in forced PWM. The releases on p25 show no second dip, and neither does
# "as TI's step" there without a bound, so they prove no bound. "lag 4 us" shows one of 0.15 V: that control is slower than TI's plots.
UNWIND = 0., .25, .5, 1.     # lower bound 0, -0.25, -0.5, -1 times the limit, assumed: TI states none
SPREAD = [dict(c=c, volt=volt, top=top, ron=ron) for c in (FIVE1, FIVE1_TYPICAL) for volt in (4.95, 5.2) for top in (2.1, 3.5, 4.6) for ron in (.028, .034)]     # ron: .034 typical at 25 C, .028 assumed for a cold or good part
DROOP = {"as it is": {}, "120 uF, 35 mOhm on +5V1": dict(bulk_uF=120), "120 uF, 35 mOhm behind U4": dict(bulk_uF=120, at_port=True)}


def solve(spice, name):
    kwargs, start = CASES[name]
    d = spice.run(deck(**kwargs), ("time", "five", "eight", "acc", "vplug#branch"))
    if start < 5e-3:
        out = analyse(d, start, floor_from=max(d["time"]) - 2e-3)
        rows = [(x, v, i) for x, v, i in zip(d["time"], d["five"], d["vplug#branch"]) if x >= start]
        up = out["five_up_ms"] / 1e3
        out["ramp_A"] = round(max(i for x, v, i in rows if v < 3.4 and x < up), 3)
        out["dip_V"] = round(min(v for x, v, i in rows if x > up), 3)
        out["over_2A_ms"] = round(1e3 * sum(b[0] - a[0] for a, b in zip(rows, rows[1:]) if a[2] > 2), 2)
        out["after_peak_min_V"] = round(min(v for x, v in zip(d["time"], d["five"]) if x > 15e-3), 3) if kwargs.get("peak") else None
        return out
    out = analyse(d, start)
    out["below_3V47_after_ms"] = next((round((x - start) * 1e3, 2) for x, v in zip(d["time"], d["five"]) if x >= start and v < 3.47), None)
    out["eight_back_ms"] = None
    low = [x for x, v in zip(d["time"], d["eight"]) if x >= start and v < 4.75]
    if low:
        out["eight_back_ms"] = round((low[-1] - start) * 1e3, 2) if d["eight"][-1] >= 4.75 else "never"
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--library")
    parser.add_argument("--json")
    args = parser.parse_args()
    spice = Spice(args.library)
    result = {name: solve(spice, name) for name in CASES}
    for name, row in result.items():
        print(name + ": " + ", ".join(f"{k} {v}" for k, v in row.items()))
    built = {}
    for cable in CABLE:
        for name, kw in DROOP.items():
            some = SPREAD if not kw else [{}]
            for wind, low in itertools.product(WIND, UNWIND) if not kw else ((1., 0.),):
                sets = {"": CONTROL} if kw else {" with the controls that follow TI's step": {k: v for k, v in CONTROL.items() if k.startswith("as TI")},
                                                 " with the harsher controls": {k: v for k, v in CONTROL.items() if not k.startswith("as TI")}}
                print(f"USB hot-plug, {cable}, {name}, integral part from {0 - low:g} to {wind:g} times the limit (assumed, TI states no bound):")
                for said, controls in sets.items():
                    got = [droop(spice, cable, wind=wind, low=low, **control, **kw, **x) for control in controls.values() for x in some if not low or x["ron"] == .028]      # ron moves the dip, and that is the same for every bound
                    volts, times, peaks, highs, single = zip(*got)
                    if not kw:      # row 6 is judged by the worst of CONTROL, WIND and UNWIND: nobody can prove a better one
                        worst = built.get(f"USB hot-plug, {cable}", (0., 0.))
                        built[f"USB hot-plug, {cable}"] = max(worst[0], *volts), max(worst[1], *times)
                    print(f" {said} dip {min(volts)} to {max(volts)} V, over 330 mV for {min(times)} to {max(times)} us as the sum of all dips, the longest single one {max(single)} us; "
                          f"up to {max(peaks)} V without U8's overvoltage protection, over {RECOMMENDED} V for at most {max(highs)} us")
                if not kw and not low:
                    peak = max(droop(spice, cable, wind=wind, cutoff=(CUTOFF, 1e-6), **control, **x)[2] for control in CONTROL.values() for x in some if x["volt"] == 5.2 and x["ron"] == .028)
                    print(f"  up to {peak} V if U8 stops 1 us (assumed) after {CUTOFF} V; its coil then adds up to {COIL_V:.2f} V. Absolute maximum {ABSOLUTE} V: not provable, no pass")
    print("The harsher controls do not follow TI: at TI's step of 0.1 to 1 A \"lag 4 us\" dips 0.42 V, TI's plot about 0.20 V (TPS63802 figures 10-24 and 10-25); "
          "\"lag 2 us\" dips 0.21 V and is back in 17 us, TI's plot in about 25 to 30. They stay in the judgement, "
          "because those plots are at 3.3 V out and of one chip, and this board has 5 V.")
    rows = sweep(spice)
    for name in SWEEP["caps"]:
        some = [r for r in rows if r["corner"]["caps"] == name and r["dip"] is not None]
        worst = min(some, key=lambda r: r["dip"])
        print(f"start, {len(some)} corners, capacitors {name}, 4.845 V, lowest limit: +5V never under {worst['dip']:.2f} V once it has passed 93 % ({worst['corner']}), {HOLD_V} V needed; "
              f"from the first start of U8 never under {min(r['first_dip'] for r in some):.2f} V; up to {max(r['starts'] for r in some)} starts of U8; +5V1 ends at {min(r['eight'] for r in some):.2f} V or more")
    if args.json:
        with open(args.json, "w") as f:
            json.dump(dict(parts=PARTS, cases=result), f, indent=1)
    bad = hot_plug_faults(built) + start_faults(rows)
    if bad:
        raise SystemExit("\n".join(["FAIL", *bad]))


if __name__ == "__main__":
    main()
