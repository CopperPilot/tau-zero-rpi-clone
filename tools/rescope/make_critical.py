"""Write rea/critical.json, the profile of board.critical, for the six-layer DDR3L board.

    PYTHONPATH=<rea-hardware>/src python tools/rescope/make_critical.py [--check]
    PYTHONPATH=<rea-hardware>/src python tools/rescope/make_critical.py --approve-checklist "who and why"

Parts and nets come from the schematic, the plane order from rea/spec.yaml, and positions (antenna window, plane
corridors) from the board. Run it again after a change to any of them. --check only compares.

Limits, land drawings, body sizes and capacitor curves come from rea/critical-limits.json, each with its reference.
Nothing is read back from critical.json. tools/rescope/limits.py compares every limit with the ten-layer board.
Supply balls come from the fixed lists below, taken from the datasheets. The approved checklist hash comes from
rea/checklist-approval.json, which only --approve-checklist writes.
Taken from the six-layer profiles: groups (spec.yaml), protection, local_routes, clamps, pin_tables, package_keepouts,
rf_path (antenna-6l.json), drawing assignments (lands-6l.json).
Sources for the rest are in the ``source`` fields and next to the numbers below. Letters are document pages:
  H  H616 datasheet v1.0            X  AXP313A v1.0 (DCDC 1.5/3/2 A)     A  AMPAK AP6212 v2.3
  C  CYW43438 002-14796, the chip in the AP6212                          D  Samsung K4B4G1646E Rev 1.1
  W  Winbond W634GU6MB A01 section 8.2.1, the JESD79-3 DDR3L power-up sequence (D omits it)
  E  Epson TG-3541CE rev 3.0        B  Silergy SY8089 0.9A

Removed from the ten-layer LPDDR4 profile, because the item is not on this board:
  jlc_hdi              No HDI stack. The six-layer stack, drills and lands are judged by board.jlc_6l and via_lands, slot
                       rings, drill edges and BGA land gaps by tools/rescope/process_checks.py.
                       Its "manufacturing" review goes with it. Checklist items 07.x and 08.x ask for the same evidence.
  package_keepouts U60 The CYW43438 is inside the AP6212, whose datasheet gives no keep-out. TF1 takes its place.
  groups DQS2/3, BYTE2/3, CKE1, CS1    The DDR3L part is one x16 rank.
  dc rail VDD18_LPDDR, startup dram-vdd1/vdd2    DDR3L has one supply (VDD = VDDQ).
  startup sdio-core, mlcc CW6    RF_CORE and the PA supply are not brought out of the module.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import xml.etree.ElementTree as ET

import yaml

from rea_hardware.gates import critical

if __package__:
    from . import antenna, five_volt, load_floors
    from .frame import layer
    from .usb import refs
else:
    import antenna
    import five_volt
    import load_floors
    from frame import layer
    from usb import refs

ROOT = Path(__file__).resolve().parents[2]
STEM = "tau-zero-rpi-clone"
OUT = ROOT / "rea/critical.json"
LIMITS = ROOT / "rea/critical-limits.json"
CHECKLIST = ROOT / "rea/checklist.json"
APPROVAL = ROOT / "rea/checklist-approval.json"
USBC = "/Dual USB-C Power and Data, Status LEDs/"
RADIO = "/Wi-Fi BT AP6212/"
HDMI_5V = "/Mini-HDMI, MicroSD Slot, 40-Pin GPIO & 24-Pin FPC/HDMI_5V"
DXIN = "/Allwinner H616 SoC Core, 24MHz Clock & SPI0 NOR Boot Flash/DXIN"
DRAM, SYS, CPU, IO, AVCC = "+1V35_VCC_DRAM", "+0V9_VDD_SYS", "+0V9_VDD_CPU", "+3V3_VCC_IO", "+1V8_AVCC"


# Supply balls by rail. H pp 21-26, ball table: VDD_SYS with VDD_GPU and VDD_GPUFB, VDD_CPU with VDD_CPUFB, VCC_IO/PC/PI/EPHY/
# USB on 3.3 V, VCC_DCXO/PLL/HDMI and VDD18_DRAM on +1V8, AVCC, AC_AVCC and VCC_TV on +1V8_AVCC (U10, +/-1 %). AGND H18 and the GND balls on GND.
# D p6 to p8, ball table: VDD and VDDQ, VSS and VSSQ. A pin table: GND pins of the module.
BALLS = {
    "U1": {SYS: "F8 F9 F10 F11 F12 F13 G8 G9 G10 G11 G12", CPU: "H8 H9 J8 J9 J10 J11 L8", IO: "D10 E18 F5 J6 M18",
           "+1V8": "D11 D12 F18 L14", AVCC: "D18 H17 H20", DRAM: "L9 L10 L11 L12 L13",
           "GND": "A1 A10 A18 A21 B6 B16 D19 F14 F15 G13 G14 G15 H10 H11 H12 H13 H14 H15 H18 H19 J12 J13 J14 J15 K8 K9 K10 K11 "
                  "K12 K13 K14 K15 L21 M1 M2 M3 N6 N9 N12 N15 N18 P3 R5 R21 T1 T3 T8 T10 T15 T17 U6 U13 V1 V5 V12 V19 V21"},
    "UD1": {DRAM: "A1 A8 B2 C1 C9 D2 D9 E9 F1 G7 H2 H9 K2 K8 N1 N9 R1 R9",
            "GND": "A9 B1 B3 B9 D1 D8 E1 E2 E8 F9 G1 G8 G9 J2 J8 M1 M9 P1 P9 T1 T9"},
    "UW1": {"GND": "1 3 20 31 33 36"},
}

class Design:
    """Fitted parts and nets of the schematic. The board is checked against this, so it is not read from the board."""

    def __init__(self, sch):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "net.xml"
            subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", path, sch],
                           check=True, capture_output=True, timeout=120)
            root = ET.parse(path).getroot()
        self.code = {}
        self.value = {c.get("ref"): c.findtext("value") for c in root.findall("./components/comp")}
        self.capacitors = {c.get("ref") for c in root.findall("./components/comp") if c.find("libsource").get("part") == "C"}
        for comp in root.findall("./components/comp"):
            fields = {f.get("name"): (f.text or "").strip() for f in comp.findall("./fields/field")}
            code = fields.get("LCSC") or fields.get("LCSC Part")
            if code and not any(p.get("name") == "dnp" for p in comp.findall("property")):
                self.code[comp.get("ref")] = code
        self.net = {f"{n.get('ref')}.{n.get('pin')}": net.get("name")
                    for net in root.findall("./nets/net") for n in net.findall("node")}

    def refs(self, code):
        return sorted(r for r, c in self.code.items() if c == code)

    def balls(self, ref, net):
        """The datasheet's supply balls. The schematic must put exactly these on the net."""
        want = {f"{ref}.{p}" for p in BALLS[ref][net].split()}
        found = {p for p, n in self.net.items() if n == net and p.split(".")[0] == ref}
        if want != found:
            raise ValueError(f"{net} on {ref}: datasheet balls missing {sorted(want - found)}, unexpected {sorted(found - want)}")
        return sorted(want)


# Bodies that the ten-layer profile did not have. The maximum stands for both sizes where only that was recorded.
BODIES = {
    "C851667": dict(size_mm=[.6, .3], max_size_mm=[.63, .33], spacing_class='0201',
                    source="Yageo RC_L datasheet, RC0201 outline, 0.60 ±0.03 x 0.30 ±0.03 mm"),
    "C295794": dict(size_mm=[.6, .3], max_size_mm=[.63, .33], spacing_class='0201',
                    source="Yageo RC_L datasheet, RC0201 outline, 0.60 ±0.03 x 0.30 ±0.03 mm"),
    "C295718": dict(size_mm=[.6, .3], max_size_mm=[.63, .33], spacing_class='0201',
                    source="Yageo RC_L datasheet, RC0201 outline, 0.60 ±0.03 x 0.30 ±0.03 mm"),
    "C852949": dict(size_mm=[1, .5], max_size_mm=[1.1, .55], spacing_class="0402",
                    source="Yageo RT0402 dimensions and ordering pp 2,5, as C852795"),
    "C2940213": dict(size_mm=[7.5, 13.3], max_size_mm=[7.6, 13.4], spacing_class="BGA",
                     source="Samsung K4B4G1646E Rev 1.1 p6, 7.50 x 13.30 +/-0.10 mm"),
    "C2798300": dict(size_mm=[12, 12], max_size_mm=[12.1, 12.1], spacing_class="QFN",
                     source="AMPAK AP6212 v2.3 p13, 12 x 12 +/-0.1 mm. QFN spacing row as in parts.py"),
    "C22624": dict(size_mm=[1.8, 1.4], spacing_class="SOT", source="CJ B5819WS Rev E p3, maximum body, as in parts.py"),
    "C2836598": dict(size_mm=[1.6, 1.6], spacing_class="QFN", source="TI TUSB320LI RWB0012A, as in parts.py"),
    "C335103": dict(size_mm=[.6, .3], max_size_mm=[.69, .39], spacing_class="0201", source="Murata GRM035R60J475ME15-01A p2, 0.6 +/-0.09 x 0.3 +/-0.09 mm, 0.5 mm high"),
    "C6204143": dict(size_mm=[.6, .3], max_size_mm=[.69, .39], spacing_class="0201", source="Murata GRM035R61C225ME01-01A p1, 0.6 +/-0.09 x 0.3 +/-0.09 mm, 0.5 +/-0.05 mm high"),
    "C5140319": dict(size_mm=[.6, .3], max_size_mm=[.69, .39], spacing_class="0201", source="Murata product page of GRM035C80J225ME01, 30 Dec 2026, 0.6 +/-0.09 x 0.3 +/-0.09 mm, 0.5 +/-0.05 mm high"),
    "C2981729": dict(size_mm=[.6, .3], max_size_mm=[.69, .39], spacing_class="0201", source="Murata product page of GRT033C81A105ME13, 30 Dec 2026, 0.6, 0.3 and 0.3 mm high, each +/-0.09"),
    "C2169138": dict(size_mm=[.6, .3], max_size_mm=[.69, .39], spacing_class="0201", source="Taiyo Yuden product page of MSASL063BC6474KFNB33, 30 Dec 2026, 0.6, 0.3 and 0.3 mm high, each +/-0.09"),
    "C161457": dict(size_mm=[.6, .3], max_size_mm=[.63, .33], spacing_class="0201", source="Murata product page of GRM033C80J224ME90, 30 Dec 2026, 0.6, 0.3 and 0.3 mm high, each +/-0.03"),
    "C50311081": dict(size_mm=[1.0, .5], max_size_mm=[1.1, .6], spacing_class="0402", source="Abracon AANI-CH-0070, revised 10-23-26, p3, 1.00 x 0.50 +/-0.10 mm, height 0.40 +/-0.05 mm"),
    "C541189": dict(size_mm=[.6, .3], max_size_mm=[.63, .33], spacing_class="0201", source="Yageo NP0 V.21 table 1, 0201: 0.6 x 0.3 +/-0.03 mm, 0.3 mm high"),
    "C1329438": dict(size_mm=[.6, .3], max_size_mm=[.63, .33], spacing_class="0201", source="Murata JELF243C-0021H-01 p5, 0.6 x 0.3 +/-0.03 mm, 0.4 mm high"),
    "C461221": dict(size_mm=[.3, .6], max_size_mm=[.325, .625], spacing_class="0201", source="Nexperia PESD5V0R1BSF, 7 May 2015, p7, 0.30 x 0.60 +/-0.025 mm, 0.32 mm high at most, long axis vertical"),
    "C436349": dict(size_mm=[1.0, .6], max_size_mm=[1.1, .7], spacing_class="0402", source="TI SLVSBO7O drawing DPY0002A p34, 1.0 x 0.6 +/-0.1 mm, at most 0.45 mm high"),
    "C2443373": dict(size_mm=[1.0, .6], spacing_class="0402", source="Nexperia PESD24VF1BL SOD882, as in parts.py"),
    "C5122469": dict(size_mm=[2.5, 2.0], max_size_mm=[2.7, 2.2], spacing_class="1206",
                     source="Cybermax CMLO252010T p1, +/-0.2 mm. 1206 spacing row as in parts.py"),
    "C24383011": dict(size_mm=[2.5, 2.0], max_size_mm=[2.7, 2.2], spacing_class="1206",
                      source="Abracon AOTA-B252010S p3, +/-0.2 mm. 1206 spacing row as for the other inductors"),
    "C2870458": dict(size_mm=[2.0, 2.0], max_size_mm=[2.1, 2.1], spacing_class="QFN", source="TI TLV767 SLVSE84D drawing DRV0006A, 2.0 +/-0.1 mm"),
    "C907837": dict(size_mm=[2.6, 1.1], spacing_class="QFN", source="TECH PUBLIC RCLAMP0524P p5, maximum body, as in parts.py"),
    "C315248": dict(size_mm=[1.0, .5], max_size_mm=[1.2, .7], spacing_class="0402",
                    source="Samsung CL05A106MP5NUNC product page, 1.00 +/-0.20 x 0.50 +/-0.20 mm"),
    "C307331": dict(size_mm=[1.0, .5], max_size_mm=[1.05, .55], spacing_class="0402",
                    source="Samsung MLCC catalogue, structure and dimensions, 0402 with thickness code 5: 1.00 +/-0.05 x 0.50 +/-0.05 mm"),
    "C86295": dict(size_mm=[1.6, .8], max_size_mm=[1.8, 1.0], spacing_class="0603",
                   source="Samsung MLCC catalogue, structure and dimensions, 0603: 1.60 x 0.80 mm. +/-0.20 mm counted, as for C96446"),
    "C140782": dict(size_mm=[1.6, .8], max_size_mm=[1.8, 1.0], spacing_class="0603", source="Murata GRM188R60J476ME15-01A p2, 1.6 +/-0.2 x 0.8 +/-0.2 mm"),
    "C2845237": dict(size_mm=[2, 3], max_size_mm=[2.1, 3.1], spacing_class="QFN", source="TI SLVSEU9D drawing DLA0010A, 2.0 x 3.0 +/-0.1 mm"),
    "C668312": dict(size_mm=[2.0, 1.6], max_size_mm=[2.2, 1.8], spacing_class="1206",
                    source="Murata DFE201612E p1, +/-0.2 mm. 1206 spacing row as for the other inductors"),
    "C2849424": dict(size_mm=[2.5, 2.0], max_size_mm=[2.8, 2.35], spacing_class="1206",
                     source="PNLS252010 dimension table, 2.5 +/-0.3 x 2.0 +/-0.35 mm. 1206 spacing row as for the other inductors"),
}


def bodies(known, design):
    table = {code: {"lcsc": code, "minimum_gap_mm": .2, **row} for code, row in BODIES.items()} | known
    # CS19 went from C85923 to C170153 on the same land. C170153 has no gap row of its own, so that of CS19 stays
    kept = {"CS19": {"minimum_gap_mm": .2, "spacing_class": "0201"}}
    return {ref: table[code] | kept.get(ref, {}) for ref, code in sorted(design.code.items()) if code in table}


def drawings(known, design):
    out = {name: {**known[name], **row} for name, row in json.loads((ROOT / "rea/lands-6l.json").read_text()).items()}
    fitted = json.loads((ROOT / "rea/parts-6l.json").read_text())["land_patterns"]
    if out.keys() & fitted.keys():
        raise ValueError("Duplicate drawing name")
    out |= fitted
    # Every fitted part with a drawn supplier code must be assigned, and only once.
    seen = {}
    for name, row in out.items():
        for ref, code in row["parts"].items():
            if ref in seen or design.code.get(ref) != code:
                raise ValueError(f"Stale or repeated assignment of {ref} in {name}")
            seen[ref] = code
    missed = {r for r, c in design.code.items() if c in set(seen.values())} - seen.keys()
    if missed:
        raise ValueError(f"No drawing assigned to {sorted(missed)}")
    return out


def startup():
    pins = {
        **dict.fromkeys(["U2.12", "U1.D10", "R39.1"], IO), **dict.fromkeys(["R39.2", "R46.1", "U3.1"], "Net-(U3-EN)"),
        "R46.2": "GND", **dict.fromkeys(["U3.4", "U2.2", "U2.17", "U2.20"], "+5V"),
        "U3.3": "Net-(U3-LX)", "L2.1": "Net-(U3-LX)",
        **dict.fromkeys(["L2.2", "U1.D7", "UW1.9", "UW1.22", "R5.1", "R6.1",
                         "C11.1", "C12.1", "RW22.1"], "+3V3"),
        **dict.fromkeys(["RW22.2", "CW27.1", "Y3.1", "Y3.2", "Y3.3"], RADIO + "WL_LPO_VCC"),
        **dict.fromkeys(["U2.15", "U1.D12", "U1.L14", "RS7.1", "RP5.1", "RP7.1"], "+1V8"),
        **dict.fromkeys(["UW1.17", "R33.1"], "WL_SDIO_CLK"),
        **dict.fromkeys(["UW1.12", "U1.A2", "R15.1"], "WL_REG_ON"), **dict.fromkeys(["UW1.34", "U1.B2", "RW21.1"], "BT_REG_ON"),
        **dict.fromkeys(["R15.2", "RW21.2", "RW10.2", "Y3.5"], "GND"),
        "Y3.4": RADIO + "WL_LPO_OSC", "RW9.1": RADIO + "WL_LPO_OSC",
        **dict.fromkeys(["RW9.2", "RW10.1", "UW1.24"], RADIO + "WL_LPO"),
        **dict.fromkeys(["U2.4", "LP3.2", "U1.L10", "UD1.B2"], DRAM),
        "U1.U21": "DDR_RST_N", "UD1.T2": "DDR_RST_N", "U1.V15": "DDR_CKE", "UD1.K9": "DDR_CKE",
        "U1.T14": "DDR_CK_P", "UD1.J7": "DDR_CK_P", "U1.P18": "DDR_A0", "UD1.N3": "DDR_A0",
        **dict.fromkeys(["U1.F10", "U1.F11", "U2.16"], SYS), **dict.fromkeys(["U1.H9", "U2.1"], CPU),
        "U2.13": "AP_RESET_N", "RS1.2": "AP_RESET_N",
        **dict.fromkeys(["U1.A16", "RS1.1", "RS7.2", "CS3.1", "SW1.1", "ED16.1"], "Net-(U1C-~{RESET})"),
        "U1.B11": DXIN, "XS1.1": DXIN,
    }
    ms = 1_000_000
    h = "H616 v1.0 section 5.11.1 Fig 5-42"
    c = "CYW43438 002-14796 Rev M section 20.1"
    w = "JESD79-3 power-up sequence as printed in Winbond W634GU6MB (DDR3L 4 Gb x16) A01 section 8.2.1"
    a = "AMPAK AP6212 v2.3 p17, REG_ON at least two sleep-clock cycles after VBAT and VDDIO reach 90 %"
    lpo = ("Board policy. Epson TG-3541CE rev 3.0 p4 start-up time, 3 s at the temperature limits. "
           "The clock must be stable before the radio is enabled")
    two = 61_036  # ns, two cycles at 32.768 kHz
    # Bounds from the recorded image. test_critical_6l.py holds them to the firmware.
    boot = ("firmware/boot/boot.cmd drives PG18 and PG19 low, then `sleep 3`, before it loads the kernel. Counted as 2.9 s. Only for a "
            "start by this script, not for a kernel started by hand over FEL")
    card = ("boot.cmd is read from the SD card or the flash, and both hang on +3V3 itself (TF1.4, U61.8): it cannot run before the rail is up")
    rows = [
        ("divider", "dependency", "R39.1@rise", "U3.1@enabled", 0, None,
         "Discharged cold start, R39 10k and R46 100k. U3 only enables after IO starts rising."),
        ("buck", "dependency", "U3.1@enabled", "L2.2@rise", 0, None,
         "SY8089AAC EN controls switching, no backfeed or prebias. No assumption of guaranteed soft start time."),
        ("io-pll", "requirement", "U1.D10@rise", "U1.D12@rise", 0, 0, h),
        ("dram-stable", "requirement", "U1.L14@valid", "U1.L10@valid", 0, None, h + " T4"),
        ("system-rise", "recommendation", "U1.D12@valid", "U1.F11@rise", 8 * ms, None, h + " T1"),
        *((f"reset-{n}", "requirement", f"{p}@valid", "U1.A16@release", 8 * ms, None, h + " T2") for n, p in
          (("pll", "U1.D12"), ("io", "U1.D10"), ("sys", "U1.F11"), ("cpu", "U1.H9"), ("dram", "U1.L10"))),
        ("oscillator", "requirement", "U1.A16@release", "U1.B11@stable", 4 * ms, None, h + " T3"),
        ("radio-start", "requirement", "UW1.9@rise", "UW1.22@rise", 0, None, c + " conservative start order"),
        ("radio-up", "requirement", "UW1.9@full", "UW1.22@full", 0, None, c + " rail availability"),
        ("ramp-vbat", "requirement", "UW1.9@rise", "UW1.9@full", 40_000, None, c),
        ("ramp-io", "requirement", "UW1.22@rise", "UW1.22@full", 40_000, None, c),
        ("sdio-io", "requirement", "UW1.22@available", "UW1.17@first_access", 150 * ms, None, c),
        ("radio-restart", "requirement", "UW1.12@both_low", "UW1.12@either_reasserted", 10 * ms, None,
         c + " joint WL and BT control state"),
        *((f"{n}-{s}", "requirement", f"{p}@ninety_percent", f"{e}@high", two, None, a) for n, p in
          (("vbat", "UW1.9"), ("vddio", "UW1.22")) for s, e in (("wl", "UW1.12"), ("bt", "UW1.34"))),
        ("lpo-before-wl", "requirement", "Y3.2@full", "UW1.12@high", 3000 * ms, None, lpo),
        ("lpo-before-bt", "requirement", "Y3.2@full", "UW1.34@high", 3000 * ms, None, lpo),
        ("tcxo-ramp", "requirement", "Y3.2@start", "Y3.2@at_1v6", 1_600_000, 16 * ms,
         "Epson TG-3541CE rev 3.0 section 10.1, supply rise 1 to 10 ms/V from 0 to 1.6 V"),
        ("tcxo-rc", "dependency", "Y3.2@start", "Y3.2@at_1v6", 3_600_000, 10 * ms,
         "RW22 10k into CW27 1 uF, integrated with the Samsung CL03A105MP3NSN DC bias curve. Short end: +3V3 at 3.40 V in "
         "0.3 ms, capacitor -20 % tolerance, -15 % temperature, -5 % ageing. Long end: 3.236 V in 3 ms, +20 %, +15 %"),
        *((f"script-after-{n}", "dependency", f"UW1.22@{n.replace('-', '_')}", "UW1.12@hold", 0, None, card) for n in ("available", "ninety-percent")),
        ("script-after-lpo-supply", "dependency", "Y3.2@full", "UW1.12@hold", 1900 * ms, None,
         card + ". U-Boot then counts CONFIG_BOOTDELAY=2, 2 s, before the script. Less 0.1 s for RW22 and CW27 (10.1k x 1.38 uF = 14 ms, seven times)"),
        *((f"script-{n}", "dependency", "UW1.12@hold", f"{e}", 2900 * ms, None, boot) for n, e in
          (("wl", "UW1.12@high"), ("bt", "UW1.34@high"))),
        ("sdio-after-enable", "dependency", "UW1.12@high", "UW1.17@first_access", 1000 * ms, None,
         "post-power-on-delay-ms = 1000 of the mmc-pwrseq node, firmware/u-boot/dts/sun50i-h616-tau-zero.dts. Linux waits that long after WL_REG_ON "
         "before the first command. It also covers the 150 ms after VDDC, which the radio makes itself once it is enabled"),
        ("ddr3-ramp", "requirement", "UD1.B2@at_300mv", "UD1.B2@valid", 0, 200 * ms, w),
        ("ddr3-reset-low", "requirement", "UD1.B2@valid", "UD1.T2@release", 200_000, None, w),
        ("ddr3-cke-low", "requirement", "UD1.K9@low", "UD1.T2@release", 10, None, w),
        ("ddr3-cke-active", "requirement", "UD1.T2@release", "UD1.K9@active", 500_000, None, w),
        ("ddr3-clock", "requirement", "UD1.J7@stable", "UD1.K9@active", 10, None,
         w + ". The larger of 10 ns and 5 tCK applies, 10 ns down to 1000 MT/s: count actual boot clocks"),
        ("ddr3-txpr", "requirement", "UD1.K9@active", "UD1.N3@first_mrs", 270, None,
         "Samsung K4B4G1646E Rev 1.1 tXPR = max(5 nCK, tRFC + 10 ns), tRFC 260 ns for 4 Gb"),
    ]
    relations = []
    for name, role, before, after, low, high, source in rows:
        row = dict(id=name, role=role, before=before, after=after, source=source, min_ns=low)
        if name == "divider":
            row["strict_min"] = True
        if high is not None:
            row["max_ns"] = high
        relations.append(row)
    return dict(pins=pins, relations=relations)


PATH_V = 5.
ACC_OWN_V = .1071


def dc_drop(design, protection, feedback, case_name="Simultaneous load", reserve_V=ACC_OWN_V):
    """Every net is balanced, and every ground return equals the current of its device. The port loads come from the protection profile.
    Without ``reserve_V`` the case carries the largest load of J1 and DP40 itself (tools/rescope/j1_case.py)."""
    def spread(ref, net, amps):
        pins = design.balls(ref, net)
        return {p: amps / len(pins) for p in pins}

    usb, hdmi, flex = (protection["paths"][k]["loads_A"] for k in ("USB host 500 mA", "HDMI 55 mA", "ACC_5V beside TYPEC2"))
    rails = {
        USBC + "USB1_VBUS": {"U4.B2": -sum(usb.values()), **usb},
        HDMI_5V: {"U5.B2": -sum(hdmi.values()), **hdmi},
        # The accessory budget is one for TYPEC2, J1 and DP40. Beside the full 0.5 A on TYPEC2 it leaves the last two this much.
        "ACC_5V": {"U9.B2": -sum(flex.values()), **flex},
        # Radio transmit maximum 0.32 A (C p79), SD card 0.2 A, flash 0.025 A (write). The headers carry no load here.
        "+3V3": {"UW1.9": .32, "UW1.22": .01, "TF1.4": .2, "U61.8": .025, "U1.D7": .01, "RW22.1": .00025, "R40.1": 6e-5,
                 "U7.12": .00025},
        # Outputs of the PMIC, none under TABLES.md 1a (test_thermal_6l.py). SYS: the limit of DCDC1 (X p10), as no source gives it without the GPU.
        # CPU: planning load of the ten-layer profile, over the 1.2 A of 1a at 1008 MHz. IO: 0.2 A (G p9)
        SYS: spread("U1", SYS, 1.5), CPU: spread("U1", CPU, 1.65), IO: spread("U1", IO, .2),
        # 1.0 A for the rail (G p9). The DRAM takes at most 0.31 A of it (D p41), the rest goes to the SoC.
        DRAM: spread("U1", DRAM, .69) | spread("UD1", DRAM, .31),
        # 0.1 A for all 1.8 V pins (G p9). Of it 20 mA on VDD18_DRAM (MangoPi MQ-Quad schematic p2 note), the rest on the other three balls.
        "+1V8": {p: .08 / 3 for p in design.balls("U1", "+1V8") if p != "U1.L14"} | {"U1.L14": .02},
        # The Allwinner guide p9 gives 100 mA for all 1.8 V pins together and H no value for one. The copper of AVCC carries all of it.
        AVCC: spread("U1", AVCC, .1),
    }
    sources = {"+3V3": "L2.2", SYS: "LP1.2", CPU: "LP2.2", IO: "U2.12", DRAM: "LP3.2", "+1V8": "U2.15", AVCC: "U10.1"}
    out = {net: sum(rails[net].values()) for net in sources}
    for net, pin in sources.items():
        rails[net] = {pin: -out[net], **rails[net]}
    # U3 input at 80 % efficiency and the highest output voltage. PMIC inputs also carry the two LDO loads.
    buck = out["+3V3"] * five_volt.BUCK_V / (PATH_V * .8)
    # U10 is a linear regulator: its input current is its load, the share of its three balls in the planning load of 30 mA, which U2 carried before.
    avcc_in = .03 * 3 / 7
    # They are what the rails take together (SYS 1.1, DRAM 0.7, IO 0.06, +1V8 0.046 A). The rails above have each its own maximum, which is another question:
    # docs/fab/electrical/TABLES.md 1c. necks.py raises the inputs for the heat.
    # SYS is 1.1 A here and 1.6 A at 0.94 V in the 5.77 W of 1c: this case need not be the full load, because the allowed drops below shrink by the
    # ratio of its input current to that of the 5.77 W (share). rail_case.py calculates the 5.77 W itself.
    pmic = {"U2.2": .24, "U2.17": .37, "U2.20": .36}
    usb_a, hdmi_a, acc_a = (sum(p.values()) for p in (usb, hdmi, flex))
    header_A = sum(a for p, a in flex.items() if p.startswith("DP40."))
    j1_a = acc_a - header_A
    # U8 feeds the three switches. The protection gate takes its input current at the highest output voltage and at the lowest input voltage that
    # the budget "U8 start" allows. That budget keeps the size it has with U8 at 5 V in and the nominal output (tools/rescope/five_volt.py): this
    # case has less current than the lowest eFuse limit, for which load_floors.py calculates, so each allowance on +5V shrinks by the ratio of the two.
    # The parts that J1, DP40 and U10 add are left out of the ratio, which is the strict side.
    u8, u8_a = protection["converters"]["U8"], usb_a + hdmi_a + acc_a
    # The share stays with the 3.39 V that was planned for +3V3 before: more current for U3 must not widen an allowance.
    at_5V = sum(pmic.values()) + buck * min(1., 3.39 / five_volt.BUCK_V) + (u8_a - (acc_a if reserve_V else 0.)) * five_volt.output()[1] / (PATH_V * u8["efficiency"])
    share = at_5V / load_floors.full_load()["input_A"]
    floors = load_floors.table()["loads"]
    allowed = {pin: round((load_floors.PLUG_V - row["min_V"]) * share * 1000, 6) for pin, row in floors.items() if design.net[pin] == "+5V"}
    if reserve_V:  # the case of rea/critical.json, which proves the converter. Other cases have more on the ports.
        # The wider of two calculations: five_volt.py and the divider of the feedback section, which the gate compares it with.
        cfg, flat = critical.divider.Divider.model_validate(feedback["U8"]), dict.fromkeys(design.net, 0.)
        ends = [critical.divider.interval(cfg, load, flat, flat) for load in cfg.loads.values()]
        low, _, high = five_volt.output()
        want = dict(input_V=round(protection["supply_V"] - allowed["U8.10"] / 1000 - 5e-7, 6),
                    output_V=[round(min(low, *(e["min_V"] for e in ends)) - 5e-7, 6), round(max(high, *(e["max_V"] for e in ends)) + 5e-7, 6)])
        if want != {k: u8[k] for k in want}:
            raise ValueError(f"rea/protection-6l.json, converter U8 is stale. It must have {json.dumps(want)}")
    boost = u8_a * u8["output_V"][1] / (u8["efficiency"] * u8["input_V"])
    rail5 = {**pmic, "U3.4": buck, "U8.10": boost, "U10.6": avcc_in}
    rails["+5V1"] = {"U8.6": -u8_a, "U4.B1": usb_a, "U5.B1": hdmi_a, "U9.B1": acc_a}
    total = sum(rail5.values())
    rails["+5V"] = {"U6.6": -total, **rail5}
    rails[USBC + "TYPEC1_VBUS"] = {"TYPEC1.A4B9": -total, "U6.5": total}

    def back(ref, amps):
        return {p: -a for p, a in spread(ref, "GND", amps).items()}

    soc = {p: a for net in (SYS, CPU, IO, DRAM, "+1V8", AVCC, "+3V3") for p, a in rails[net].items() if p.startswith("U1.")}
    pmic_out = sum(out[n] for n in (SYS, CPU, IO, DRAM, "+1V8"))
    rails["GND"] = {
        "TYPEC1.A1B12": total, "TYPEC2.A1B12": -usb["TYPEC2.A4B9"], "R49.2": -usb["R49.1"], "HDMI1.7": -hdmi_a, "J1.2": -j1_a,
        "U2.21": pmic_out - sum(pmic.values()), "U3.2": out["+3V3"] - buck, "U8.8": u8_a - boost, "U10.3": out[AVCC] - avcc_in,
        **back("U1", sum(soc.values())), **back("UD1", sum(a for p, a in rails[DRAM].items() if p.startswith("UD1."))), **back("UW1", .33),
        **({f"DP40.{n}": -header_A / 8 for n in (6, 9, 14, 20, 25, 30, 34, 39)} if header_A else {}),
        "TF1.6": -.2, "U61.4": -.025, "Y3.5": -.00025, "R41.2": -6e-5, "U7.10": -.00025}
    for net, loads in rails.items():
        if abs(sum(loads.values())) > 1e-9 or any(design.net.get(p) != net for p in loads):
            raise ValueError(f"Unbalanced or miswired load case on {net}: "
                             f"{[p for p in loads if design.net.get(p) != net]}")

    budgets = []

    def budget(name, available, path, fixed=0.):
        budgets.append(dict(name=name, available_mV=available, fixed_mV=fixed, path=path))

    ron = {k: v["ron_mohm"] for k, v in protection["switches"].items()}
    # The switches run from the lowest output of U8, so the drop from the plug to +5V no longer counts for them.
    for name, switch, amps, net in (("USB host 500 mA", "U4", usb_a, USBC + "USB1_VBUS"),
                                    ("HDMI 55 mA", "U5", hdmi_a, HDMI_5V), ("ACC_5V beside TYPEC2", "U9", acc_a, "ACC_5V")):
        row = protection["paths"][name]
        budget(name, round((u8["output_V"][0] - row["min_V"]) * 1000, 6),
               {"+5V1": ["R50.1", f"{switch}.B1"], net: [f"{switch}.B2", row["output_pin"]], "GND": [row["return_pin"], "R51.2"]}, amps * ron[switch])
    returns = {"U2": "U2.21", "U3": "U3.2", "U8": "U8.8", "U10": "U10.3"}
    # J1 and DP40 together may take 0.52 A (2.9 W) when TYPEC2 is empty. This case has only the rest beside a full TYPEC2, so what 0.52 A loses in 0.206 ohm
    # stays reserved: 54 mOhm in U9 and 152 mOhm in the copper of ACC_5V, of the branch of +5V1 and of the return.
    # tools/rescope/j1_case.py solves the full load itself, on the copper of the layout, for J1, for DP40 and for half on each.
    for pin in flex:
        cold = "DP40.6" if pin.startswith("DP40.") else "J1.2"
        spare = five_volt.output()[0] - floors[pin]["min_V"] - reserve_V
        budget(f"5 V {pin}", round(spare * 1000, 6), {"+5V1": ["R50.1", "U9.B1"], "ACC_5V": ["U9.B2", pin], "GND": [cold, "R51.2"]},
               0. if reserve_V else acc_a * ron["U9"])
    # Every load on +5V at its own pin, from the lowest allowed source. The contacts of the plug count as a fixed loss.
    for pin, available in allowed.items():
        budget("U8 start" if pin == "U8.10" else f"5 V {pin}", available,
               {USBC + "TYPEC1_VBUS": ["TYPEC1.A4B9", "U6.5"], "+5V": ["U6.6", pin], "GND": [returns[pin.split(".")[0]], "TYPEC1.A1B12"]},
               total * (ron["U6"] + five_volt.CONTACT_OHM * 1000))
    # +3V3: lowest output of the R40/R41 divider at no load, less the lowest voltage each load accepts.
    cfg = critical.divider.Divider.model_validate(feedback["U3"])
    flat = {"supply": dict.fromkeys(design.net, 0.), "ground": dict.fromkeys(design.net, 0.)}
    for name in ("Radio VBAT", "Radio IO", "PG", "LPO"):
        load = cfg.loads[name]
        low = critical.divider.interval(cfg, load, flat["supply"], flat["ground"])["min_V"]
        budget(name, round(1000 * (low - load.limits_V[0]), 6),
               {"+3V3": ["R40.1", load.contacts[0]], "GND": [load.contacts[1], "R41.2"]})
    # PMIC rails: 3 % of nominal, from the PMIC sense land. DRAM: 1.36 V setting less 3 % (X) leaves
    # 36 mV above the 1.283 V minimum of the DRAM (D p10) and of VCC_DRAM of the SoC (1.283 to 1.45 V, H p35). The 33 mV of the ten-layer board stays, for both.
    for name, net, sense, avail, ref, cold in (("CPU", CPU, "U2.1", 27., "U1", "U1.J12"), ("SYS", SYS, "U2.16", 27., "U1", "U1.J12"),
                                               ("DRAM", DRAM, "U2.4", 33., "UD1", "UD1.G1"),
                                               ("VCC_DRAM", DRAM, "U2.4", 33., "U1", "U1.J12"), ("IO", IO, "U2.12", 99., "U1", "U1.J12"),
                                               ("ALDO", "+1V8", "U2.15", 54., "U1", "U1.J12")):
        for pin in design.balls(ref, net):
            budget(f"{name} {pin}", avail, {net: [sense, pin], "GND": [cold, "U2.9"]})
    # U10 gives 1.782 V at least at its SNS pin (TI TLV767 SLVSE84D 6.5: 1 % over load, line and temperature). H p35: AVCC and AC_AVCC 1.764 V, VCC_TV 1.78 V.
    # The guide p9 asks 1.78 V of AVCC too, for the accuracy of video and temperature sensor, so all three balls are held to it. U10.2 carries no current:
    # its voltage is that of the place where the sense track joins, so a sense track that joins too early shows here as copper in the way.
    for pin in design.balls("U1", AVCC):
        budget(f"AVCC {pin}", 2., {AVCC: ["U10.2", pin], "GND": ["U1.H18", "U10.3"]})
    pairs = {USBC + "TYPEC1_VBUS": [["TYPEC1.A4B9", "TYPEC1.B4A9"]], USBC + "USB1_VBUS": [["TYPEC2.A4B9", "TYPEC2.B4A9"]],
             "GND": [["TYPEC1.A1B12", "TYPEC1.B1A12"], ["TYPEC2.A1B12", "TYPEC2.B1A12"]]}
    pitch = {DRAM: .35, "GND": .5}
    return dict(rails={net: dict(pitch_mm=pitch.get(net, .15), equipotential=pairs.get(net, [])) for net in rails},
                cases=[dict(name=case_name, role="required", copper_C=85., wall_um=20., currents_A=rails,
                            budgets=budgets)])


def feedback(base):
    """The regulator and its shared loads, with the AP6212 and the RC-fed sleep clock of this board."""
    kept = dict(base["loads"])
    kept["LPO"] = dict(lcsc="C106225", contacts=["RW22.1", "Y3.9"], limits_V=[2.35, 5.5], reserve_mV=30,
                       source="At RW22: 1.6 V at Y3 (Epson TG-3541CE rev 3.0 p4) plus 0.75 V in RW22 at 46 uA load and the "
                              "95 uA compensation peak")
    radio = {
        "Radio VBAT": dict(lcsc="C2798300", contacts=["UW1.9", "UW1.3"], limits_V=[3.2, 3.8], reserve_mV=30,
                           source="Low: CYW43438 rev M footnote 1, optimal RF (the module itself accepts 3.0 V). "
                                  "High: AMPAK AP6212 v2.3 p6"),
        "Radio IO": dict(lcsc="C2798300", contacts=["UW1.22", "UW1.20"], limits_V=[1.71, 3.6], reserve_mV=30,
                         source="Low: CYW43438 rev M VDDIO (AMPAK 1.7 V). High: AMPAK AP6212 v2.3 p6")}
    part = lambda ref, code, mpn, ohm: dict(lcsc=code, mpn=mpn, outside=f"{ref}.{2 if ref == 'R51' else 1}", junction=f"{ref}.{1 if ref == 'R51' else 2}",  # noqa: E731
                                            ohm=ohm, tolerance=.001, tcr_ppm_K=25)
    fv, switch = five_volt, "V at the input of the switch: the floor of the port plus 54 mOhm in the switch (TI SLVSFJ2B). "
    u8 = dict(source="TI TPS63802 SLVSEU9D pp 6, 7 and 23", regulator_lcsc="C2845237", regulator_mpn="TPS63802DLAR", fb="U8.4", ground="U8.3",
              assumptions="Reference: 1 % in PWM, less typical line and load regulation at the low end, plus the light-load rise of PFM (Fig 10-12) at the high end. "
                          "DC only.", output_net="+5V1", ground_net="GND",
              reference_V=[round(fv.FB_V * (1 - fv.FB_ACC) * (1 - fv.REGULATION), 6), round(fv.FB_V * (1 + fv.FB_ACC) * (1 + fv.PFM), 6)],
              bias_nA=[-100, 100], max_delta_K=60, upper=part("R50", "C852949", "RT0402BRD0790K9L", 90900), lower=part("R51", "C852211", "RT0201BRD0710KL", 10000),
              loads={"USB switch": dict(lcsc="C3230039", contacts=["U4.B1", "U4.C1"], limits_V=[4.778, 5.25], reserve_mV=30,
                                        source=switch + "USB 2.0 section 7.2.1, 4.75 to 5.25 V"),
                     "HDMI switch": dict(lcsc="C3230039", contacts=["U5.B1", "U5.C1"], limits_V=[4.804, 5.3], reserve_mV=30,
                                         source=switch + "HDMI 1.3 Table 4-22, 4.8 to 5.3 V"),
                     # 4.75 V and what 0.52 A loses in U9 and in 0.152 ohm of copper.
                     "Accessory switch": dict(lcsc="C3230039", contacts=["U9.B1", "U9.C1"], limits_V=[4.858, 5.25], reserve_mV=30,
                                       source=switch + "USB 2.0 section 7.2.1, 4.75 to 5.25 V, for the host ports on J1 and the header, less the drop of 0.52 A")})
    return {"U3": {**base, "loads": radio | kept}, "U8": u8}


CLOCK = {"WL_LPO": dict(
    source="Epson TG-3541CE rev 3.0 pp 3-5 and AMPAK AP6212 v2.3 p15",
    assumptions="First year, monotone source, no overshoot, full load at receiver, 0.18 pF/mm plus 0.45 pF/via and 1 pF "
                "pads. The sources give no period jitter: AMPAK asks for less than 1 Hz integrated from 300 Hz to 15 kHz. "
                "Epson gives no edge time: 100 ns is 30 pF charged through 3 V at the 1 mA of VOH2. "
                "Low supply: 3.236 V less 0.45 V in RW22 and 0.24 V compensation peak (95 uA for 0.7 ms, Epson p5).",
    output="Y3.4", receiver="UW1.24", ground="GND",
    supplies={**dict.fromkeys(["Y3.1", "Y3.2", "Y3.3"], RADIO + "WL_LPO_VCC"), "RW22.1": "+3V3", "Y3.5": "GND", "Y3.7": "GND", "Y3.8": "GND", "Y3.9": "GND",
              "UW1.9": "+3V3", "UW1.22": "+3V3"},
    parts={"Y3": "C1987384", "UW1": "C2798300", "RW9": "C106225", "RW10": "C273283"},
    divider=dict(series="RW9", shunt="RW10", series_ohm=10000, shunt_ohm=27000, tolerance=.01),
    oscillator_Hz=32768, target_Hz=32768, error_ppm={"stability": 3.4, "supply_and_load": 1, "age": 3, "reflow": 3},
    max_error_ppm=30, supply_V=[2.5, 3.63], source_supply_V=[1.5, 5.5], high_fraction=.9, low_fraction=.1,
    source_duty=[.4, .6], source_edge_ns=100, source_load_pF=30, receiver_min_ohm=100000, receiver_max_pF=5,
    parasitic_pF_per_mm=.18, parasitic_pF_per_via=.45, other_pF=1, receiver_Vpp=[.4, 3.3], receiver_duty=[.3, .7],
    max_jitter_ppm=10000, bounded_jitter_ppm=None)}


def mlcc(limits):
    """The limits of the bare chip apply to the module pins that lead to the same chip pins."""
    buck, vbat, switch, parts = limits["buck"], limits["vbat"], limits["switch"], dict(limits["parts"])
    parts["C86295"] = dict(
        source="Samsung CL10A226MP8NUNE typical DC bias data, product.samsungsem.com/mlcc/CL10A226MP8NUN.do, 0.5 Vrms at "
               "120 Hz. Retention rounded down.", basis="typical",
        sha256="d96a7650f85c21dc1da4ba6af0b04cd1d6afc973ae482e2f7e0be3a148a75ed2", mpn="CL10A226MP8NUNE", rated_V=10,
        nominal_uF=22, tolerance=.2, bias=[[0, 1], [1, .91], [2, .695], [3, .52], [3.3, .475], [3.6, .435], [4, .395],
                                           [5, .31], [6, .25], [8, .175], [10, .13]])
    parts["C315248"] = dict(
        source="Samsung CL05A106MP5NUNC typical DC bias data, product.samsungsem.com/mlcc/CL05A106MP5NUN.do, 0.5 Vrms at "
               "1 kHz. Retention rounded down.", basis="typical",
        sha256="ded4cd0569c1fc6205746731bcb1eba1f67c5d3a3d3c01c7c7c9a2631f771430", mpn="CL05A106MP5NUNC", rated_V=10,
        nominal_uF=10, tolerance=.2, bias=[[0, 1], [1, .85], [2, .585], [3, .415], [4, .305], [5, .235], [5.3, .22], [6, .19], [8, .13], [10, .095]])
    parts["C140782"] = dict(
        source="Murata GRM188R60J476ME15D typical DC bias graph, pim.murata.com product page, 0.5 Vrms at 25 C, 29 Dec 2026. Read off the graph, "
               "rounded down. The hash is that of the captured page.", basis="typical",
        sha256="1b74043b455f5175583537739037cebf8c7cd0551ca4027c38e080521ed2959c", mpn="GRM188R60J476ME15D", rated_V=6.3,
        nominal_uF=47, tolerance=.2, bias=[[0, 1], [.6, .935], [.94, .85], [1, .83], [2, .555], [3, .37]])
    # 10 V parts: +5V1 reaches 5.20 V.
    switch = {**switch, "lcsc": "C315248", "minimum_rating_V": 10}
    rows = {
        "CW22": {**buck, "nets": [RADIO + "WL_BUCK_OUT", "GND"], "anchors": ["UW1.23", "UW1.20"]},
        "CW23": {**vbat, "lcsc": "C86295", "nominal_uF": 22, "nets": ["+3V3", "GND"], "anchors": ["UW1.9", "UW1.3"]},
        "CC7": {**switch, "nets": ["+5V1", "GND"], "anchors": ["U5.B1", "U5.C1"]},
        "C50": {**switch, "nets": ["+5V1", "GND"], "anchors": ["U9.B1", "U9.C1"]},
        "CU4": {**switch, "nets": ["+5V1", "GND"], "anchors": ["U4.B1", "U4.C1"]},
        # TI SLVSEU9D p5: at least 4 uF effective at VIN and 7 uF at VOUT. C45 and C48 share the first. C46, C47 and C49 share the
        # second without CU4, CC7 and C50, which stand at the switches: 2.7 uF each at 5.25 V with every loss below.
        **{ref: {**vbat, "source": "TI TPS63802 SLVSEU9D p5, effective capacitance, shared by the capacitors of the rail", "lcsc": "C86295", "nominal_uF": 22,
                 "bias_V": 5.25, "minimum_uF": low, "nets": [net, "GND"], "anchors": [pin, "U8.8"]}
           for ref, low, net, pin in (("C45", 2., "+5V", "U8.10"), ("C48", 2., "+5V", "U8.10"), ("C46", 2.4, "+5V1", "U8.6"), ("C47", 2.4, "+5V1", "U8.6"),
                                    ("C49", 2.4, "+5V1", "U8.6"))},
        # Guide p9: 2 x 22 + 2 x 2.2 uF at the SoC, 44.4 uF at 0.94 V. CS6 and CP5 give 17.4, so C54 has to give 26.9 uF with 100 nF for CS7 (1 uF now, 26.1 uF; the stricter value stays): 11.3 uF after the losses
        # of this screen, 0.8 x 0.85 x 0.95 x 0.65. TABLES.md section 2d. A 22 uF part fails.
        "C54": {**vbat, "source": "Allwinner H616 Hardware Design Guide V1.0 p9, VDD_SYS with GPU: 48.4 uF close to the pins", "lcsc": "C140782",
                "nominal_uF": 47, "minimum_rating_V": 6.3, "bias_V": .99, "minimum_uF": 11.3, "nets": [SYS, "GND"], "anchors": ["U1.G10", "U1.G13"]}}
    return dict(parts={r["lcsc"]: parts[r["lcsc"]] for r in rows.values()}, requirements=rows)


def groups():
    spec = yaml.safe_load((ROOT / "rea/spec.yaml").read_text())
    rows = [{k: v for k, v in g.items() if k != "board"} for g in spec["electrical"]["high_speed"]]
    return spec["electrical"]["ddr_rules"], rows


def limits():
    """Every section needs a reference. An empty one is refused."""
    raw = json.loads(LIMITS.read_text())
    if bare := [k for k, row in raw.items() if not row.get("reference", "").strip()]:
        raise ValueError(f"Limits without a reference: {bare}")
    return {k: row["values"] for k, row in raw.items()}


def checklist_hash():
    """The approved hash, not the one of the present file. board.critical fails while they differ."""
    approved = json.loads(APPROVAL.read_text())["sha256"]
    if approved != sha256(CHECKLIST.read_bytes()).hexdigest():
        print("checklist.json changed after its approval. Review it, then run --approve-checklist", file=sys.stderr)
    return approved


def approve(note):
    if not note.strip():
        raise ValueError("Say who approves the checklist and why")
    APPROVAL.write_text(json.dumps(dict(sha256=sha256(CHECKLIST.read_bytes()).hexdigest(), note=note.strip()), indent=2) + "\n")


def build(pcb):
    old = limits()
    design = Design(pcb.with_suffix(".kicad_sch"))
    load = lambda name: json.loads((ROOT / f"rea/{name}-6l.json").read_text())  # noqa: E731
    fitted, guard = load("parts"), load("protection")
    rules, nets = groups()
    lines = {**old["line_sections"], "groups": [g["name"] for g in nets if g["name"] != "DDR_CTRL"],
             "extra_ohm": {RADIO + "RF_LINE": 50},
             "basis": "Quasi-TEM engineering screen of uniform straight sections with continuous ideal reference planes. "
                      "Three-width parallel window and tolerance are heuristic. No evidence credit for absent geometry. "
                      "Mask dimensions and Dk are general JLCPCB values, assumed for JLC06101H-1080B."}
    clamps = load("clamps")
    clamps["planes"] = [layer(name, pcb) for name in clamps["planes"]]
    fb = feedback(old["feedback"])
    # The floor of +5V follows the loads that are on it. external_A is the input current of U8 in dc_drop() or, if that is
    # more, what it takes at the floor.
    floor = load_floors.rail_floor(design.net)
    drop = dc_drop(design, guard, fb)
    u8_A = max(five_volt.u8_input(floor, five_volt.PLANNING, usb=five_volt.USB_A + five_volt.acc_beside_A()), drop["cases"][0]["currents_A"]["+5V"]["U8.10"])
    supply = {**old["supply"], "external_A": round(u8_A + 5e-6, 5), "bus_floor_V": floor}
    profile = dict(
        supply=supply, checklist_sha256=checklist_hash(),
        controller_family="h616", ddr_rules=rules, groups=nets, usb=old["usb"],
        evidence=old["evidence"],
        bodies=bodies(old["bodies"], design), startup=startup(),
        filled_reference={**old["filled_reference"], "layers": dict(refs(pcb).layers),
                          "extra_nets": [RADIO + "RF_LINE", "WL_SDIO_CLK", RADIO + "WL_LPO"]},
        dc_drop=drop, clock_paths=CLOCK, land_patterns=drawings(old["lands"], design),
        pin_tables=fitted["pin_tables"], package_keepouts=fitted["package_keepouts"], mlcc=mlcc(old["mlcc"]),
        rf_path=antenna.profile(pcb).model_dump(mode="json"), line_sections=lines, feedback=fb, protection=guard,
        local_routes=load("local-routes"), clamps=clamps)
    wrong = {p: (n, design.net.get(p)) for p, n in profile["startup"]["pins"].items() if design.net.get(p) != n}
    if wrong:
        raise ValueError(f"Startup pins differ from the schematic: {wrong}")
    critical.Design.model_validate(profile)
    return json.loads(json.dumps(profile))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cli.add_argument("--check", action="store_true", help="compare with rea/critical.json, write nothing")
    cli.add_argument("--approve-checklist", metavar="NOTE", help="record the present checklist as approved, write nothing else")
    args = cli.parse_args()
    if args.approve_checklist is not None:
        approve(args.approve_checklist)
        raise SystemExit(0)
    new = build(ROOT / f"hardware/{STEM}.kicad_pcb")
    if args.check:
        now = json.loads(OUT.read_text())
        stale = sorted(k for k in now.keys() | new.keys() if now.get(k) != new.get(k))
        if new["checklist_sha256"] != sha256(CHECKLIST.read_bytes()).hexdigest():
            stale.append("checklist (changed, not approved)")
        print("stale: " + ", ".join(stale) if stale else "rea/critical.json is current")
        raise SystemExit(bool(stale))
    OUT.write_text(json.dumps(new, indent=2) + "\n")
    print(f"{OUT}: {len(new)} sections")
