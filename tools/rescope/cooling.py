"""The smaller tables of TABLES.md 5d, on the copper of one board: python tools/rescope/cooling.py BOARD.kicad_pcb [REF,REF,...]

Calculated, not measured, with field.py. Prints three tables: U3 by its efficiency, heatsinks over U1 and U2, and the air temperature at which U1
gets to 70 and 105 C. With the X5R capacitors as REF a fourth: what a heatsink on U1 does in the conditions that README gives advice for. It judges nothing. Exit 1 when something cannot be calculated."""
import hashlib
import sys
from pathlib import Path

import field
import thermal

MIDDLE = field.CORNERS["middle"]
PADS = {"U1": field.PAD, "U2": 18.5}        # C/W. U2 is 0.5 mm lower than U1: a pad of 0.5 mm with 3 W/(m K) on 3 x 3 mm
SINK = field.SINKS[1]
PARTS = "U1", "U2", "UD1", "UW1"
LIMITS = field.SLOW, field.LIMIT["U1"]


class Shared(field.Field):
    """One plate over the parts of PADS, ``SINK`` C/W to the air. The plate has one temperature."""

    def film(self, t, air):
        out = super().film(t, air)
        for ref in PADS:
            out[self.nodes[ref]] = self.way(ref)
        return out

    def way(self, ref):
        return 1 / (self.top[ref][2] + PADS[ref])       # W/K from the junction to the plate

    def shared(self, watts, air, sink=SINK):
        """C at every node, with the plate as warm as its heat makes it."""
        def miss(plate):        # K over the air. film() leads to the air, so what comes back from the warm plate is added as heat
            t = self.steady(watts | {r: watts[r] + self.way(r) * plate for r in PADS}, air)
            return sum(self.way(r) * (self.of(t, r) - air - plate) for r in PADS) - plate / sink, t
        a, b = 5., 40.
        (ya, _), (yb, t) = miss(a), miss(b)
        for _ in range(12):
            if abs(yb) < .003:
                return t
            a, ya, b = b, yb, b - yb * (b - a) / (yb - ya)
            yb, t = miss(b)
        raise ValueError("the heatsink did not settle")


def reaches(f, watts, limit, ref="U1"):
    """C of the air at which the part gets to ``limit``. One figure outside -273 C has no meaning, only that it is far below."""
    a, b = 30., limit - 50.
    ya, yb = (f.of(f.steady(watts, x), ref) - limit for x in (a, b))
    for _ in range(12):
        if abs(yb) < .05:
            return b
        a, ya, b = b, yb, b - yb * (b - a) / (yb - ya)
        yb = f.of(f.steady(watts, b), ref) - limit
    raise ValueError(f"no air temperature found for {limit} C at {ref}")


def converter(grid, bodies, air=25):
    """[(C/W to the board, efficiency, C at SYS 0 W, C at 1.5 W)] of U3, everything in use at 480 MHz."""
    out = []
    for board in field.PACKAGE["U3"]:           # the second is the sheet's way to the case, taken for the board: the worst case
        f = field.Field(grid, bodies, MIDDLE, package=field.PACKAGE | {"U3": (board, field.PACKAGE["U3"][1])})
        for good in (field.U3_ETA, .94):
            row = []
            for sys_w in (0, thermal.SYS_GUIDE):
                watts = field.loads(thermal.CPU["480 MHz"], sys_w)
                watts["U3"] *= (1 / good - 1) / (1 / field.U3_ETA - 1)
                row.append(f.of(f.steady(watts, air), "U3"))
            out.append((board, good, *row))
    return out


def sinks(grid, bodies, air=25):
    """{heatsink: [{part: C} at SYS 0 and 1.5 W]}, everything in use at 480 MHz."""
    scenes = [w for n, w in field.scenes(MIDDLE["interface"]).items() if "480 MHz" in n]
    out = {}
    for name, sink in (("None", None), (f"{SINK:.0f} C/W on U1", SINK), (f"{SINK:.0f} C/W on U1 and U2", "both")):
        for fan in (0., field.FAN):
            f = Shared(grid, bodies, MIDDLE, fan=fan) if sink == "both" else field.Field(grid, bodies, MIDDLE, sink=sink, fan=fan)
            maps = [f.shared(w, air) if sink == "both" else f.steady(w, air) for w in scenes]
            out[name if not fan else f"Fan alone, {fan:g} m/s" if sink is None else f"{name}, fan"] = [{r: f.of(t, r) for r in PARTS} for t in maps]
    return out


def advice(grid, bodies, refs):
    """[(condition, heatsink C/W, fan m/s, air, {U1, U2, hottest of refs: (middle, hot end)})]"""
    busy, more, *_ = names = list(field.scenes(0))
    slow = [n for n in names if "480 MHz" in n]
    cases = [(n, s, 0., 40) for n in (busy, more) for s in field.SINKS] + [(n, SINK, field.FAN, air) for n in slow for air in (25, 40)]
    out = []
    for name, sink, fan, air in cases:
        both = []
        for corner in ("middle", "high"):
            f = field.Field(grid, bodies, field.CORNERS[corner], sink=sink, fan=fan)
            t = f.steady(field.scenes(field.CORNERS[corner]["interface"])[name], air)
            both.append((f.of(t, "U1"), f.of(t, "U2"), max(f.of(t, r) for r in refs)))
        out.append((name, sink, fan, air, *zip(*both)))
    return out


def main(path, refs=""):
    grid, bodies = field.read(path, .5)
    if missing := [r for r in field.loads(1.) if r not in bodies and r != "copper"]:
        raise SystemExit(f"FAIL no such part: {', '.join(missing)}")
    refs = [r for r in refs.split(",") if r]
    if missing := [r for r in refs if r not in bodies]:
        raise SystemExit(f"FAIL no such part: {', '.join(missing)}")
    print(f"{path}, md5 {hashlib.md5(Path(path).read_bytes()).hexdigest()[:8]}, cells of 0.5 mm. **Calculated, not measured.**\n")
    print("| U3, junction, 25 C air, 480 MHz | SYS 0 / 1.5 W |\n|---|---|")
    for board, good, low, high in converter(grid, bodies):
        print(f"| {board:.0f} C/W to the board, {100 * good:.0f} % | {low:.0f} / {high:.0f} C |", flush=True)
    print("\n| Heatsink, 25 C air, 480 MHz, SYS 0 / 1.5 W | " + " | ".join(PARTS) + " |\n|" + "---|" * (1 + len(PARTS)))
    for name, (low, high) in sinks(grid, bodies).items():
        print(f"| {name} | " + " | ".join(f"{low[r]:.0f} / {high[r]:.0f}" for r in PARTS) + " |", flush=True)
    print("\n| Air at which U1 reaches, at 1008 MHz | " + " | ".join(f"{x:.0f} C" for x in LIMITS) + " |\n|---|---|---|")
    fields = {c: field.Field(grid, bodies, corner) for c, corner in field.CORNERS.items()}
    for name in field.scenes(0):
        if "480 MHz" in name:
            continue
        cells = []
        for limit in LIMITS:
            at = {c: reaches(f, field.scenes(field.CORNERS[c]["interface"])[name], limit) for c, f in fields.items()}
            cells.append("below 0 C" if at["low"] < 0 else "{} C ({} to {})".format(*(round(at[c]) for c in ("middle", "high", "low"))))
        print(f"| {name} | " + " | ".join(cells) + " |", flush=True)
    if refs:
        print("\n| Heatsink on U1, middle (hot end) | Heatsink | Fan | Air | U1, limit 105 C | U2, limit 125 C | Hottest X5R capacitor, limit 85 C |\n|" + "---|" * 7)
        for name, sink, fan, air, *hot in advice(grid, bodies, refs):
            print(f"| {name} | {sink:.0f} C/W | {f'{fan:g} m/s' if fan else 'none'} | {air} C | " + " | ".join("{:.0f} ({:.0f})".format(*h) for h in hot) + " |", flush=True)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
