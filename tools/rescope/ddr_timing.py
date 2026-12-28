"""DDR3L timing budget at 648 MHz: what the fitted Samsung part leaves after the skew of our copper. No limit is set here.

    python tools/rescope/ddr_timing.py

Memory numbers: Samsung K4B4G1646E Rev 1.1, DDR3L-1333 bin (1.35 V), PDF pages in SHEET. The H616 publishes none, so the result is what is left
for the controller, crosstalk and reflections together, not a proven margin.
"""
CLOCK_HZ = 648e6
TCK = 1e12 / CLOCK_HZ
UI = TCK / 2
SHEET = dict(  # ps
    # derating for 2 V/ns edges, the highest value of its row for our bin. A slower edge needs less
    tDS=(45 + 68, "p64 table 64 AC135 45, p65 table 66 +68"), tDH=(75 + 45, "p64 table 64 DC90 75, p65 table 66 +45"),
    tIS=(80 + 80, "p55 table 53 AC160 80, p56 +80"), tIH=(150 + 45, "p55 table 53 DC90 150, p56 +45"),
    tDQSQ=(125, "p49"), tQH=(.38 * TCK, "p49, 0.38 tCK"), half=(.43 * TCK, "p49 tCH/tCL(abs), 0.43 tCK"), jitter=(80, "p49 tJIT(per)"),
    tDQSS=(.25 * TCK, "p50, 0.25 tCK"))
VREF = 13.5   # 1 % of 1.35 V at 1 V/ns, for the divider RD2/RD3. Our allowance

# Layout k14 of 28 Dec (md5 acb6a1bd). ps against the strobe or the clock, minus = shorter. mm = spread of routed length in the byte
K14 = dict(bytes={"byte 0": (-20.4, 4.3, 4.34), "byte 1": (-23.6, -6.1, 3.06)}, ca=(-27.9, 33.4), dqs_ck=(-8.2, -.6))


def v(name):
    return SHEET[name][0]


def write(lo, hi):
    """ps left on (setup, hold) side of a write bit, strobe in the middle of the shortest half clock."""
    return v("half") / 2 - v("tDS") - VREF - max(hi, 0), v("half") / 2 - v("tDH") - VREF + min(lo, 0)


def read(lo, hi):
    """Window in ps in which all bits of a byte are valid at the controller, one strobe delay for the byte. Note g on p53: tQH loses tJIT(per)."""
    return v("tQH") - v("jitter") - v("tDQSQ") - (max(hi, 0) - min(lo, 0))


def command(lo, hi, cycles=1):
    """ps left on (setup, hold) side of a command that changes half a clock (1T) before the edge that takes it."""
    return (cycles - .5) * TCK - v("tIS") - v("jitter") - VREF - max(hi, 0), .5 * TCK - v("tIH") - v("jitter") - VREF + min(lo, 0)


def main():
    print(f"clock {TCK:.0f} ps, bit {UI:.0f} ps")
    for name, (lo, hi, mm) in K14["bytes"].items():
        s0, h0 = write(0, 0)
        s, h = write(lo, hi)
        print(f"{name}: spread {mm} mm = {hi - lo:.1f} ps ({(hi - lo) / UI:.1%} of a bit). Write, setup {s0:.0f} -> {s:.0f} ps, hold {h0:.0f} -> {h:.0f} ps. "
              f"Read window {read(0, 0):.0f} -> {read(lo, hi):.0f} ps")
    for cycles in (1, 2):
        print(f"commands {cycles}T: setup {command(0, 0, cycles)[0]:.0f} -> {command(*K14['ca'], cycles)[0]:.0f} ps, "
              f"hold {command(0, 0, cycles)[1]:.0f} -> {command(*K14['ca'], cycles)[1]:.0f} ps")
    print(f"strobe to clock: {max(map(abs, K14['dqs_ck'])):.1f} of {v('tDQSS'):.0f} ps")


if __name__ == "__main__":
    main()
