"""Every supply ball of the DRAM, and every VCC-DRAM ball of the SoC, has a decoupling capacitor near it.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/dram_caps.py [board.kicad_pcb]

It is there so that capacitors on one side of the DRAM only cannot pass: the other checks go from each capacitor to its nearest ball and never ask
which balls have none.

Source: Micron TN-41-13 Rev. B p8 and 9 asks for a capacitor "centered in the upper quarter of the ball grid and one in the lower quarter", on each
side of the package, "as close to the device as practical". It gives no distance. MAX_MM is our own choice and stricter than
Micron's figure 3: that drawing has no dimensions, and scaled by the ball pitch of 0.8 mm its worst supply ball (D7) is about 4.8 mm from a capacitor.
For the balls of the SoC the H616 guide (p9) says "close to the pins", also without a figure.
Not a proof that a board fails without it: the Kononenko-K H616_DDR3 board boots, and its ball R9 is 7.4 mm from the nearest capacitor.

Measured in a straight line from the ball centre to the centre of the capacitor's supply land. Counted is a capacitor of MIN_UF or more with a GND via
at most bulk_place.MAX_VIA_MM from its GND land, joined to it by copper on its own face. How the supply land reaches the plane: board.decoupling.
"""
import argparse
import math
from pathlib import Path

if __package__:
    from . import bulk_place, converter_caps
else:
    import bulk_place
    import converter_caps

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"
RAIL, CHIPS = "+1V35_VCC_DRAM", ("UD1", "U1")
MAX_MM, MIN_UF = 4., .1


def balls(board):
    return [p for p in board.pads if p.ref in CHIPS and p.net == RAIL]


def check(board, fills, uF):
    """([one row per ball], [what is wrong]). uF: {capacitor: nominal value}."""
    ground = bulk_place.copper(board, fills, "GND")
    returns = {p.ref: p for p in board.pads if p.net == "GND" and p.ref.startswith("C")}
    caps, out, bad, rows = [], {}, [], []
    for p in board.pads:
        if p.net != RAIL or p.ref not in returns:
            continue
        via = converter_caps.ground_via(board, ground, returns[p.ref])
        if (uF.get(p.ref) or 0) < MIN_UF - 1e-9:
            out[p.ref] = f"under {MIN_UF:g} uF or no value"
        elif via is None or via > bulk_place.MAX_VIA_MM + 1e-6:
            out[p.ref] = f"its GND via is {via:.2f} mm away, over {bulk_place.MAX_VIA_MM:g}" if via else "no GND via"
        else:
            caps.append(p)
    found = balls(board)
    bad += [f"{ref}: no ball on {RAIL} found" for ref in CHIPS if not any(b.ref == ref for b in found)]
    for ball in found:
        mm, ref = min(((math.dist((ball.x, ball.y), (c.x, c.y)), c.ref) for c in caps), default=(math.inf, "no capacitor"))
        rows.append(dict(ball=f"{ball.ref}.{ball.num}", cap=ref, mm=round(mm, 3)))
        if mm > MAX_MM + 1e-6:
            bad.append(f"{ball.ref}.{ball.num}: {mm:.2f} mm to the nearest capacitor {ref}, at most {MAX_MM:g} (our own choice; Micron TN-41-13 gives no distance)"
                       + (f". Not counted: {', '.join(f'{r} ({why})' for r, why in sorted(out.items()))}" if out else ""))
    return rows, bad


def main():
    from rea_hardware import decap, routing
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=BOARD)
    pcb = cli.parse_args().pcb
    values = {ref: decap.microfarads(text) for ref, text in decap.values(pcb).items()}
    rows, bad = check(routing.load(pcb, pcb.with_suffix(".kicad_pro")), routing.filled_zones(pcb), values)
    for row in sorted(rows, key=lambda r: -r["mm"]):
        print(f"{row['ball']} {row['mm']:.2f} mm {row['cap']}")
    for line in bad:
        print("ERROR", line)
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
