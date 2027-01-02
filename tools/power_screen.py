"""Check source nodes against exported nets and bound power and thermal assumptions."""
from pathlib import Path
import itertools
import json
import subprocess
import tempfile
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "nets.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml",
                    "-o", str(path), str(root / "hardware/tau-zero-rpi-clone.kicad_sch")], check=True)
    xml = ET.parse(path)
nodes = {}
for net in xml.findall(".//net"):
    name = net.get("name").split("/")[-1]
    nodes.setdefault(name, []).append(sorted(c.get("ref")+"."+c.get("pin") for c in net))
expected = {
    "TYPEC1_VBUS": "TYPEC1.A4B9 TYPEC1.B4A9 U6.5 C5.1 C58.1", "+5V": "C40.1 C44.1 U6.6 U8.10 R52.1 U2.17 U2.2 U2.20 U3.4 U10.6 C55.1 C59.1",
    "+5V1": "U8.6 U4.B1 U5.B1 U9.B1 U9.A1 C50.1 R50.1", "ACC_5V": "U9.B2 C51.1 C52.1 C3.1 J1.1 J1.12 J1.23 DP40.2 DP40.4", "Net-(U9-ILIM)": "U9.C2 R54.1", "Net-(U8-FB)": "U8.4 R50.2 R51.1", "Net-(U8-EN)": "U8.1 R52.2 R53.1", "Net-(U8-L1)": "U8.9 L3.1", "Net-(U8-L2)": "U8.7 L3.2",
    "Net-(U2-LX1)": "U2.18 LP1.1", "Net-(U2-LX2)": "U2.19 LP2.1",
    "Net-(U2-LX3)": "U2.3 LP3.1", "Net-(U3-LX)": "U3.3 L2.1",
    "+0V9_VDD_CPU": "LP2.2 U2.1", "+0V9_VDD_SYS": "LP1.2 U2.16",
    "+1V35_VCC_DRAM": "LP3.2 U2.4 U1.L10 UD1.B2 CS21.1", "+1V8": "U2.15 U1.D11 U1.D12 U1.F18 U1.L14 U10.4 R56.1 RP5.1 RP7.1 RS7.1", "+1V8_AVCC": "U10.1 U10.2 U1.D18 U1.H17 U1.H20 C56.1 C57.1 R55.1",
    "+3V3_VCC_IO": "U2.12 R39.1 R42.2 RS9.1 U5.A1",
    "+3V3": "L2.2 UW1.9 UW1.22 U1.D7 R5.1 R6.1 J1.9 C11.1 C12.1 RW22.1", "WL_LPO_VCC": "RW22.2 CW27.1 Y3.1 Y3.2 Y3.3", "USB1_VBUS": "U4.B2", "HDMI_5V": "U5.B2",
    "ILIM": "U6.9 RE2.1", "EF_DVDT": "U6.7 CE1.1", "EF_OVLO": "U6.2 R47.2 R48.1 CE2.1",
    "Net-(U3-EN)": "R39.2 R46.1 U3.1",
    "GND": "CE2.2 CS21.2 C58.2 C59.2 ED16.2 U10.3 U10.5 U10.7 C55.2 C56.2 C57.2 R55.2 R56.2 U8.2 U8.3 U8.8 R51.2 R53.2 RE2.2 R46.2 Y3.5 Y3.7 Y3.8 Y3.9 RW10.2 CP12.2 U6.8 U4.C1 U5.C1 U9.C1 R54.2 U2.21 U2.9 U3.2",
    "USB1_VBUS_EN": "U4.A1 Q2.3 R44.1", "Net-(U4-ILIM)": "U4.C2 R45.1",
    "Net-(U5-ILIM)": "U5.C2 RH12.1",
    "WL_LPO": "RW9.2 RW10.1 UW1.24", "WL_LPO_OSC": "Y3.4 RW9.1",
    "PMU_IRQ_N": "U2.11 U1.F1 R42.1", "PMU_SDA": "U2.5 RP7.2 U1.B18",
    "PMU_SCK": "U2.6 RP5.2 U1.C18", "Net-(U2-VREF)": "U2.8 CP12.1",
    "AP_RESET_N": "U2.13 RS1.2", "Net-(U1C-~{RESET})": "U1.A16 CS3.1 RS1.1 RS7.2 SW1.1 ED16.1",
    "Net-(U1C-FEL)": "RS9.2 TP1.1 U1.B17 SW2.1",
}
for name, required in expected.items():
    pins, = nodes[name]
    if missing := set(required.split()) - set(pins):
        raise SystemExit(f"{name} missing {missing}")
values = {p.get("ref"):p.findtext("value") for p in xml.findall(".//comp")}
for ref, value in {"R39":"10k","R46":"100k","RE2":"1.27k","R42":"4.7k","CP12":"1uF","RP5":"2.2k","RP7":"2.2k",
                   "R40":"45.3k","R41":"10k","R45":"1.5k","R54":"1.5k","RH12":"4.7k","R49":"100k","RH2":"1.8k","RH4":"1.8k","RH13":"10k","RH14":"10k","C40":"22uF","C44":"10uF","CE1":"3.3nF","CE2":"1nF",
                   "R50":"90.9k","R51":"10k","R52":"27k","R53":"10k","C45":"22uF","C46":"22uF","C47":"22uF","C48":"22uF","C49":"22uF","L3":"0.47uH","R10":"5.1pF","CW28":"DNP","CW29":"2.2nH","RW22":"10k","CW27":"1uF","L2":"1.5uH","R55":"1.5k","R56":"10k","C55":"2.2uF","C56":"4.7uF","C57":"4.7uF","CP1":"22uF","CP6":"22uF","CP9":"22uF","CS3":"100nF","CS21":"10uF","C58":"100nF","C59":"10uF"}.items():
    if values.get(ref) != value:
        raise SystemExit(f"Check {ref}, expected {value}")
AUX = 5.5 / 1000 + 2 * 5.5 / 1800  # 5.5 mA stay as a reserve (R49 was 1k, is 100k), and the RH2/RH4 DDC pulls
LIMIT = 3.334 / 1.27  # TPS25947 Eq 7 with RE2
# TI SLVSFC9C 6.5: 11 % over 750-1650 ohm. RE2: 0.5 % and 200 ppm/K over 60 K. The source supplies 3 A.
WORST = LIMIT * 1.11 / (.995 * (1 - 200e-6 * 60))
if WORST > 3:
    raise SystemExit(f"eFuse limit reaches {WORST:.3f} A, above the 3 A source")
cases = []
# Hypothetical lumped scenarios only. V is at the protected bus. External
# loads leave the board. All regulator input power becomes local heat.
for v, host, local, eta, ambient, theta in itertools.product(
        [4.75, 5], [.5, 1.18 * 1.5**-1.072], [3, 7], [.8, .92], [25, 45], [8, 18]):
    external = (host + .055 + AUX) * 5.045 / (v * .9)  # sink, bleeder and both DDC pulls through U8, tools/rescope/five_volt.py
    heat = local / eta
    current = external + heat / v
    cases.append(dict(bus_V=v, host_A=host, hdmi_A=.055, auxiliary_A=AUX, rail_load_W=local, efficiency=eta,
                      ambient_C=ambient, assumed_board_K_W=theta, bus_A=current,
                      headroom_to_nominal_limit_A=LIMIT-current, local_W=heat,
                      lumped_C=ambient+theta*heat))
print(json.dumps({"scope": "Assumed corners only, excludes wiring, switch losses and local hotspots",
                  "pins": {n:nodes[n][0] for n in expected}, "efuse_limit_A": {"nominal": LIMIT, "worst": WORST, "ceiling": 3}, "cases": cases}, indent=2))
