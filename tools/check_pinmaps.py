"""Compare numbered functions with manufacturer pin tables. See checks/v230/sources.csv."""
import argparse
import csv
from math import dist
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from rea_hardware import routing as rt
from rescope.frame import Frame

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--shared-six-layer", action="store_true", help="accepted for old callers, the default now")
parser.parse_args()
base = Path(__file__).resolve().parent
hw = base.parent / "hardware"
with tempfile.TemporaryDirectory() as tmp:
    file = Path(tmp) / "nets.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", file, hw / "tau-zero-rpi-clone.kicad_sch"], check=True)
    tree = ET.parse(file)
board = rt.load(hw / "tau-zero-rpi-clone.kicad_pcb")
rows = "ABCDEFGHJKLMNPRTUV"
expect = {}
grid = {}
for j, line in enumerate((base / "h616.map").read_text().splitlines()):
    if len(line.split()) != 21:
        raise ValueError(line)
    for i, name in enumerate(line.split()):
        if name != "-":
            pin = rows[j] + str(i + 1)
            expect.setdefault("U1", {})[pin] = name
            grid["U1", pin] = i * .65, j * .65
if len(expect["U1"]) != 284:
    raise ValueError("Incomplete ball map")
for refs, names in [
    ("U2","DCDC2 VIN3 LX3 DCDC3 SDA SCL RTCLDO VREF GND NC IRQ DLDO1 PWROK PWRON ALDO1 DCDC1 VIN1 LX1 LX2 VIN2 EPAD"),
    ("U3","EN GND LX IN FB"),
    ("U6","EN/UVLO OVLO AUXOFF FLT IN OUT DVDT GND ILM ITIMER"),
    ("U7","CC1 CC2 PORT VBUS_DET ADDR INT_N/OUT3 SDA/OUT1 SCL/OUT2 ID GND EN_N VDD"),
    ("U61","CS DO/IO1 WP/IO2 GND DI/IO0 CLK HOLD/IO3 VCC"),
    ("ANT1","Feed GND GND Feed"),
    ("ED11 ED12 ED28 ED29","1 2"), ("ED30","IO GND"), ("Q2","G S D"),
    # Rohm 2SK3018 Rev.B p1 numbers UMT3 from the source
    ("Q4 Q5","S G D"),
    ("ED7 ED9 ED10 ED15 ED17","I/O1 I/O2 GND I/O3 I/O4 NC NC GND NC NC"),
    ("ED2 ED3 ED4 ED13 ED14","K1 K2"), ("ED8","C A"),
    ("ED20 ED21 ED22 ED23 ED24 ED25 ED26 ED27","IO GND"),
    ("XS1","1 G 3 G"), ("YW1","OSC1 GND OSC2 GND"),
    # Epson TG-3541CE rev 3.0 p2
    ("Y3","OE VCC TEST OUT TEST NC TEST TEST GND NC"),
    ("TF1","DAT2 CD/DAT3 CMD VDD CLK VSS DAT0 DAT1 SW_B 10 SW_A 12 13 14"),
    ("HDMI1","TMDS_DATA2_SHIELD TMDS_DATA2+ TMDS_DATA2- TMDS_DATA1_SHIELD TMDS_DATA1+ TMDS_DATA1- "
     "TMDS_DATA0_SHIELD TMDS_DATA0+ TMDS_DATA0- TMDS_CLOCK_SHIELD TMDS_CLOCK+ TMDS_CLOCK- "
     "DDC/CEC_GND CEC SCL SDA UTILITY +5V HP_DETECT SHELL SHELL SHELL SHELL"),
    ("D1 D2 D17","K A"),
]:
    for ref in refs.split():
        expect[ref] = {str(i): name for i, name in enumerate(names.split(), 1)}
# TI SLVSFJ2B p4 top view, in the land frame. Local A1 is bottom left, matching the
# supplier placement reference rotated +90 degrees from the drawing.
for ref in ("U4", "U5", "U9"):
    expect[ref] = dict(A1="ON", A2="FLT", B1="VIN", B2="VOUT", C1="GND", C2="ILIM")
    for row, x in zip("ABC", (-.4, 0, .4)):
        for col, y in enumerate((.2, -.2), 1):
            grid[ref, row + str(col)] = x, y
for ref in ("TYPEC1","TYPEC2"):
    expect[ref] = dict(A1B12="GND", A4B9="VBUS", B8="SBU2", A5="CC1",
                       B7="DN2", A6="DP1", A7="DN1", B6="DP2", A8="SBU1",
                       B5="CC2", B4A9="VBUS", B1A12="GND")
    expect[ref].update({str(i):"SHIELD" for i in range(1,5)})
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(("ref","pin","expected","symbol","net","grid_error_mm","result"))
errors = []
for ref, table in expect.items():
    pads = {p.num:p for p in board.pads if p.ref == ref and p.num}
    frame = Frame(*board.footprints[ref])
    nodes = {p.get("pin"):p for p in tree.findall(".//node") if p.get("ref")==ref}
    if ref == "U61":
        # Winbond section 10.3 permits the isolated center metal.
        if pads.pop("9").net:
            raise ValueError("Unexpected center land net")
    if set(table) != set(pads) or set(table) != set(nodes):
        raise ValueError((ref, set(table)^set(pads), set(table)^set(nodes)))
    for pin, name in table.items():
        actual = nodes[pin].get("pinfunction","").removesuffix("_"+pin)
        delta = ""
        pad = pads[pin]
        if (ref,pin) in grid:
            # Compare in the land frame, so the map holds for any place, rotation and face.
            zero, at = (frame.local((q.x, q.y)) for q in (pads["A1"], pad))
            ox, oy = grid[ref,"A1"]
            x, y = grid[ref,pin]
            delta = round(dist((at[0]-zero[0],at[1]-zero[1]),(x-ox,y-oy)),6)
        ok = actual.replace("~{","").replace("}","")==name
        writer.writerow([ref,pin,name,actual,pad.net,delta,"mismatch" if not ok else "grid review" if delta != "" and delta > .001 else "mapped"])
        if delta != "" and delta > .001:
            errors.append((ref, pin, "grid drift", delta))
        if not ok:
            errors.append((ref,pin,name,actual,delta))
if errors:
    raise SystemExit(str(errors[:10]))

# ED16 is the part of ED8, but the pins of its symbol have no names on purpose: with "C" KiCad would rename the reset net Net-(ED16-C), and
# boards, critical.json, control_paths.py and power_screen.py know it by the ball of U1. So it is held to ED8's code and land pattern, and to its nets.
parts = {c.get("ref"): (next(f.text for f in c.iter("field") if f.get("name") in ("LCSC", "LCSC Part")), c.findtext("footprint")) for c in tree.iter("comp") if c.get("ref") in ("ED8", "ED16")}
if parts["ED16"] != parts["ED8"]:
    raise SystemExit(f"ED16 is not the part of ED8: {parts}")
for source in ({(n.get("ref"), n.get("pin")): net.get("name") for net in tree.iter("net") for n in net.iter("node")}, {(p.ref, p.num): p.net for p in board.pads}):
    if source["ED16", "1"] != source["U1", "A16"] or source["ED16", "2"] != "GND":
        raise SystemExit("ED16: pin 1 belongs on RESET of U1, pin 2 on GND")

# Connector contact pitch, shield and header power assignment. These do not
# establish which way an external cable has its contacts exposed.
for ref, count, pitch in [("J1",24,.50),("HDMI1",19,.40),("DP40",40,2.54)]:
    pads = {p.num:p for p in board.pads if p.ref==ref and p.num}
    frame = Frame(*board.footprints[ref])
    first = frame.local((pads["1"].x, pads["1"].y))
    for i in range(count):
        at = frame.local((pads[str(i+1)].x, pads[str(i+1)].y))
        expected = {"J1":(i*pitch,0), "HDMI1":(-i*pitch,0),
                    "DP40":((i//2)*pitch,-(i%2)*pitch)}[ref]
        if dist((at[0]-first[0],at[1]-first[1]), expected) > .001:
            raise SystemExit(f"{ref}.{i+1} pitch")
    if ref=="DP40":
        for net, numbers in [("ACC_5V",[2,4]),("+3V3",[1,17]),("GND",[6,9,14,20,25,30,34,39])]:
            if sorted(int(n) for n,p in pads.items() if p.net==net) != numbers:
                raise SystemExit(f"Header mismatch {net}")
    if ref=="J1":  # table in firmware/BRINGUP.md. 25 and 26 are the shield lands
        for net, numbers in [("ACC_5V",[1,12,23]),("+3V3",[9]),("GND",[2,7,8,10,13,19,21,22,24,25,26])]:
            if sorted(int(n) for n,p in pads.items() if p.net==net) != numbers:
                raise SystemExit(f"FPC mismatch {net}")

# Silergy SY8089/A Rev 0.9A p.9. Check the lands relative to pin 2 in the land frame,
# independently of the cached distributor pattern.
u3 = {p.num: p for p in board.pads if p.ref == "U3" and p.num}
offsets = {"1": (-.95, 0), "2": (0, 0), "3": (.95, 0), "4": (.95, -2.40), "5": (-.95, -2.40)}
if set(u3) != set(offsets):
    raise SystemExit("U3 numbering")
frame = Frame(*board.footprints["U3"])
other = {"F.Cu": "B.Cu", "B.Cu": "F.Cu"}[frame.layer]
zero = frame.local((u3["2"].x, u3["2"].y))
for number, offset in offsets.items():
    pad = u3[number]
    at = frame.local((pad.x, pad.y))
    corners = [frame.local(q) for q in pad.geom().exterior.coords]
    size = [max(c) - min(c) for c in zip(*corners, strict=True)]
    if (not pad.on(frame.layer) or pad.on(other) or dist((at[0] - zero[0], at[1] - zero[1]), offset) > .001
            or dist(size, (.55, .80)) > .001):
        raise SystemExit(f"U3.{number} land or orientation")
