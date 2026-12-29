"""SoC and DRAM temperature with the 1008 MHz cap. A lumped estimate, not a simulation and not a measurement of our board.

Two ways:
1. MEASURED: total power and temperature of a MangoPi MQ Quad (H616, AXP313A, DDR3, 65 x 30 mm), published by its reviewer. Scaled to our clock.
2. Data sheet maxima in two resistances in series: board = air + (SoC + rest) * board_to_air, junction = board + SoC * junction_to_board.
   No hot spot, no heat through the top of the SoC. The guide's currents are for all units busy at once, so this is the upper end.
"""

# C/W. 15.4 and 13.47: H616 datasheet p57, JEDEC board. Board to air: docs/rescope/thermal-v385, still air, 65 x 30 mm, assumed film coefficient.
JUNCTION_TO_BOARD, JUNCTION_TO_CASE = 15.4, 13.47
BOARD_TO_AIR = {"low": 14.0, "nominal": 19.0, "high": 29.0}

# W. CPU: 1.8 A at 1.1 V and 1512 MHz (Allwinner design guide p9), scaled with clock and voltage squared.
CPU_FULL = 1.8 * 1.1


def scale(mhz, volt):
    return mhz / 1512 * (volt / 1.1) ** 2


def cpu(mhz, volt):
    return CPU_FULL * scale(mhz, volt)


CPU = {"1512 MHz": cpu(1512, 1.10), "1008 MHz": cpu(1008, 0.95), "1008 MHz, speed grade 4": cpu(1008, 1.02), "480 MHz": cpu(480, 0.90)}
INTERFACE = 0.53    # assumed: DRAM interface inside the SoC, share of the 0.95 W of the rail. The chip has the other 0.42 W, 0.31 A (D p41)
INTERFACE_HIGH = 0.94   # the same with the 1 A of the guide on the rail, 1.36 W
SYS_GUIDE = 1.50    # guide p9: SYS and GPU together. No source gives SYS alone
REST = {"radio idle": 1.0, "radio, SD and converters at peak": 3.0}  # assumed

LIMIT_JUNCTION, TRIP, DRAM_CASE = 110, 105, 85

# bret.dk: 0.189 A idle, 0.431 A with stress-ng on four cores, at 5.12 V. Without cooling in 24.4 C air it settles at 80 C, between 1.0 and 1.2 GHz
IDLE, FULL = 0.189 * 5.12, 0.431 * 5.12


def board_power(mhz=1008, volt=1.02):
    """Total power of that board with four busy cores at our clock. 1.1 V at 1512 MHz is assumed for it."""
    return IDLE + (FULL - IDLE) * scale(mhz, volt)


# C/W, junction to air for the power of the whole board. Its power at 80 C was not published: between the full one and that at 1008 MHz
WHOLE_BOARD = ((80 - 24.4) / FULL, (80 - 24.4) / board_power())


def sink(power, air, limit=70):
    """Resistance in C/W from the junction through a heatsink to the air that holds the limit, beside the way through the board (worst value).
    None: not needed."""
    whole = (limit - air) / power
    return None if whole >= WHOLE_BOARD[1] else 1 / (1 / whole - 1 / WHOLE_BOARD[1])


def temperatures(soc, air, rest=1.0, board="nominal"):
    b = air + (soc + rest) * BOARD_TO_AIR[board]
    return b, b + soc * JUNCTION_TO_BOARD


def soc_power(limit, air, rest=1.0, board="nominal"):
    """SoC power that holds the junction at limit."""
    r = BOARD_TO_AIR[board]
    return (limit - air - rest * r) / (r + JUNCTION_TO_BOARD)


def main():
    print(f"Measured board: idle {IDLE:.2f} W, full {FULL:.2f} W, {WHOLE_BOARD[0]:.1f} to {WHOLE_BOARD[1]:.1f} C/W. At 1008 MHz about {board_power():.2f} W")
    for air in (25, 40):
        for power in (board_power(), FULL):
            r = sink(power, air)
            print(f"{air} C, {power:.2f} W on the board: SoC {air + power * WHOLE_BOARD[0]:.0f} to {air + power * WHOLE_BOARD[1]:.0f} C. For 70 C: "
                  + ("no heatsink" if r is None else
                  f"{r:.0f} C/W from the junction, {r - JUNCTION_TO_CASE - 1:.0f} C/W for the sink (1 C/W for the pad, assumed)"))
    print("CPU at full load: " + ", ".join(f"{k} {v:.2f} W" for k, v in CPU.items()))
    for air in (25, 40):
        for name, interface in ((n, i) for i in (INTERFACE, INTERFACE_HIGH) for n in ("1008 MHz", "480 MHz")):
            low, high = CPU[name] + interface, CPU[name] + interface + SYS_GUIDE
            for label, soc in ((f"DRAM interface {interface} W, SYS 0 W (lower bound)", low), (f"DRAM interface {interface} W, SYS 1.5 W (guide)", high)):
                got = {k: temperatures(soc, air, board=k) for k in BOARD_TO_AIR}
                print(f"{air} C, CPU {name}, {label}: SoC {soc:.2f} W, board {got['nominal'][0]:.0f} C, junction "
                      f"{got['nominal'][1]:.0f} C ({got['low'][1]:.0f} to {got['high'][1]:.0f})")
        for what, limit in (("70 C passive trip", 70), ("105 C shutdown", TRIP), ("110 C data sheet", LIMIT_JUNCTION)):
            p = {k: soc_power(limit, air, board=k) for k in BOARD_TO_AIR}
            print(f"{air} C, {what}: SoC {p['nominal']:.2f} W ({p['high']:.2f} to {p['low']:.2f})")
        r = BOARD_TO_AIR["nominal"]
        for limit in (DRAM_CASE, 95):
            print(f"{air} C, DRAM case limit {limit} C: board heat {(limit - air) / r:.2f} W (chip taken at board temperature)")


if __name__ == "__main__":
    main()


LORENZ, NECK_END, NECK_RISE = 2.44e-8, 358, 10    # V^2/K^2, K (assumed), K (own choice). TABLES.md section 5e


def neck_rise(volt):
    """Highest rise in K at a neck between wide copper with this drop across it. Kohlrausch and Wiedemann-Franz, heat leaves through the ends only."""
    return (NECK_END ** 2 + volt ** 2 / (4 * LORENZ)) ** .5 - NECK_END


def neck_volt(rise=NECK_RISE):
    """Drop across a neck that gives this rise."""
    return (4 * LORENZ * ((NECK_END + rise) ** 2 - NECK_END ** 2)) ** .5
