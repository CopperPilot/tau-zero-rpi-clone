"""What must stop the calculation, and how the worst case is named. Pure functions, so tools/test_serial_timing_6l.py can hold them."""
# direct voltages: they do not switch, so the crosstalk may leave them out when the model finds no way between their pads. Any other net stops the run
DIRECT = ("ACC_5V", "/Dual USB-C Power and Data, Status LEDs/TYPEC1_VBUS")
PLANES = ("In1.Cu", "In3.Cu")          # the GND planes of the six layers


class Stop(SystemExit):
    def __init__(self, text):
        super().__init__(f"STOP: {text}")


def way(net, make):
    """make(), the copper of a neighbour as a line. None for a direct voltage without a way."""
    try:
        return make()
    except Exception as error:
        if net not in DIRECT:
            raise Stop(f"neighbour {net} cannot be calculated: {error!r}") from error
        print(f"   left out, direct voltage: {net}")


def fills(areas, board, empty):
    """areas: {layer: mm2 of the GND fill}. board: mm2. empty: supply and GND zones without a fill."""
    if empty:
        raise Stop(f"zones without a fill: {', '.join(sorted(set(empty)))}. Refill the board")
    for layer in PLANES:
        if areas.get(layer, 0) < board / 2:
            raise Stop(f"GND fills {areas.get(layer, 0):.0f} mm2 of {board:.0f} on {layer}, less than half")


def worst(cases, key):
    """The worst case, or None if one of them is None, a signal that never crosses its level: that is worse than every figure."""
    return None if not cases or any(c is None for c in cases) else key(cases)


def figure(value, need=None):
    return "UNREADABLE" if value is None else f"{value:.2f}" + ("" if need is None else f" ns (at least {need})")


def least(lines, key):
    """(text, good) of the least figure of all lines. {line: {key: ns or None}}"""
    bad = [n for n, v in lines.items() if v[key] is None]
    if bad:
        return f"UNREADABLE on {' '.join(bad)}", False
    value, name = min((v[key], n) for n, v in lines.items())
    return f"{value:.2f} {name}", True
