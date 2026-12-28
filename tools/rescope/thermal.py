"""SoC and DRAM temperature with the 1008 MHz cap. A lumped estimate, not a simulation and not a measurement.

board = air + (SoC + rest) * board_to_air
junction = board + SoC * junction_to_board
Two resistances in series, nothing else: no hot spot, no heat leaving through the top of the SoC (that makes it pessimistic by an unknown amount).
"""

# C/W. 15.4: H616 datasheet p57, JEDEC board. Board to air: docs/rescope/thermal-v385, still air, 65 x 30 mm, assumed film coefficient.
JUNCTION_TO_BOARD = 15.4
BOARD_TO_AIR = {"low": 14.0, "nominal": 19.0, "high": 29.0}

# W. CPU: 1.8 A at 1.1 V and 1512 MHz (Allwinner design guide p9), scaled with clock and voltage squared.
CPU_FULL = 1.8 * 1.1


def cpu(mhz, volt):
    return CPU_FULL * mhz / 1512 * (volt / 1.1) ** 2


CPU = {"1512 MHz": cpu(1512, 1.10), "1008 MHz": cpu(1008, 0.95), "1008 MHz, speed grade 4": cpu(1008, 1.02), "480 MHz": cpu(480, 0.90)}
INTERFACE = 0.53    # assumed: DRAM interface inside the SoC, share of the 0.95 W of the rail
SYS_GUIDE = 1.50    # guide p9: SYS and GPU together. No source gives SYS alone
REST = {"radio idle": 1.0, "radio, SD and converters at peak": 3.0}  # assumed

LIMIT_JUNCTION, TRIP, DRAM_CASE = 110, 105, 85


def temperatures(soc, air, rest=1.0, board="nominal"):
    b = air + (soc + rest) * BOARD_TO_AIR[board]
    return b, b + soc * JUNCTION_TO_BOARD


def soc_power(limit, air, rest=1.0, board="nominal"):
    """SoC power that holds the junction at limit."""
    r = BOARD_TO_AIR[board]
    return (limit - air - rest * r) / (r + JUNCTION_TO_BOARD)


def main():
    print("CPU at full load: " + ", ".join(f"{k} {v:.2f} W" for k, v in CPU.items()))
    for air in (25, 40):
        for name in ("1008 MHz", "480 MHz"):
            low, high = CPU[name] + INTERFACE, CPU[name] + INTERFACE + SYS_GUIDE
            for label, soc in (("SYS 0 W (lower bound)", low), ("SYS 1.5 W (guide)", high)):
                got = {k: temperatures(soc, air, board=k) for k in BOARD_TO_AIR}
                print(f"{air} C, CPU {name}, {label}: SoC {soc:.2f} W, board {got['nominal'][0]:.0f} C, junction "
                      f"{got['nominal'][1]:.0f} C ({got['low'][1]:.0f} to {got['high'][1]:.0f})")
        for what, limit in (("70 C passive trip", 70), ("105 C shutdown", TRIP), ("110 C data sheet", LIMIT_JUNCTION)):
            p = {k: soc_power(limit, air, board=k) for k in BOARD_TO_AIR}
            left = {k: p["nominal"] - CPU[k] - INTERFACE for k in ("1008 MHz", "480 MHz")}
            print(f"{air} C, {what}: SoC {p['nominal']:.2f} W ({p['high']:.2f} to {p['low']:.2f}), leaves SYS "
                  f"{left['1008 MHz']:.2f} W at 1008 MHz, {left['480 MHz']:.2f} W at 480 MHz")
        r = BOARD_TO_AIR["nominal"]
        for what, rest in REST.items():
            print(f"{air} C, DRAM case limit {DRAM_CASE} C with {what}: board heat {(DRAM_CASE - air) / r:.2f} W, "
                  f"SoC {(DRAM_CASE - air) / r - rest:.2f} W (chip taken at board temperature)")


if __name__ == "__main__":
    main()
