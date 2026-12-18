"""Compare UD1 with SK hynix Rev 1.1 §2.1.1, top view. Export CSV to stdout."""
from pathlib import Path
from xml.etree import ElementTree as ET
import sys
import tempfile
import subprocess
import csv
import re
from math import dist
from rea_hardware import routing as rt

# Columns 6 and 7 unpopulated. Asterisk denotes channel suffix.
rows = [
    "DNU DNU VSS VDD2 ZQ0 NC VDD2 VSS DNU DNU",
    "DNU DQ0* VDDQ DQ7* VDDQ VDDQ DQ15* VDDQ DQ8* DNU",
    "VSS DQ1* DMI0* DQ6* VSS VSS DQ14* DMI1* DQ9* VSS",
    "VDDQ VSS DQS0_T* VSS VDDQ VDDQ VSS DQS1_T* VSS VDDQ",
    "VSS DQ2* DQS0_C* DQ5* VSS VSS DQ13* DQS1_C* DQ10* VSS",
    "VDD1 DQ3* VDDQ DQ4* VDD2 VDD2 DQ12* VDDQ DQ11* VDD1",
    "VSS ODT_CA* VSS VDD1 VSS VSS VDD1 VSS NC VSS",
    "VDD2 CA0* NC CS0* VDD2 VDD2 CA2* CA3* CA4* VDD2",
    "VSS CA1* VSS CKE0* NC CK_T* CK_C* VSS CA5* VSS",
    "VDD2 VSS VDD2 VSS NC NC VSS VDD2 VSS VDD2",
]
labels = "A B C D E F G H J K N P R T U V W Y AA AB".split()
columns = [1, 2, 3, 4, 5, 8, 9, 10, 11, 12]
pcb, = (Path(__file__).resolve().parents[1] / "hardware").glob("*.kicad_pcb")
with tempfile.TemporaryDirectory() as td:
    xml = Path(td) / "nets.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", xml, pcb.with_suffix(".kicad_sch")], check=True, stdout=sys.stderr)
    tree = ET.parse(xml)
pins = {p.get("pin"): p.get("pinfunction") for p in tree.findall("./nets/net/node[@ref='UD1']")}
board = rt.load(pcb)
x0,y0,*_ = board.footprints["UD1"]
pads = {p.num: p for p in board.pads if p.ref == "UD1"}
writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["ball", "expected", "symbol", "net", "center_error_mm", "review"])
errors = []
lanes = {}
for j, row in enumerate(labels):
    pattern = rows[min(j, 19-j)].replace("*", "_A" if j < 10 else "_B")
    if row == "T":
        pattern = pattern.replace("NC", "RESET_N")
    if row == "AB":
        pattern = pattern.replace("ZQ0 NC", "VSS VSS")
    for i, target in zip(columns, pattern.split(), strict=True):
        name = row + str(i)
        p = pads[name]
        label = pins[name].removesuffix("_"+name).replace("~{", "").replace("}", "")
        if label == "NC_"+name:
            label = "NC"
        net = p.net.split("/")[-1]
        notes = []
        if label != target:
            errors.append(name)
        if target.startswith("CS") and pins[name].startswith("~"):
            errors.append(name)
        if target in ("NC", "DNU") and not net.startswith("unconnected-"):
            notes.append("external connection")
            if target == "DNU":
                errors.append(name)
        row_index = j + 2 * (j >= 10)
        error = dist((p.x,p.y),(x0+(i-6.5)*.8,y0+(row_index-10.5)*.65))
        if error > 1e-6:
            notes.append("off nominal grid")
            errors.append(name + " grid drift")
        supply = {"VSS":"GND", "VDD1":"VDD18_LPDDR", "VDDQ":"+1V1_VCC_DRAM", "VDD2":"+1V1_VCC_DRAM"}
        if target in supply and supply[target] != net:
            errors.append(name)
        dq = re.fullmatch(r"DQ(\d+)_([AB])", target)
        if dq:
            lane = (dq[2],int(dq[1])//8)
            lanes.setdefault(lane, []).append(int(net.removeprefix("DDR_DQ")))
        writer.writerow([name, target, pins[name], net, round(error,6), ", ".join(notes)])
for (ch, byte), bits in lanes.items():
    group = min(bits)//8
    if sorted(bits) != list(range(8*group,8*group+8)):
        errors.append(str(bits))
    for pin, signal in [(f"DMI{byte}",f"DDR_DM{group}"), (f"DQS{byte}_T",f"DDR_DQS{group}_P"),
                        (f"DQS{byte}_C",f"DDR_DQS{group}_N")]:
        ball, = [n for n,v in pins.items() if v == f"{pin}_{ch}_{n}"]
        if pads[ball].net != signal:
            errors.append(ball)
if errors or len(pads) != 200 or set(pins) != set(pads) or len(lanes) != 4:
    raise SystemExit(f"Audit failed {errors}")
