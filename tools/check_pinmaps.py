"""Compare numbered functions with manufacturer pin tables. See checks/v230/sources.csv."""
import csv
from math import dist
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from rea_hardware import routing as rt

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
            grid["U1", pin] = j * .65, -i * .65
for line in (base / "cyw43438.map").read_text().splitlines():
    pin, name, x, y = line.split()
    expect.setdefault("U60", {})[pin] = name
    grid["U60", pin] = float(x) / 1000, -float(y) / 1000
if len(expect["U1"]) != 284 or len(expect["U60"]) != 63:
    raise ValueError("Incomplete ball map")
for refs, names in [
    ("U2","DCDC2 VIN3 LX3 DCDC3 SDA SCL RTCLDO VREF GND NC IRQ DLDO1 PWROK PWRON ALDO1 DCDC1 VIN1 LX1 LX2 VIN2 EPAD"),
    ("U3","EN GND LX IN FB"),
    ("U6","EN/UVLO OVLO AUXOFF FLT IN OUT DVDT GND ILM ITIMER"),
    ("U7","CC1 CC2 PORT VBUS_DET ADDR INT_N/OUT3 SDA/OUT1 SCL/OUT2 ID GND EN_N VDD"),
    ("U61","CS DO/IO1 WP/IO2 GND DI/IO0 CLK HOLD/IO3 VCC"),
    ("FL1","IN GND OUT GND"), ("ANT1","Feed GND GND Feed"),
    ("ED11 ED12","IO1 GND IO2 IO2 VBUS IO1"), ("Q2 Q4 Q5","G S D"),
    ("ED7 ED9 ED10 ED15 ED16 ED17","I/O1 I/O2 GND I/O3 I/O4 NC NC GND NC NC"),
    ("ED2 ED3 ED4 ED13 ED14","K1 K2"), ("ED8 ED18","C A"),
    ("ED20 ED21 ED22 ED23 ED24 ED25 ED26 ED27","IO GND"),
    ("XS1","1 G 3 G"), ("Y2","1 GND 3 GND"), ("Y3","OE GND OUT VDD"),
    ("TF1","DAT2 CD/DAT3 CMD VDD CLK VSS DAT0 DAT1 SW_B 10 SW_A 12 13 14"),
    ("HDMI1","TMDS_DATA2_SHIELD TMDS_DATA2+ TMDS_DATA2- TMDS_DATA1_SHIELD TMDS_DATA1+ TMDS_DATA1- "
     "TMDS_DATA0_SHIELD TMDS_DATA0+ TMDS_DATA0- TMDS_CLOCK_SHIELD TMDS_CLOCK+ TMDS_CLOCK- "
     "DDC/CEC_GND CEC SCL SDA UTILITY +5V HP_DETECT SHELL SHELL SHELL SHELL"),
    ("D1 D2 D17","K A"),
]:
    for ref in refs.split():
        expect[ref] = {str(i): name for i, name in enumerate(names.split(), 1)}
# TI SLVSFJ2B p4 top view. Local A1 is bottom left, matching the
# supplier placement reference rotated +90 degrees from the drawing.
shared = sys.argv[1:] == ["--shared-six-layer"]
switches = (("U4", 0), ("U5", 90)) if shared else (("U4", 90), ("U5", 180))
for ref, angle in switches:
    if shared and board.footprints[ref][3] != "B.Cu":
        raise SystemExit(f"{ref} expected on bottom")
    expect[ref] = dict(A1="ON", A2="FLT", B1="VIN", B2="VOUT", C1="GND", C2="ILIM")
    if abs((board.footprints[ref][2] - angle + 180) % 360 - 180) > .001:
        raise SystemExit(f"{ref} fitted orientation changed")
    for row, x in zip("ABC", (-.4, 0, .4)):
        for col, y in enumerate((.2, -.2), 1):
            if shared:  # Mirror Y before applying PCB rotation on the back.
                y = -y
            grid[ref, row + str(col)] = {0: (x, y), 90: (y, -x), 180: (-x, -y)}[angle]
for ref in ("TYPEC1","TYPEC2"):
    expect[ref] = dict(A1B12="GND", A4B9="VBUS", B8="SBU2", A5="CC1",
                       B7="DN2", A6="DP1", A7="DN1", B6="DP2", A8="SBU1",
                       B5="CC2", B4A9="VBUS", B1A12="GND")
    expect[ref].update({str(i):"SHIELD" for i in range(1,5)})
if shared:
    # The AP6212 and DDR3L need independent maps. Never reuse the CYW43438 table.
    expect = {ref: expect[ref] for ref in (
        "U1", "U2", "U3", "U4", "U5", "U6", "U7", "U61", "ANT1",
        "TYPEC1", "TYPEC2", "ED11", "ED12", "Q2", "Q4", "Q5", "TF1", "Y3"
    )}
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(("ref","pin","expected","symbol","net","grid_error_mm","result"))
errors = []
for ref, table in expect.items():
    pads = {p.num:p for p in board.pads if p.ref == ref and p.num}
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
            zero = pads["A1"]
            ox, oy = grid[ref,"A1"]
            x, y = grid[ref,pin]
            delta = round(dist((pad.x-zero.x,pad.y-zero.y),(x-ox,y-oy)),6)
        ok = actual.replace("~{","").replace("}","")==name
        writer.writerow([ref,pin,name,actual,pad.net,delta,"mismatch" if not ok else "grid review" if delta != "" and delta > .001 else "mapped"])
        if delta != "" and delta > .001:
            errors.append((ref, pin, "grid drift", delta))
        if not ok:
            errors.append((ref,pin,name,actual,delta))
if errors:
    raise SystemExit(str(errors[:10]))

# Connector contact pitch, shield and header power assignment. These do not
# establish which way an external cable has its contacts exposed.
for ref, count, pitch in [("J1",24,.50),("HDMI1",19,.40),("DP40",40,2.54)]:
    pads = {p.num:p for p in board.pads if p.ref==ref and p.num}
    for i in range(count):
        p, first = pads[str(i+1)], pads["1"]
        expected = {"J1":(0,i*pitch), "HDMI1":(i*pitch,0),
                    "DP40":(-(i//2)*pitch,(i%2)*pitch)}[ref]
        if dist((p.x-first.x,p.y-first.y), expected) > .001:
            raise SystemExit(f"{ref}.{i+1} pitch")
    if ref=="DP40":
        for net, numbers in [("+5V",[2,4]),("+3V3",[1,17]),("GND",[6,9,14,20,25,30,34,39])]:
            if sorted(int(n) for n,p in pads.items() if p.net==net) != numbers:
                raise SystemExit(f"Header mismatch {net}")

# Silergy SY8089/A Rev 0.9A p.9. Check the actual six-layer bottom
# orientation and lands relative to pin 2, independently of the cached distributor pattern.
if shared:
    u3 = {p.num: p for p in board.pads if p.ref == "U3" and p.num}
    offsets = {"1": (-.95, 0), "2": (0, 0), "3": (.95, 0),
               "4": (.95, 2.40), "5": (-.95, 2.40)}
    if set(u3) != set(offsets):
        raise SystemExit("U3 numbering")
    for number, offset in offsets.items():
        pad = u3[number]
        x0, y0, x1, y1 = pad.geom().bounds
        relative = (pad.x - u3["2"].x, pad.y - u3["2"].y)
        if (not pad.on("B.Cu") or pad.on("F.Cu") or dist(relative, offset) > .001
                or dist((x1 - x0, y1 - y0), (.55, .80)) > .001):
            raise SystemExit(f"U3.{number} land or orientation")
