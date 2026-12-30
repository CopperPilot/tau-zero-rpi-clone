"""Lock down both ends of moved resistors and the routed SD and startup paths."""
import argparse
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from math import dist, log
from pathlib import Path

from rea_hardware import rail_islands, route_paths, routing
from rea_hardware.gates import ddr, local_power

if __package__:
    from . import kicad_time
else:
    import kicad_time

kicad_time.use()

BOARD = Path(__file__).resolve().parents[2] / "hardware/tau-zero-rpi-clone.kicad_pcb"

# Pin pairs are physical contacts. A good pull-up branch does not excuse
# a missing receiver. The entire board must still reach zero opens.
CONTACTS = {
    "L2.2": ["R20.1", "R4.1", "R5.1", "R6.1", "R23.1", "RC1.1", "U61.3", "R38.1", "TF1.4", "CC6.1", "Q2.2", "J1.9", "TP3.1"],
    "U2.12": ["RH13.1", "RH14.1", "R42.2", "RC3.1", "CS16.1", "CS17.1", "CS18.1", "CS19.1", "TP4.1"],
    # U1.A16, B18 and C18 are 1.8 V pins: reset and PMIC I2C pull up to ALDO1, not VCC_IO.
    "U2.15": ["RS7.1", "RP5.1", "RP7.1", "TP5.1", "U10.4", "R56.1"],
    "U10.1": ["U10.2", "U1.D18", "U1.H17", "U1.H20", "C56.1", "C57.1", "R55.1"],
    "U1.K14": ["U1.K15", "RD5.2", "R49.2", "R56.2", "DP40.6", "D2.1", "CC5.2", "CC6.2", "C3.2", "RH15.2",
               "R19.1", "ED9.3", "ED9.8", "J1.8", "J1.13", "J1.22", "CE1.2", "C44.2", "SW1.2", "SW2.2",
               "CS16.2", "CS17.2", "CS18.2", "CS19.2", "CS20.2", "TP10.1", "TP11.1", "TP12.1", "TP16.1"],
    "DP40.2": ["C3.1"],
    "U8.6": ["U9.B1", "U9.A1"],
    "U9.B2": ["J1.1", "J1.12", "J1.23", "C52.1", "DP40.2", "DP40.4", "C3.1"],
    "U6.6": ["C40.1", "C44.1", "U3.4", "TP2.1", "U10.6"],
    "U6.7": ["CE1.1"],
    "U1.A16": ["SW1.1"],
    "U1.B17": ["SW2.1"],
    "U2.14": ["TP13.1"],
    "LP1.2": ["TP8.1"],
    "LP2.2": ["TP7.1"],
    "LP3.2": ["TP6.1"],
    "DP40.8": ["TP14.1"],
    "DP40.10": ["TP15.1"],
    "UD1.M8": ["TP9.1"],
    # 1 nF at KEYADC, H616 guide s1.3.2. It gives no distance and the part works at a few kHz: only the joint is checked. Its leg counts in the 95 mm of the net
    "U1.L18": ["CS20.1"],
    "TF1.3": ["ED10.2"],
    "TF1.9": ["U1.K2", "ED10.4", "RC3.2"],
}
# A capacitor on the right net can still sit anywhere on the board. Centre to centre of its land and the pin it serves.
# 3 mm is the limit of board.decoupling for a high-frequency capacitor (rea_hardware.decap). No datasheet gives a number.
NEAR_MM = 3.
NEAR = {
    "VCC_USB, VCC_PC, VCC_PI and VCC_EPHY, one 100 nF each": (("U1.M18", "U1.F5", "U1.J6", "U1.E18"),
                                                              ("CS16.1", "CS17.1", "CS18.1", "CS19.1")),
    # The input capacitance of U3 is held by value and place, whatever the part is called: converter_caps.py, 22 uF within 3 mm of U3.4
    "eFuse slew rate capacitor": (("U6.7",), ("CE1.1",)),
    "output capacitor at J1": (("J1.1",), ("C52.1",)),
    "sleep clock supply after RW22": (("Y3.2",), ("CW27.1",)),
    "input capacitor of U10": (("U10.6",), ("C55.1",)),
    "output capacitor of U10": (("U10.1",), ("C56.1",)),
    # H616 design guide V1.0 s1.4.1 asks for 100 nF at the pin of VCC-PLL, without a number. On D it was 9.5 mm away until base_d23
    "100 nF at VCC_PLL": (("U1.D12",), ("CS13.1",)),
    # One capacitor for both balls, so each has its own row.
    "AVCC capacitor at U1.H17": (("U1.H17",), ("C57.1",)),
    "AVCC capacitor at U1.D18": (("U1.D18",), ("C57.1",)),
    # H616 design guide V1.0 p9: at least 10 uF "close to the pins" of VCC-DRAM. L11 is the middle one of the five balls L9 to L13, 1.3 mm from the last
    "10 uF at VCC-DRAM of the SoC": (("U1.L11",), ("CS21.1",)),
    # TI TPS25947 SLVSFC9C p62: 0.1 uF or more between IN and GND, closest to them. p63: 1 uF or more between OUT and GND, close to the OUT pins
    "input capacitor of U6": (("U6.5",), ("C58.1",)),
    "output capacitor of U6": (("U6.6",), ("C59.1",)),
    # H616 design guide V1.0 p8 draws it at RESET. SW1 is where a finger brings the charge in
    "clamp at the reset button": (("SW1.1",), ("ED16.1",)),
}
# Rail assignments of the schematic change set. A pull-up on 3.3 V would overdrive the 1.8 V pins.
RAILS = {
    "+1V8": {"RS7.1", "RP5.1", "RP7.1", "U2.15", "U10.4", "R56.1"},
    "+1V8_AVCC": {"U10.1", "U10.2", "U1.D18", "U1.H17", "U1.H20", "C57.1"},
    "+5V": {"U10.6", "C55.1"},
    "+3V3_VCC_IO": {"RS9.1", "R42.2", "U1.D10", "U1.E18", "U1.F5", "U1.J6", "U1.M18", "U2.12"},
    "+5V1": {"U9.B1", "U9.A1"},
    "ACC_5V": {"U9.B2", "J1.1", "J1.12", "J1.23", "DP40.2", "DP40.4"},
    "+3V3": {"J1.9"},
    "GND": {f"J1.{n}" for n in (2, 7, 8, 10, 13, 19, 21, 22, 24)},
}
# Ethernet, line audio and composite video are dropped. Their pins and the freed contacts stay open.
UNUSED = {"U1.A19", "U1.A20", "U1.B19", "U1.B20", "U1.B21", "U1.G19", "U1.G20", "U1.J21", "J1.11", "J1.20",
          "ED17.4", "ED17.5"}
# Longest legs in mm, traversed barrels included. Until 29 Dec these were lengths of the 84fc3205 layout. Each now has a requirement, net by net in
# docs/fab/electrical/BRANCHES.md. Changed ones are drafts there until docs/WAIVERS.md accepts them.
OUTLINE_MM = 95.   # our own cap: 65 + 30 mm, two sides of the board, stops a detour. What the sources ask of these nets is NET_PF, and allows more
STORAGE_MM = 50.8  # our own cap for SPI NOR, SD and SDIO, 2000 mil. The clock and data track of 50.8 mm take 0.7 ns of the 20 ns of H616 data sheet table 5-11
DATA_MM = 7.       # series resistors of the SD and SDIO data lines and CMD: 0 to 7 mm of track from the contact of TF1 or UW1 is the range that was calculated (TABLES.md 2g)
SERIES_MM = 7.62   # Allwinner H616 Hardware Design Guide V1.0 s2.9: 300 mil from U1 to the resistor in a card clock
SDIO_OFF_MM = 12.7 # data and CMD of the radio against its clock: 500 mil, the guide's figure for the card on the same controller. Aim 1.27 mm (s2.10)
CARD_OFF_MM = 12.7 # D0 to D3 of the card against its clock: s2.9 again, waiver 8
CMD_OFF_MM = 17.5  # CMD of the card: no figure in the guide, 120 ps of waiver 8 at 6.85 ps/mm. tools/test_sd_protection_6l.py measures both in ps too
THROUGH = {("U1.D1", "R38.2"): "U61.1", ("U1.F19", "RH13.2"): "Q4.1"}
# REA v380 resolves the eFuse enable polygon lands. Keep all
# three contacts on each flex signal in the refill and length checks.
# Data lines and CMD of the card and the radio: contact, near and far side of the series resistor, U1
SERIES = [("TF1.7", "RS10.1", "RS10.2", "U1.J3"), ("TF1.8", "RS11.1", "RS11.2", "U1.J2"), ("TF1.1", "RS12.1", "RS12.2", "U1.L3"),
          ("TF1.2", "RS13.1", "RS13.2", "U1.L2"), ("TF1.3", "RS14.1", "RS14.2", "U1.K3"),
          ("UW1.18", "RW11.1", "RW11.2", "U1.C6"), ("UW1.19", "RW12.1", "RW12.2", "U1.B5"), ("UW1.14", "RW13.1", "RW13.2", "U1.C5"),
          ("UW1.15", "RW14.1", "RW14.2", "U1.B7"), ("UW1.16", "RW15.1", "RW15.2", "U1.C7")]
SIGNAL_PATHS = {
    ("U1.L18", "ED17.2"): OUTLINE_MM, ("U1.L18", "J1.14"): OUTLINE_MM, ("ED17.2", "J1.14"): 11.,
    ("U6.1", "RE1.1"): 9.,
}
ROUTES = [
    # Static, open drain or slow lines
    ("U1.G3", "R7.1", OUTLINE_MM), ("U1.H4", "DP40.15", OUTLINE_MM), ("U1.G4", "DP40.5", OUTLINE_MM), ("RC4.2", "DP40.5", OUTLINE_MM),
    ("U1.B3", "UW1.41", OUTLINE_MM), ("U1.B3", "R5.2", OUTLINE_MM), ("UW1.41", "R5.2", OUTLINE_MM), ("U1.A4", "UW1.43", OUTLINE_MM),
    ("U1.B4", "UW1.42", OUTLINE_MM), ("U1.C4", "R6.2", OUTLINE_MM), ("U1.C4", "UW1.44", OUTLINE_MM), ("R6.2", "UW1.44", OUTLINE_MM),
    ("U1.A2", "UW1.12", OUTLINE_MM), ("U1.B8", "UW1.7", OUTLINE_MM), ("U1.A8", "UW1.13", OUTLINE_MM), ("U1.B14", "DP40.24", OUTLINE_MM),
    ("U1.A12", "DP40.26", OUTLINE_MM), ("U1.C2", "J1.16", OUTLINE_MM), ("U1.F2", "DP40.31", OUTLINE_MM), ("U1.L6", "DP40.16", OUTLINE_MM),
    ("U1.K6", "DP40.29", OUTLINE_MM), ("U1.A14", "DP40.37", OUTLINE_MM), ("U1.L5", "DP40.27", OUTLINE_MM), ("U1.E5", "DP40.32", OUTLINE_MM),
    ("U1.E4", "DP40.40", OUTLINE_MM), ("U1.D4", "DP40.12", OUTLINE_MM), ("U1.D5", "DP40.28", OUTLINE_MM), ("U1.B12", "DP40.19", OUTLINE_MM),
    ("U1.K4", "DP40.7", OUTLINE_MM), ("U1.H5", "DP40.22", OUTLINE_MM), ("U1.D3", "R19.2", OUTLINE_MM), ("U1.E2", "R20.2", OUTLINE_MM),
    ("U1.F1", "R42.1", OUTLINE_MM), ("D2.2", "R7.2", OUTLINE_MM), ("U1.C18", "RP5.2", OUTLINE_MM), ("U1.C18", "U2.6", OUTLINE_MM),
    ("U1.B18", "U2.5", OUTLINE_MM), ("U1.B18", "RP7.2", OUTLINE_MM), ("U1.F19", "Q4.1", OUTLINE_MM), ("U1.F19", "RH13.2", OUTLINE_MM),
    ("Q4.1", "RH13.2", OUTLINE_MM), ("U1.G18", "RH15.1", OUTLINE_MM), ("U1.G18", "RH3.1", OUTLINE_MM), ("RH15.1", "RH3.1", OUTLINE_MM),
    ("U1.G17", "RH6.1", OUTLINE_MM), ("U7.9", "Q2.1", OUTLINE_MM), ("Q2.1", "RP3.2", OUTLINE_MM), ("Q2.3", "U4.A1", OUTLINE_MM),
    ("Q2.3", "R44.1", OUTLINE_MM), ("R44.1", "U4.A1", OUTLINE_MM), ("TF1.9", "CC2.1", OUTLINE_MM), ("U2.14", "J1.18", OUTLINE_MM),
    ("U2.14", "ED17.1", OUTLINE_MM), ("U1.D16", "R8.2", OUTLINE_MM),
    ("R8.1", "DP40.8", OUTLINE_MM), ("U1.B17", "RS9.2", OUTLINE_MM), ("U1.B17", "TP1.1", OUTLINE_MM), ("RS9.2", "TP1.1", OUTLINE_MM),
    # The rest of the header and J1 signals, in no list before 29 Dec. USB2 and USB3 are in the profile of the pairs
    ("U1.E6", "DP40.3", OUTLINE_MM), ("U1.E6", "RC5.2", OUTLINE_MM), ("U1.D15", "R9.2", OUTLINE_MM), ("R9.1", "DP40.10", OUTLINE_MM),
    ("U1.B15", "DP40.11", OUTLINE_MM), ("U1.C15", "DP40.13", OUTLINE_MM), ("U1.H1", "DP40.18", OUTLINE_MM), ("U1.C13", "DP40.21", OUTLINE_MM),
    ("U1.C14", "DP40.23", OUTLINE_MM), ("U1.K5", "DP40.33", OUTLINE_MM), ("U1.G6", "DP40.35", OUTLINE_MM), ("U1.G2", "DP40.36", OUTLINE_MM),
    ("U1.G5", "DP40.38", OUTLINE_MM), ("U1.H2", "J1.15", OUTLINE_MM), ("U1.B13", "J1.17", OUTLINE_MM),
    # Reset: the lengths of Kononenko's H616 board, which boots. U1 to the series resistor 37.4, to the pull-up 11.1, resistor to capacitor 30.8 mm.
    # It has 4.2 mm from the resistor to the PMIC, so the 7 mm stay
    ("U2.13", "RS1.2", 7.), ("RS1.1", "CS3.1", 30.8), ("U1.A16", "RS1.1", 37.4), ("U1.A16", "RS7.2", 11.1),
    # SPI NOR, SD card and SDIO
    ("U1.B1", "U61.6", STORAGE_MM), ("U1.C1", "U61.5", STORAGE_MM), ("U1.D1", "U61.1", STORAGE_MM), ("U1.D2", "U61.2", STORAGE_MM),
    ("U1.D1", "R38.2", STORAGE_MM), ("U61.1", "R38.2", STORAGE_MM), ("U1.K3", "RC1.2", STORAGE_MM),
    ("RS4.1", "ED10.1", STORAGE_MM), ("R33.1", "UW1.17", STORAGE_MM),
    *((side, u1, STORAGE_MM) for _, _, side, u1 in SERIES), *((far, side, DATA_MM) for far, side, _, _ in SERIES),
    # Series resistor of the SDIO clock
    ("U1.A6", "R33.2", SERIES_MM),
    # Clamp of the SD clock beside the slot, as those of the data lines. It was 25 mm when the clamp sat at U1
    ("ED10.1", "TF1.5", 8.),
    # Places: a clamp, capacitor or resistor belongs beside its pin, and no source gives a wider distance. These are the old values
    ("C12.1", "U1.D7", 3.), ("J1.3", "ED15.1", 8.5), ("J1.4", "ED15.2", 8.5), ("ED17.1", "J1.18", 12.), ("TF1.7", "ED9.1", 5.),
    ("TF1.8", "ED9.2", 7.), ("TF1.1", "ED9.4", 8.), ("TF1.2", "ED9.5", 6.), ("TF1.4", "CC5.1", 2.5), ("D2.1", "TF1.11", 2.5), ("D1.2", "R4.2", 3.5),
    # The filter of the PMIC key input
    ("U2.14", "CP13.1", 19.), ("U2.14", "CP14.1", 21.5),
    ("U61.2", "R23.2", 2.), ("U1.L15", "RD5.1", 2.8), ("U1.K1", "RS4.2", 3.5), ("U1.A16", "CS3.1", 8.),
]
# Supply ends of pull-ups and of a write-protect pin. They carry under 1 mA and may take it from a plane. Only the joint is required
FEEDS = [("U1.D7", "R6.1"), ("R38.1", "U61.3"), ("RS7.1", "RP7.1"), ("RS9.1", "U1.E18"), ("RS9.1", "U2.12")]
# Largest capacitance of all copper on a net, in pF: what the source allows on the line less the pins on it. BRANCHES.md has the sums.
PF_PER_MM, PF_PER_VIA = .2, .5  # upper values for this stackup: 0.12 to 0.16 pF/mm at 50 to 37 ohm, 0.3 to 0.4 pF for a 0.3 mm via


def lradc_pf(ohm=47e3, settle_s=.5e-3, bits=6, part_lsb=.25, filter_pf=1100., accessory_pf=100., pins_pf=5.8):
    """Copper on LRADC, so that a key step settles to a quarter LSB within one 2 kHz clock (H616 data sheet table 5-6: 6 bits, 2 kHz).

    47 kOhm is our assumption for the ladder on the accessory board: no maker publishes one, ours has none. The guide (V1.0 s1.3) puts 1 nF at the pin, 10 % more here.
    100 pF for the cable and the accessory are assumed, 5.8 pF are U1 (table 5-3) and one line of ED17 (0.8 pF at most, RCLAMP0524P p2)."""
    return settle_s / (ohm * log(2 ** bits / part_lsb)) * 1e12 - filter_pf - accessory_pf - pins_pf


# 200 pF for the whole device (HDMI 1.3a, CEC line capacitance), less D17 (B5819WS, at most 120 pF at 4 V, sheet p1), one line of ED7 (at most 0.8), U1 (5)
# and the contact of HDMI1 (2, assumed). D17 has more at a lower voltage, but 27 kOhm in series: at 100 kHz it then loads the line like 30 pF at most.
# That holds at 100 kHz only. At a slow edge all of D17 counts.
CEC_PF = 200. - 120. - .8 - 5. - 2.
TOGETHER = {"U1.G17": ["RH6.2"], **{u1: [far] for far, _, _, u1 in SERIES}}  # the other side of a series resistor that counts to the same device
NET_PF = {
    **dict.fromkeys(["U1.K3", "U1.J3", "U1.J2", "U1.L3", "U1.L2", "RS4.1"], 24.),                            # SD card
    **dict.fromkeys(["U1.B5", "U1.B7", "U1.C5", "U1.C6", "U1.C7", "R33.1"], 30.),                            # SDIO
    **dict.fromkeys(["U1.B1", "U1.C1", "U1.D1", "U1.D2"], 25.),                                              # SPI NOR
    **dict.fromkeys(["U1.A4", "U1.B4", "U1.B3", "U1.C4", "U1.A2", "U1.B8", "U1.A8"], 30.),                   # radio UART and control
    # Header and J1, named by the contact, so a change of the U1 ball keeps the limit
    **dict.fromkeys([f"DP40.{n}" for n in (3, 5, 7, 8, 10, 11, 12, 13, 15, 16, 18, 19, 21, 22, 23, 24, 26, 27, 28, 29, 31, 32, 33, 35, 36, 37, 38, 40)], 15.),
    **dict.fromkeys(["J1.15", "J1.16", "J1.17", "U1.D16", "U1.D15"], 15.),
    **dict.fromkeys(["U1.C18", "U1.B18"], 146.), "U1.F19": 100., "U1.G17": CEC_PF, "U1.L18": lradc_pf(),      # PMIC I2C, DDC behind Q4, CEC, LRADC
}
# Nets with a clock beside them. All their track together, stubs included, stays within STORAGE_MM
CLOCKED = {"U1.K3", "U1.J3", "U1.J2", "U1.L3", "U1.L2", "RS4.1", "U1.B5", "U1.B7", "U1.C5", "U1.C6", "U1.C7", "R33.1", "U1.B1", "U1.C1", "U1.D1", "U1.D2", *(row[0] for row in SERIES)}
WHOLE = {far: (f"{far}-{side}", f"{other}-{u1}") for far, side, other, u1 in SERIES}  # both legs of a line through its resistor
CARD_CLOCK = ["U1.K1-RS4.2", "RS4.1-ED10.1", "ED10.1-TF1.5"]
# Clock legs from U1 to the far end, the legs of each data line and CMD, largest difference in mm
MATCH = {
    "SDIO": (["U1.A6-R33.2", "R33.1-UW1.17"], [WHOLE[f"UW1.{n}"] for n in (19, 15, 14, 18, 16)], SDIO_OFF_MM),
    "SD card": (CARD_CLOCK, [WHOLE[f"TF1.{n}"] for n in (7, 8, 1, 2)], CARD_OFF_MM),
    "SD card CMD": (CARD_CLOCK, [WHOLE["TF1.3"]], CMD_OFF_MM),
}


def near(pads):
    """Give every pin its own capacitor, whichever way round makes the longest distance shortest. A part that is not on the board fails its row."""
    at = {f"{p.ref}.{p.num}": (p.x, p.y) for p in pads}
    rows = {}
    for what, (pins, caps) in NEAR.items():
        if missing := [pin for pin in (*pins, *caps) if pin not in at]:
            rows[what] = dict(pairs={}, missing=missing, max_mm=NEAR_MM, passed=False)
            continue
        worst, best = min((max(dist(at[a], at[b]) for a, b in zip(pins, order, strict=True)), order) for order in permutations(caps))
        rows[what] = dict(pairs={a: [b, round(dist(at[a], at[b]), 3)] for a, b in zip(pins, best, strict=True)},
                          max_mm=NEAR_MM, passed=worst <= NEAR_MM)
    return rows


def track_mm(copper, net):
    return sum(dist(t.a, t.b) for t in copper.tracks if t.net == net)


def capacitance(copper, pins):
    """All track and vias on a net, so no branch or stub is left out. An empty net passes here: the refill check and its legs fail it."""
    rows = {}
    for pin, limit in NET_PF.items():
        net = pins[pin]
        nets = {net, *(pins[p] for p in TOGETHER.get(pin, ()))}
        pf = sum(PF_PER_MM * track_mm(copper, n) + PF_PER_VIA * sum(v.net == n for v in copper.vias) for n in nets)
        rows[pin] = dict(net=net, pf=round(pf, 2), max_pf=limit, passed=pf <= limit)
    return rows


def track_totals(copper, pins):
    """All track of each signal net against one length, which finds a stub on a line whose own legs are short.

    A net with two contacts has no use for more track than its leg may have. The others share OUTLINE_MM or, with a clock, STORAGE_MM.
    """
    clocked, contacts, legs = {pins[p] for p in CLOCKED}, Counter(pins.values()), {}
    for a, _, limit in [*ROUTES, *((*pair, mm) for pair, mm in SIGNAL_PATHS.items())]:
        if pins[a] not in RAILS:
            legs[pins[a]] = max(limit, legs.get(pins[a], 0))
    rows = {}
    for net, leg in legs.items():
        limit = STORAGE_MM if net in clocked else leg if contacts[net] == 2 else OUTLINE_MM
        mm = track_mm(copper, net)
        rows[net] = dict(mm=round(mm, 2), max_mm=limit, passed=mm <= limit)
    return rows


def unlisted(pins):
    """Signals from U1 to the header or J1 that no list here covers. The USB pairs have their own profile."""
    ends, seen = {}, {pins.get(p) for p in [*NET_PF, *(a for a, _, _ in ROUTES), *(a for a, _ in SIGNAL_PATHS)]}
    for pin, net in pins.items():
        ends.setdefault(net, set()).add(pin.split(".")[0])
    return sorted(net for net, refs in ends.items() if net and "U1" in refs and refs & {"DP40", "J1"}
                  and net not in seen and net not in RAILS and net not in {"USB2_DP", "USB2_DM", "USB3_DP", "USB3_DM"})


def crossed(pins):
    """Listed pairs whose ends are not on one net, or not on the board: the list is older than the netlist, as after a pin swap. No length exists for them."""
    pairs = [(a, b) for a, b, _ in ROUTES] + list(SIGNAL_PATHS) + FEEDS + [(a, b) for a, ends in CONTACTS.items() for b in ends]
    return {f"{a}-{b}": f"{a} is on {pins.get(a) or 'no net'}, {b} on {pins.get(b) or 'no net'}: the list in control_paths.py does not fit this netlist"
            for a, b in pairs if not pins.get(a) or pins.get(a) != pins.get(b)}


def ends(legs):
    return f"{legs[0].split('-')[0]}-{legs[-1].split('-')[1]}"


def clock_totals(lengths):
    """Each clock, data line and CMD from end to end through its series resistor, at most STORAGE_MM. Its legs alone could add up to more."""
    rows = {}
    for line in [line for clock, data, _ in MATCH.values() for line in (clock, *data)]:
        whole = [lengths[leg].get("mm") for leg in line]
        mm = None if None in whole else round(sum(whole), 2)
        rows[ends(line)] = dict(mm=mm, max_mm=STORAGE_MM, passed=mm is not None and mm <= STORAGE_MM)
    return rows


def matched(lengths):
    """Each data line and CMD of the radio and the card against the clock of its port, resistor and clamp included. An open leg cannot pass."""
    rows = {}
    for port, (clock, data, limit) in MATCH.items():
        whole = [lengths[leg].get("mm") for leg in clock]
        for line in data:
            mm = [lengths[leg].get("mm") for leg in line]
            off = None if None in mm or None in whole else round(sum(mm) - sum(whole), 2)
            rows[ends(line)] = dict(port=port, off_mm=off, max_mm=limit, passed=off is not None and abs(off) <= limit)
    return rows


def inspect(path=BOARD):
    board, copper = ddr.load(path), routing.load(path)
    pins = {f"{p.ref}.{p.num}": p.net for p in copper.pads}
    for pin, expected in {"U1.G3": "STATUS_LED", "R7.1": "STATUS_LED",
                          "R7.2": "Net-(D2-A)", "D2.2": "Net-(D2-A)", "D2.1": "GND"}.items():
        if pins.get(pin) != expected:
            raise ValueError(f"Unexpected status LED net at {pin}, expected {expected}")
    for net, expected in {
        "LRADC": {"U1.L18", "ED17.2", "J1.14", "CS20.1"},
        "EF_EN": {"U6.1", "RE1.1"},
        "PWM1_PI11": {"U1.K4", "DP40.7"},
        "AP_RESET_N": {"U2.13", "RS1.2"},
        "Net-(U1C-~{RESET})": {"U1.A16", "CS3.1", "RS1.1", "RS7.2", "SW1.1", "ED16.1"},
        "Net-(U1C-FEL)": {"U1.B17", "RS9.2", "TP1.1", "SW2.1"},
        "/Dual USB-C Power and Data, Status LEDs/EF_DVDT": {"U6.7", "CE1.1"},
    }.items():
        if {p for p, assigned in pins.items() if assigned == net} != expected:
            raise ValueError(f"Unexpected endpoints on {net}")
    for net, expected in RAILS.items():
        if wrong := {p for p in expected if pins.get(p) != net}:
            raise ValueError(f"Expected {net} at {sorted(wrong)}")
    if used := {p for p in UNUSED if pins.get(p) and not pins[p].startswith("unconnected-(")}:
        raise ValueError(f"Removed function still connected at {sorted(used)}")
    power_on = {p for p, net in pins.items() if net == "PWRON"}
    if power_on != {"U2.14", "J1.18", "ED17.1", "CP13.1", "CP14.1", "TP13.1"}:
        raise ValueError("Power-on signal endpoints changed")
    if wrong := crossed(pins):
        raise ValueError(f"{len(wrong)} pairs on two nets. " + ". ".join(wrong.values()))
    pairs = [(a, b) for a, ends in CONTACTS.items() for b in ends] + FEEDS
    placed = near(copper.pads)
    lengths = {}
    for start, end, limit in ROUTES:
        pairs.append((start, end))
        result = lengths[f"{start}-{end}"] = {"max_mm": limit}
        try:
            face = "F.Cu" if end.startswith("DP40.") else None
            if face:
                result["header_face"] = face
            through = THROUGH.get((start, end))
            if through:
                result["through_pad"] = through
            link = local_power.Link(pads=(start, end), net=pins[start], max_mm=limit, through_pad=through,
                                    basis="Six-layer control path regression", header_face=face)
            measured = local_power.length(board, copper, link)
        except (KeyError, ValueError) as exc:
            result.update(error=str(exc), passed=False)
        else:
            result.update(mm=round(measured, 6), passed=measured <= limit)
    measured_paths = route_paths.measure(path, SIGNAL_PATHS, max_mm=SIGNAL_PATHS)
    if measured_paths["board_sha256"] != sha256(path.read_bytes()).hexdigest():
        raise ValueError("PCB changed during signal checks")
    for channel in measured_paths["paths"]:
        key = tuple(channel["pads"])
        pairs.append(key)
        lengths["-".join(key)] = dict(
            max_mm=SIGNAL_PATHS[key], mm=channel.get("board_mm"),
            transitions=channel.get("transitions"),
            passed=channel["complete"] and channel["within_limit"],
        )
    for (a, b), pin in THROUGH.items():
        if (a, pin) not in pairs or (pin, b) not in pairs:
            raise ValueError("Intermediate route contacts must be checked separately")
    report = rail_islands.check_refill(path, required=pairs)
    complete = (report["stable"] and len(report["connections"]) == len(pairs)
                and all(row["connected"] for row in report["connections"]))
    loads, totals, match, clocks = capacitance(copper, pins), track_totals(copper, pins), matched(lengths), clock_totals(lengths)
    failures = [f"{' to '.join(row['pads'])} on {pins[row['pads'][0]]} is not connected" for row in report["connections"] if not row["connected"]]
    failures += [f"{name} on {pins[name.split('-')[0]]}: " + (f"length {row['mm']:.2f} mm, at most {row['max_mm']:g}" if row.get("mm") else row.get("error", "no path"))
                 for name, row in lengths.items() if not row["passed"]]
    failures += [f"{what}: capacitor over {row['max_mm']:g} mm away" for what, row in placed.items() if not row["passed"]]
    failures += [f"copper of {row['net']} {row['pf']} pF, at most {row['max_pf']:g}" for row in loads.values() if not row["passed"]]
    failures += [f"all track of {net} {row['mm']:.2f} mm, at most {row['max_mm']:g}" for net, row in totals.items() if not row["passed"]]
    failures += [f"{row['port']} {leg}: " + ("not measured against the clock" if row["off_mm"] is None else f"{row['off_mm']:+.2f} mm off the clock, at most {row['max_mm']:g}")
                 for leg, row in match.items() if not row["passed"]]
    failures += [f"whole line {name}: " + ("not measured" if row["mm"] is None else f"{row['mm']:.2f} mm, at most {row['max_mm']:g}") for name, row in clocks.items() if not row["passed"]]
    missing = unlisted(pins)
    failures += [f"{net} reaches the header or J1 and has no limit" for net in missing]
    return dict(failures=failures, board_sha256=sha256(path.read_bytes()).hexdigest(), refill=report, routes=lengths, near=placed, nets=loads, tracks=totals, matched=match, clocks=clocks,
                passed=complete and not missing and all(row["passed"] for row in [*placed.values(), *loads.values(), *totals.values(), *match.values(), *clocks.values()]) and measured_paths["passed"] and all(row["passed"] for row in lengths.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", type=Path, default=BOARD, nargs="?")
    args = parser.parse_args()
    out = inspect(args.pcb)
    print(json.dumps(out, indent=2))
    raise SystemExit(0 if out["passed"] else 1)
