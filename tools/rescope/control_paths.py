"""Lock down both ends of moved resistors and the routed SD and startup paths."""
import argparse
from hashlib import sha256
from itertools import permutations
import json
from math import dist
from pathlib import Path

from rea_hardware import rail_islands, route_paths, routing
from rea_hardware.gates import ddr, local_power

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
               "CS16.2", "CS17.2", "CS18.2", "CS19.2", "TP10.1", "TP11.1", "TP12.1", "TP16.1"],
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
    "U1.K3": ["ED10.2"],
    "TF1.9": ["U1.K2", "ED10.4", "RC3.2"],
    "U1.B7": ["RW5.2"],
}
# A capacitor on the right net can still sit anywhere on the board. Centre to centre of its land and the pin it serves.
# 3 mm is the limit of board.decoupling for a high-frequency capacitor (rea_hardware.decap). No datasheet gives a number.
NEAR_MM = 3.
NEAR = {
    "VCC_USB, VCC_PC, VCC_PI and VCC_EPHY, one 100 nF each": (("U1.M18", "U1.F5", "U1.J6", "U1.E18"),
                                                              ("CS16.1", "CS17.1", "CS18.1", "CS19.1")),
    "second input capacitor of U3": (("U3.4",), ("C44.1",)),
    "eFuse slew rate capacitor": (("U6.7",), ("CE1.1",)),
    "output capacitor at J1": (("J1.1",), ("C52.1",)),
    "sleep clock supply after RW22": (("Y3.2",), ("CW27.1",)),
    "input capacitor of U10": (("U10.6",), ("C55.1",)),
    "output capacitor of U10": (("U10.1",), ("C56.1",)),
    # One capacitor for both balls, so each has its own row.
    "AVCC capacitor at U1.H17": (("U1.H17",), ("C57.1",)),
    "AVCC capacitor at U1.D18": (("U1.D18",), ("C57.1",)),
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
# Branch-length budgets in mm for regression screening on this layout.
# They include the traversed barrel, and do not imply timing signoff.
THROUGH = {("U1.D1", "R38.2"): "U61.1", ("U1.F19", "RH13.2"): "Q4.1"}
# REA v380 resolves the eFuse enable polygon lands. Keep all
# three contacts on each flex signal in the refill and length checks.
SIGNAL_PATHS = {
    ("U1.L18", "ED17.2"): 39., ("U1.L18", "J1.14"): 49., ("ED17.2", "J1.14"): 11.,
    ("U6.1", "RE1.1"): 9.,
}
ROUTES = [
    # Status drive path, both clocks in the escape,
    # the separate pull-up leg and the local 3.3 V feed.
    ("U1.G3", "R7.1", 42.),
    ("U1.H4", "DP40.15", 19.), ("U1.G4", "DP40.5", 33.5),
    ("RC4.2", "DP40.5", 32.5),
    ("C43.1", "U1.D7", 10.), ("U1.D7", "R6.1", 3.5),
    # Both ends of RTS and its pull-up leg. Protect displaced SDIO,
    # Wi-Fi enable, PCM and header signals independently.
    ("U1.B3", "UW1.41", 8.), ("U1.B3", "R5.2", 7.), ("UW1.41", "R5.2", 3.),
    ("U1.B5", "UW1.19", 15.), ("U1.A2", "UW1.12", 24.), ("U1.B10", "UW1.26", 23.),
    ("U1.B14", "DP40.24", 23.), ("U1.A12", "DP40.26", 23.),
    ("U1.A4", "UW1.43", 10.),
    ("U1.B4", "UW1.42", 8.), ("U1.B8", "UW1.7", 16.), ("U1.B5", "RW3.2", 17.),
    # Clamp segments on the flex connector. Full SoC paths remain
    # separate gates even when these local segments pass.
    ("J1.3", "ED15.1", 8.5), ("J1.4", "ED15.2", 8.5),
    ("ED17.1", "J1.18", 12.),
    # PC5 pulls low, PC6 pulls high. The local IRQ leg stops at the pull-up.
    # U2.11 is still required for the net to pass the full-board checks.
    ("U1.D3", "R19.2", 3.), ("U1.E2", "R20.2", 3.3), ("U1.F1", "R42.1", 5.5),
    # Keep the adjacent clock, flex and header routes bounded after moving R19.
    ("U1.H3", "J1.16", 30.), ("U1.L4", "DP40.31", 16.5),
    # PWM4 crosses the edge of the CPU pour beside PI15 and the byte lane.
    ("U1.L6", "DP40.16", 21.),
    # The rear SD breakout makes room for PI0 and PI16. Keep the adjacent
    # I2C2 and PI15 paths short, including the header barrel where used.
    ("U1.H6", "DP40.29", 20.5), ("U1.K6", "DP40.37", 26.5),
    ("U1.L5", "DP40.27", 16.),
    # The rear escape passes between PI15 and PI16 before reaching In2.
    ("U1.K4", "DP40.32", 21.5),
    # PI3 reaches the front header through the rear corridor beside UART0.
    ("U1.E4", "DP40.40", 25.),
    # PI1 crosses the CPU pour and returns to the front header face.
    ("U1.D4", "DP40.12", 36.),
    ("U1.D5", "DP40.28", 17.5), ("U1.B12", "DP40.19", 27.),
    # NOR paths include the through-barrel distance for each transition.
    # Check the two copper runs meeting at U61.1 independently above the
    # pad-level continuity check between the SoC and the pull-up.
    ("U1.B1", "U61.6", 16.), ("U1.C1", "U61.5", 9.5),
    ("U1.D1", "U61.1", 15.5), ("U61.1", "R38.2", 1.6),
    ("R38.1", "U61.3", 3.8), ("U1.D2", "U61.2", 21.5),
    ("U1.D1", "R38.2", 17.),
    ("TF1.7", "ED9.1", 5.), ("TF1.8", "ED9.2", 7.),
    ("TF1.1", "ED9.4", 8.), ("TF1.2", "ED9.5", 6.),
    ("TF1.7", "U1.J3", 47.), ("TF1.8", "U1.J2", 27.),
    ("TF1.1", "U1.L3", 46.), ("TF1.2", "U1.L2", 26.),
    ("TF1.4", "CC5.1", 2.5), ("D2.1", "TF1.11", 2.5), ("D2.2", "R7.2", 6.),
    ("D1.2", "R4.2", 3.5), ("U1.C4", "R6.2", 3.0),
    ("U1.C4", "UW1.44", 10.), ("R6.2", "UW1.44", 11.),
    ("U61.2", "R23.2", 2.), ("U1.L15", "RD5.1", 2.8),
    ("U1.C18", "RP5.2", 4.5), ("U1.A16", "RS7.2", 4.5),
    # SCL must reach the level shifter and its pull-up, even if their
    # short local link is already complete. Keep both hot-plug branches.
    ("U1.F19", "Q4.1", 18.5), ("U1.F19", "RH13.2", 20.5),
    ("U1.G18", "RH15.1", 48.), ("U1.G18", "RH3.1", 73.),
    ("RH15.1", "RH3.1", 25.5),
    # Both signal paths and the supply contact at the moved USB switch.
    ("U7.9", "Q2.1", 10.75), ("Q2.1", "RP3.2", 13.75),
    ("Q2.3", "U4.A1", 14.), ("Q2.3", "R44.1", 14.5), ("R44.1", "U4.A1", 1.5),
    ("Q4.1", "RH13.2", 2.4), ("U1.K3", "RC1.2", 23.0),
    ("U1.K3", "TF1.3", 29.), ("U1.K1", "RS4.2", 3.5),
    ("RS4.1", "ED10.1", 7.), ("ED10.1", "TF1.5", 25.),
    ("TF1.9", "CC2.1", 6.5),
    ("U2.14", "J1.18", 27.), ("U2.14", "ED17.1", 16.),
    # New links use the next whole millimetre above measured pin-to-pin
    # length, including via spans and the path up to the front header face.
    # Require the two UART nets on opposite sides of R8 separately.
    # Measure the full PMIC bus in addition to each pull-up leg.
    ("U1.C18", "U2.6", 12.), ("U1.B18", "U2.5", 10.), ("U1.B18", "RP7.2", 7.),
    ("U1.D16", "R8.2", 26.), ("R8.1", "DP40.8", 52.),
    ("U1.B7", "UW1.15", 16.), ("U1.H5", "DP40.22", 16.),
    # SDIO clock split at the series terminator. Count the layer span on each leg.
    ("U1.A6", "R33.2", 3.), ("R33.1", "UW1.17", 15.),
    ("U1.A8", "UW1.13", 16.), ("U1.C7", "UW1.16", 20.), ("U1.C6", "UW1.18", 20.),
    # The module leg reaches the underside pull-up via. Verify that branch as well.
    ("U1.C5", "UW1.14", 21.), ("U1.C5", "RW4.2", 19.), ("UW1.14", "RW4.2", 2.),
    ("U1.G17", "RH6.1", 23.), ("U1.E5", "DP40.7", 39.),
    # A local strap-to-probe connection can pass with the CPU ball open.
    # Measure both sides of the series reset resistor independently too.
    ("U1.B17", "RS9.2", 6.), ("U1.B17", "TP1.1", 7.),
    ("RS9.2", "TP1.1", 2.),
    # Independent feeds: the 1.8 V reset and I2C pull-ups share a tap, and the FEL pull-up stays on VCC_IO.
    ("RS7.1", "RP7.1", 1.2), ("RS9.1", "U1.E18", 5.5), ("RS9.1", "U2.12", 21.),
    ("U2.13", "RS1.2", 7.), ("RS1.1", "CS3.1", 1.),
    ("U1.A16", "RS1.1", 9.), ("U1.A16", "CS3.1", 8.),
    ("U2.14", "CP13.1", 19.), ("U2.14", "CP14.1", 21.5),
]


def near(pads):
    """Give every pin its own capacitor, whichever way round makes the longest distance shortest."""
    at = {f"{p.ref}.{p.num}": (p.x, p.y) for p in pads}
    rows = {}
    for what, (pins, caps) in NEAR.items():
        worst, best = min((max(dist(at[a], at[b]) for a, b in zip(pins, order, strict=True)), order) for order in permutations(caps))
        rows[what] = dict(pairs={a: [b, round(dist(at[a], at[b]), 3)] for a, b in zip(pins, best, strict=True)},
                          max_mm=NEAR_MM, passed=worst <= NEAR_MM)
    return rows


def inspect(path=BOARD):
    board, copper = ddr.load(path), routing.load(path)
    pins = {f"{p.ref}.{p.num}": p.net for p in copper.pads}
    for pin, expected in {"U1.G3": "STATUS_LED", "R7.1": "STATUS_LED",
                          "R7.2": "Net-(D2-A)", "D2.2": "Net-(D2-A)", "D2.1": "GND"}.items():
        if pins.get(pin) != expected:
            raise ValueError(f"Unexpected status LED net at {pin}, expected {expected}")
    for net, expected in {
        "LRADC": {"U1.L18", "ED17.2", "J1.14"},
        "EF_EN": {"U6.1", "RE1.1"},
        "PWM1_PI11": {"U1.K4", "DP40.32"},
        "AP_RESET_N": {"U2.13", "RS1.2"},
        "Net-(U1C-~{RESET})": {"U1.A16", "CS3.1", "RS1.1", "RS7.2", "SW1.1"},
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
    pairs = [(a, b) for a, ends in CONTACTS.items() for b in ends]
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
    placed = near(copper.pads)
    return dict(board_sha256=sha256(path.read_bytes()).hexdigest(), refill=report, routes=lengths, near=placed,
                passed=complete and all(row["passed"] for row in placed.values()) and measured_paths["passed"] and all(row["passed"] for row in lengths.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pcb", type=Path, default=BOARD, nargs="?")
    args = parser.parse_args()
    out = inspect(args.pcb)
    print(json.dumps(out, indent=2))
    raise SystemExit(0 if out["passed"] else 1)
