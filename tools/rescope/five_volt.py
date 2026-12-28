"""The regulated 5 V of the USB1 and HDMI switches (U8, net +5V1), the margin of the input eFuse, and the budget for J1 and DP40.

    python tools/rescope/five_volt.py

Sources: TI TPS63802 SLVSEU9D (page numbers below), TI TPS259470 SLVSFC9C, TI TPS22950 SLVSFJ2B.
The model is DC with every load at its peak. Nothing here is measured.
"""
from itertools import product

FB_V, FB_ACC = .5, .01                    # p6, 1 % in PWM
R50, R51, R_TOL = 90.9e3, 10e3, .001 + 25e-6 * 60  # 0.1 %, 25 ppm/K over 60 K
FB_A = 100e-9                             # p6, largest FB bias current, either sign
REGULATION = .003 + .001                  # p7, typical line and load regulation
PFM = .015                                # p23 Fig 10-12, highest rise at light load
R52, R53, EN_TOL = 27e3, 10e3, .01 + 200e-6 * 60
EN_ON, EN_OFF, EN_A = (1.07, 1.13), (.97, 1.03), .2e-6  # p6
# p23 Fig 10-10, VO = 5.2 V, 1 A, MODE low, typical, read off the plot. There is no curve for 5 V out at our 0.57 A.
EFFICIENCY = ((4.7, .930), (4.8, .932), (5.0, .934), (5.2, .936))
# Our planning value. At 3.3 V out the same part loses about one point from 1 A to 0.5 A (Fig 10-7). The rest is for the inductor, 26 mOhm
# against 7.6 in TI's test, and for heat. TI gives no minimum.
PLANNING = .90
USB_A, HDMI_A = .5055, .0605 + .00062     # device, bleeder R49, DDC pull-ups, HDMI sink
EFUSE_MIN_A, EFUSE_OHM = 2.299, .045
SWITCH_OHM = .054
BOARD_W = 5.77 / .8                       # 1008 MHz, every load at its peak, docs/fab/electrical/CHANGES.md
# Copper of m1/best2 of 28 Dec at 85 C, plus 25 mOhm of contacts: plug to +5V, +5V to U4, +5V to the PMIC. U8 is taken at U4.
CONTACT_OHM, COPPER_OHM, TO_U8_OHM, TO_PMIC_OHM = .0250, .0110, .0098, .0192
PATH_OHM = CONTACT_OHM + COPPER_OHM


def divider(low, ohm_top, ohm_bottom, tol, amps, sign):
    ratio = ohm_top / ohm_bottom * ((1 + tol) / (1 - tol)) ** sign
    return low * (1 + ratio) + sign * amps * ohm_top


def output():
    """(lowest under load, nominal, highest at light load) of +5V1 at U8."""
    return (divider(FB_V * (1 - FB_ACC), R50, R51, R_TOL, FB_A, -1) * (1 - REGULATION), FB_V * (1 + R50 / R51),
            divider(FB_V * (1 + FB_ACC), R50, R51, R_TOL, FB_A, 1) * (1 + PFM))


def enable():
    """((lowest, highest) start, (lowest, highest) stop) on +5V."""
    return tuple(tuple(divider(v, R52, R53, EN_TOL, EN_A, s) for v, s in zip(pair, (-1, 1))) for pair in (EN_ON, EN_OFF))


def efficiency(volts):
    v = min(max(volts, EFFICIENCY[0][0]), EFFICIENCY[-1][0])
    for (a, x), (b, y) in zip(EFFICIENCY, EFFICIENCY[1:]):
        if v <= b:
            return x + (y - x) * (v - a) / (b - a)


def u8_input(volts, eta=None, out=None, usb=USB_A):
    """Input current of U8 at a voltage on its pin 10. The output is a constant load, so less voltage takes more current."""
    return (usb + HDMI_A) * (out or output()[1]) / (volts * (eta or efficiency(volts)))


def solve(plug, extra=0., eta=PLANNING, usb=USB_A):
    """Current and voltages with ``extra`` ampere on the header and the FPC together."""
    amps = 2.
    for _ in range(300):
        rail = plug - amps * (EFUSE_OHM + PATH_OHM)
        at_u8, at_pmic = (rail - amps * r for r in (TO_U8_OHM, TO_PMIC_OHM))
        if at_pmic < 3:
            return None
        amps += .5 * (u8_input(at_u8, eta, usb=usb) + BOARD_W / at_pmic + extra - amps)
    return dict(input_A=amps, rail_V=rail, u8_V=at_u8, margin_A=EFUSE_MIN_A - amps)


def spare(plug, eta=PLANNING, usb=USB_A):
    """Ampere left for J1 and DP40 together before the lowest eFuse limit."""
    lo, hi = -1., 2.
    for _ in range(50):
        mid = (lo + hi) / 2
        row = solve(plug, mid, eta, usb)
        lo, hi = (mid, hi) if row and row["margin_A"] >= 0 else (lo, mid)
    return lo


if __name__ == "__main__":
    low, nominal, high = output()
    print(f"+5V1 {low:.3f} V under load, {nominal:.3f} nominal, {high:.3f} at light load")
    on, off = enable()
    print(f"U8 starts at {on[0]:.2f}-{on[1]:.2f} V on +5V and stops at {off[0]:.2f}-{off[1]:.2f} V")
    for v in (4.7, 4.8, 4.9, 5., 5.1, 5.2):
        print(f"U8 at {v:.1f} V in: {u8_input(v):.3f} A at {efficiency(v):.1%} (data sheet, typical), {u8_input(v, PLANNING):.3f} A at {PLANNING:.0%}")
    for v, eta in product((4.75, 4.845, 5., 5.1), (.93, PLANNING)):
        r = solve(v, eta=eta)
        print(f"plug {v:.3f} V, {eta:.0%}: {r['input_A']:.3f} A, +5V {r['rail_V']:.3f} V, U8 in {r['u8_V']:.3f} V, {r['margin_A']:+.3f} A to the lowest "
              f"eFuse limit, spare for J1 and DP40 {spare(v, eta):.2f} A, {spare(v, eta, 0):.2f} A with nothing on TYPEC2")
