"""The regulated 5 V of TYPEC2, HDMI, J1 and the header DP40 (U8, net +5V1), the margin of the input eFuse, and the power budget of the accessories.

    python tools/rescope/five_volt.py

Sources: TI TPS63802 SLVSEU9D (page numbers below), TI TPS259470 SLVSFC9C, TI TPS22950 SLVSFJ2B.
The model is DC with every load at its peak. Nothing here is measured.
"""
from itertools import product
from math import ceil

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
PORT_A, BLEEDER_A = .5, .0055             # device on TYPEC2; a reserve. R49 took 5.5 mA as 1k, it is 100k now (0.05 mA)
USB_A, HDMI_A = PORT_A + BLEEDER_A, .0605 + .00062  # with the DDC pull-ups and the HDMI sink
# 3.3 V pins of J1 and DP40, through U3 (Silergy AN_SY8089/A Rev 0.9A). 80 % is our planning value, as for the whole board below. p5 shows 94 to
# 96 % typical for 5 V to 3.3 V. 3.401 V is the highest output with R40/R41, the 2 % reference, 60 K and the bias current of FB.
BUCK_V, BUCK_ETA = 3.401, .80
BUCK_A, BOARD_3V3_A = 2., .5656           # p1, continuous. Load of the board itself: +3V3 of dc_drop in rea/critical.json
ACC_A = .52                               # largest load on the 5 V pins of J1 and DP40 together, net ACC_5V: the budget at the lowest plug voltage, under U9's lowest limit
U8_LIMIT_A = 1.                           # highest load in TI's typical curves at 5.2 V out, p23 and p24. TI guarantees no value at 5 V
MARGIN_A = .02                            # least margin of the budget to the lowest eFuse limit
EFUSE_MIN_A, EFUSE_OHM = 2.299, .045
SWITCH_OHM = .054
# 1008 MHz, planned for all rails together, TABLES.md 1c. Not the sum of the maxima in 1a. It counts +3V3 at 3.318 V. The loads take the same current at
# another nominal voltage, so a new divider changes the power by itself
BUCK_NOMINAL_V = .6 * (1 + 45.3 / 10)
USEFUL_W = 5.77 + BOARD_3V3_A * (BUCK_NOMINAL_V - 3.318)
BOARD_W = USEFUL_W / .8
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


def high_under_load():
    """Highest +5V1 in PWM. The direction of the line and load regulation is not given, so it counts here as it does in the lowest value."""
    return divider(FB_V * (1 + FB_ACC), R50, R51, R_TOL, FB_A, 1) * (1 + REGULATION)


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


def accessory_W(usb=0., pins_3V3=0., eta=PLANNING):
    """Power at +5V for ampere on TYPEC2 and the 5 V pins of J1 and DP40 (all through U8), and on the 3.3 V pins of both."""
    return usb * output()[1] / eta + pins_3V3 * BUCK_V / BUCK_ETA


def solve(plug, watts=None, eta=PLANNING, board=None):
    """Current and voltages with every load of the board at its peak, HDMI connected, and accessories that take ``watts`` at +5V.
    Without ``watts`` it is a 0.5 A device on TYPEC2 alone. ``board``: W into the PMIC and U3, else the planned peak."""
    watts, board = accessory_W(PORT_A, eta=eta) if watts is None else watts, BOARD_W if board is None else board
    amps = 2.
    for _ in range(300):
        rail = plug - amps * (EFUSE_OHM + PATH_OHM)
        at_u8, at_pmic = (rail - amps * r for r in (TO_U8_OHM, TO_PMIC_OHM))
        if at_pmic < 3:
            return None
        amps += .5 * (u8_input(at_u8, eta, usb=BLEEDER_A) + (board + max(watts, 0)) / at_pmic - amps)
    return dict(input_A=amps, rail_V=rail, u8_V=at_u8, margin_A=EFUSE_MIN_A - amps)


def rail_input_A(volts, watts, eta=PLANNING):
    """Input current for a voltage on +5V at U6. Unlike solve() it has U8 at its highest output: a budget counted in ampere at the nominal
    output then takes more power, as HDMI does."""
    amps, high = 2., high_under_load()
    watts *= high / output()[1]
    for _ in range(300):
        amps += .5 * (u8_input(volts - amps * TO_U8_OHM, eta, high, BLEEDER_A) + (BOARD_W + watts) / (volts - amps * TO_PMIC_OHM) - amps)
    return amps


def rail_need_V(watts, eta=PLANNING):
    """Lowest voltage on +5V at U6, rounded up to mV, at which the board and accessories of ``watts`` stay at or under the lowest eFuse limit."""
    low, high = 4., 5.5
    while high - low > 1e-5:
        mid = (low + high) / 2
        low, high = (low, mid) if rail_input_A(mid, watts, eta) <= EFUSE_MIN_A else (mid, high)
    return ceil(high * 1000) / 1000


def u8_load_A(watts, eta=PLANNING):
    """Output current of U8 with the whole budget on its accessories, HDMI connected."""
    return watts / accessory_W(1., eta=eta) + BLEEDER_A + HDMI_A


def u8_stress(amps, volts, eta=PLANNING):
    """(loss in U8 and L3 in W, peak current of L3 in A) in boost at a voltage on pin 10. Peak: p18 Eq 1 and 2 at the highest output voltage,
    with 0.37 uH (p5) and 2.1 MHz (p7)."""
    high = output()[2]
    duty = max(0., 1 - volts / high)
    return amps * output()[1] * (1 / eta - 1), amps / (eta * (1 - duty)) + volts * duty / (2 * 2.1e6 * .37e-6)


def budget_W(plug, eta=PLANNING):
    """Power at +5V for TYPEC2, J1 and DP40 together, in steps of 0.1 W, that leaves MARGIN_A to the lowest eFuse limit."""
    steps = 0
    while (row := solve(plug, (steps + 1) / 10, eta)) and row["margin_A"] >= MARGIN_A:
        steps += 1
    return steps / 10


def acc_5V_A(plug):
    """Largest load on the 5 V pins of J1 and DP40 together at a plug voltage: the budget, and never more than U9 surely carries."""
    return min(ACC_A, budget_W(plug) / accessory_W(1.))


def acc_beside_A(plug=4.845):
    """What the budget leaves J1 and DP40 at the lowest plug voltage beside 0.5 A on TYPEC2, rounded down to mA."""
    return int(1000 * (budget_W(plug) - accessory_W(PORT_A)) / accessory_W(1.)) / 1000


def usb_beside_acc_A(plug=4.845):
    """What the budget leaves TYPEC2 at the lowest plug voltage beside the largest load of J1 and DP40, rounded down to mA."""
    return max(0, int(1000 * (budget_W(plug) / accessory_W(1.) - ACC_A))) / 1000


if __name__ == "__main__":
    low, nominal, high = output()
    print(f"+5V1 {low:.3f} V under load, {nominal:.3f} nominal, {high:.3f} at light load")
    on, off = enable()
    print(f"U8 starts at {on[0]:.2f}-{on[1]:.2f} V on +5V and stops at {off[0]:.2f}-{off[1]:.2f} V")
    for v in (4.7, 4.8, 4.9, 5., 5.1, 5.2):
        print(f"U8 at {v:.1f} V in: {u8_input(v):.3f} A at {efficiency(v):.1%} (data sheet, typical), {u8_input(v, PLANNING):.3f} A at {PLANNING:.0%}")
    for v, eta in product((4.75, 4.845, 5., 5.1), (.93, PLANNING)):
        r = solve(v, eta=eta)
        print(f"plug {v:.3f} V, {eta:.0%}, 0.5 A on TYPEC2: {r['input_A']:.3f} A, +5V {r['rail_V']:.3f} V, U8 in {r['u8_V']:.3f} V, "
              f"{r['margin_A']:+.3f} A to the lowest eFuse limit")
    print(f"1 A is {accessory_W(1):.2f} W on TYPEC2 or a 5 V pin of J1 or DP40, {accessory_W(pins_3V3=1):.2f} W on a 3.3 V pin")
    for v in (4.75, 4.845, 5., 5.1):
        w = budget_W(v)
        left = max(w - accessory_W(PORT_A), 0)
        out, (loss, peak) = u8_load_A(w), u8_stress(u8_load_A(w), on[1])
        print(f"plug {v:.3f} V, all of it through U8: {out:.3f} A out of U8, {loss:.2f} W lost, L3 peak {peak:.2f} A")
        print(f"plug {v:.3f} V: budget {w:.1f} W, margin {solve(v, w)['margin_A']:.3f} A. Alone: {w / accessory_W(1):.2f} A by the budget and {acc_5V_A(v):.2f} A by U9 on "
              f"J1 and DP40 5 V together, which leaves {max(0, w - accessory_W(acc_5V_A(v))):.2f} W for TYPEC2 or 3.3 V pins. {w / accessory_W(pins_3V3=1):.2f} A on 3.3 V pins. Beside 0.5 A on TYPEC2: "
              f"{left:.2f} W, {left / accessory_W(1):.2f} A at J1 or DP40 5 V or {left / accessory_W(pins_3V3=1):.2f} A at 3.3 V")
    print(f"U3 has {BUCK_A - BOARD_3V3_A:.2f} A left for the 3.3 V pins")
