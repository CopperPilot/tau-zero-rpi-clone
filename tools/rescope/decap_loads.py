"""Which load a capacitor serves, from the netlist, and how far it is from it.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/decap_loads.py [board.kicad_pcb]

Until rea-hardware v412 board.decoupling measured every capacitor of a rail to the nearest ball of that rail. +3V3 has one ball, U1.D7, and seven other loads: the
flash, the SD card, the radio, the USB-C controller, the header and the ribbon. So the capacitor of the SD card failed for being 25 mm from the SoC.
Since v413 the gate reads the supply pins from the schematic itself. Its list and ours differ in detail (the source of bulk capacitors), so this stays.

Here the loads are the supply pins of the net in the schematic: pins named VCC, VDD, VBAT or VIN or typed as power input, and the pins of the
connectors. A capacitor above 1 uF may also stand at the source, an inductor or an output pin. The limits are those of the gate, unchanged:
3 mm up to 1 uF, 12 mm above. Two things fail:
  - a capacitor that is over its limit from every load of its net
  - a supply pin of an IC, module or card socket without a capacitor up to 1 uF within 3 mm. For the SoC and the DRAM one ball of the rail is
    enough. So a capacitor cannot leave its own load and pass at another one
Connectors need no capacitor of their own: they are outputs of this board. No list of capacitors or excuses is read.
Only rails that feed an SoC or DRAM ball and another load too are judged. On the others the gate is right, and nothing here changes it.
"""
import argparse
import math
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from rea_hardware import decap, hispeed, routing

ROOT = Path(__file__).resolve().parents[2]
SLUG = "tau-zero-rpi-clone"
SUPPLY = re.compile(r"(^|_)(A?VDD|A?VCC|VBAT|VIN)", re.I)
OUTPUT = re.compile(r"(OUT|LDO\d|DCDC\d)", re.I)
CONNECTOR = re.compile(r"(J|DP)\d")
CHIP = re.compile(r"(U|UW|UD|TF)\d+")
FAR = re.compile(r"(\w+) \([^)]*\) is [\d.]+ mm from (\S+)\.(\w+), the nearest (?:ball|supply pin) of its rail(?: \(bulk cap\))?")


def netlist(sch):
    """{net: {pin: "load", "connector" or "source"}} of the schematic."""
    with TemporaryDirectory() as tmp:
        out = Path(tmp) / "net.xml"
        subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", out, sch], check=True, capture_output=True, timeout=300)
        root = ElementTree.parse(out).getroot()
    nets = {}
    for net in root.iter("net"):
        pins = nets[net.get("name")] = {}
        for node in net.iter("node"):
            ref, name = node.get("ref"), node.get("pinfunction") or ""
            if CHIP.fullmatch(ref) and (SUPPLY.search(name) or node.get("pintype") == "power_in"):
                kind = "load"
            elif CONNECTOR.match(ref):
                kind = "connector"
            elif ref.startswith("L") or CHIP.fullmatch(ref) and OUTPUT.search(name):
                kind = "source"
            else:
                continue
            pins[f"{ref}.{node.get('pin')}"] = kind
    return nets


def limit(uf):
    return decap.HF_LIMIT_MM if uf is None or uf <= decap.HF_MAX_UF else decap.BULK_LIMIT_MM


class Loads:
    """caps: {ref: (nearest load, distance, limit)} of the capacitors that the gate judges. missing: loads without a capacitor."""

    def __init__(self, board, values, nets):
        self.caps, self.missing, self.net_of = {}, {}, {}
        at = {f"{p.ref}.{p.num}": p for p in board.pads}
        arrays = {a.ref for a in routing.arrays(board)}
        rep = decap.audit(board)
        judged = {c.ref: c.rail for c in rep.caps}
        for net in sorted(set(judged.values())):
            pins = nets.get(net, {})
            if not any(kind != "source" and pin.split(".")[0] not in arrays for pin, kind in pins.items()):
                continue
            lost = [pin for pin in pins if pin not in at or at[pin].net != net]
            rows = self.missing[net] = [f"{pin} is not on {hispeed.bare(net)} on the board" for pin in sorted(lost)]
            pins = {pin: kind for pin, kind in pins.items() if pin not in lost}
            small = []
            for cap in (p for p in board.pads if p.ref.startswith("C") and p.net == net):
                uf = decap.microfarads(values.get(cap.ref, ""))
                if limit(uf) == decap.HF_LIMIT_MM:
                    small.append(cap)
                if judged.get(cap.ref) == net:
                    ways = [(math.dist((cap.x, cap.y), (at[pin].x, at[pin].y)), pin) for pin, kind in pins.items()
                            if kind != "source" or limit(uf) != decap.HF_LIMIT_MM]
                    self.caps[cap.ref] = (*(min(ways)[::-1] if ways else (None, math.inf)), limit(uf))
                    self.net_of[cap.ref] = net
            groups = {}
            for pin, kind in pins.items():
                if kind == "load":
                    ref = pin.split(".")[0]
                    groups.setdefault(ref if ref in arrays else pin, []).append(pin)
            for name, balls in sorted(groups.items()):
                gap, cap = min(((math.dist((c.x, c.y), (at[b].x, at[b].y)), c.ref) for c in small for b in balls), default=(math.inf, "none"))
                if gap > decap.HF_LIMIT_MM:
                    rows.append(f"{name} has no {hispeed.bare(net)} capacitor up to 1 uF within {decap.HF_LIMIT_MM:g} mm (nearest {cap}, {gap:.2f} mm)")
        self.array_net = {net for net, rows in self.missing.items() if any(r.split()[0].split(".")[0] in arrays for r in rows)}

    def answer(self, message, most_mm):
        """(right, text) for a distance message of the gate: right when the capacitor is at a load. None for any other message.
        most_mm: board.critical turns the warning above 3 mm into an error for every value, so it asks for no more than that."""
        m = FAR.fullmatch(message)
        if not m or m[1] not in self.caps:
            return None
        pin, gap, most = self.caps[m[1]]
        most = min(most, most_mm)
        if pin is None:
            return False, "no load of its net found"
        text = f"nearest load {pin}, {gap:.1f} mm, limit {most:g} mm"
        return gap <= most and self.net_of[m[1]] not in self.array_net, text

    def failures(self):
        for ref, (pin, gap, most) in sorted(self.caps.items()):
            if gap > most:
                yield f"{ref} ({hispeed.bare(self.net_of[ref])}) is {gap:.2f} mm from its nearest load {pin}, limit {most:g} mm"
        for rows in self.missing.values():
            yield from rows


def load(pcb, sch=None):
    pcb = Path(pcb)
    return Loads(routing.load(pcb, pcb.with_suffix(".kicad_pro")), decap.values(pcb), netlist(sch or ROOT / f"hardware/{SLUG}.kicad_sch"))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("pcb", nargs="?", type=Path, default=ROOT / f"hardware/{SLUG}.kicad_pcb")
    found = load(cli.parse_args().pcb)
    for ref, (pin, gap, most) in sorted(found.caps.items()):
        print(f"{ref}: {pin} {gap:.2f} mm, limit {most:g}")
    bad = list(found.failures())
    for line in bad:
        print("ERROR", line)
    raise SystemExit(bool(bad))
