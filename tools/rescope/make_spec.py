"""Write rea/spec.yaml for the 6-layer DDR3L re-scope from the archived workspace spec, or from rea/spec.yaml itself."""
import sys

import yaml

src = sys.argv[1]
d = yaml.safe_load(open(src))
d["product"]["name"] = "Tau Zero 512MB Quad-Core SBC (6-layer)"
d["product"]["summary"] = ("65 x 30 mm 6-layer Allwinner H616/H618 quad-core Cortex-A53 single-board computer with 512 MB "
                           "16-bit DDR3L, AXP313A PMIC, 16 MB SPI NOR, Wi-Fi 4 + BT 4.1 (AMPAK AP6212), Mini-HDMI, dual "
                           "USB-C, MicroSD, 24-pin FPC and 40-pin GPIO, for JLCPCB standard 6-layer PCBA (no HDI).")
f = d["fab"]
f.update(process_variant="jlc-6l-std", layers=6, thickness_mm=1.0, jlc_lcsc_stock_boards=5, assembly_sides=["top", "bottom"], via_process="POFV_epoxy_filled_capped",
         min_clearance_mm=0.09, min_track_mm=0.09, min_via_drill_mm=0.15, min_via_diameter_mm=0.3,
         min_hole_clearance_mm=0.2, min_copper_to_edge_mm=0.3,
         stackup=("JLC06101H-1080B, 1.0 mm: F.Cu (sig) / 1080 0.0764 / In1 GND / core 0.3 / In2 sig / 3313 0.0918 / "
                  "In3 GND / core 0.3 / In4 power / 1080 0.0764 / B.Cu (sig). Saved exactly in Board Setup."))
f.pop("hdi", None)
e = d["electrical"]
e["ddr_rules"] = "micron-tn4113-ddr3"
e["mcu"] = "Allwinner H616 (TFBGA-284 14x12 mm 0.65 mm pitch, LCSC C5365289; H618 pin-compatible)"
src_ddr = ("Allwinner H616 hardware design guide v1.0 s2.4: 50 ohm SE / 100 ohm diff, 2W/4W spacing, <= 2 vias, <= 4000 mil; "
           "DDR3 x16 point-to-point (K4B4G1646E), H616 DDR3 remap per two working boards (tools/rescope/ddr3_map.py)")
ca = [f"DDR_A{i}" for i in range(16)] + ["DDR_BA0", "DDR_BA1", "DDR_BA2", "DDR_RAS_N", "DDR_CAS_N", "DDR_WE_N",
                                          "DDR_CS_N", "DDR_ODT", "DDR_CKE"]
hs = [
    dict(name="DDR_CK", board="main", nets=["DDR_CK_P", "DDR_CK_N"], kind="diff_pairs", tolerance_mm=0.1,
         diff_impedance_ohm=100.0, max_vias=2, source=src_ddr),
    dict(name="DDR_DQS0", board="main", nets=["DDR_DQS0_P", "DDR_DQS0_N"], kind="diff_pairs", tolerance_mm=0.1,
         diff_impedance_ohm=100.0, max_vias=2, source=src_ddr),
    dict(name="DDR_DQS1", board="main", nets=["DDR_DQS1_P", "DDR_DQS1_N"], kind="diff_pairs", tolerance_mm=0.1,
         diff_impedance_ohm=100.0, max_vias=2, source=src_ddr),
    dict(name="DDR_CA", board="main", nets=ca, kind="length_match", tolerance_mm=2.5, impedance_ohm=50.0,
         max_vias=2, source=src_ddr),
    dict(name="DDR_BYTE0", board="main", nets=[f"DDR_DQ{i}" for i in range(8)] + ["DDR_DM0"], kind="length_match",
         tolerance_mm=1.25, impedance_ohm=50.0, max_vias=2, source=src_ddr),
    dict(name="DDR_BYTE1", board="main", nets=[f"DDR_DQ{i}" for i in range(8, 16)] + ["DDR_DM1"],
         kind="length_match", tolerance_mm=1.25, impedance_ohm=50.0, max_vias=2, source=src_ddr),
]
hs.append(dict(name="DDR_CTRL", board="main", nets=["DDR_RST_N", "DDR_VREF"], kind="length_match", tolerance_mm=15.0,
               max_vias=2, source="RESET is static and VREF is a DC reference (H616 guide: VREF 4W from other nets). No matching needed. "
                                 "15 mm is the limit of the ten-layer board for its slow control nets, kept so that they stay short"))
keep = [g for g in e["high_speed"] if g["name"] in ("HDMI_TMDS", "USB_DIFF")]
e["high_speed"] = hs + keep
b = d["board"]
b["ddr_fill"] = dict(planes={"In1.Cu": "GND", "In3.Cu": "GND", "In4.Cu": "+1V35_VCC_DRAM"},
                     max_gap_mm=0.8, extra_nets=["DDR_VREF", "DDR_ZQ"])
dr = b["design_rules"]
dr.update(min_via_diameter_mm=0.3, min_via_annular_width_mm=0.075, bga_fanout_style="dogbone",
          bga_via_in_pad_pofv=False, bga_min_bore_clearance_mm=0.10, pofv_via_diameter_mm=0.35,
          hs_route_preserve_routed_groups=["DDR_CK", "DDR_CA", "DDR_DQS0", "DDR_DQS1"])
dr.pop("ddr_impedance_deviation_note", None)
dr["hs_layer_plan"] = dict(ddr="F.Cu over In1 GND, In2.Cu between In1 and In3 GND, B.Cu over In4 +1V35_VCC_DRAM",
                           hdmi_usb="F.Cu over In1 GND", rf="0.122 mm outer feed over the adjacent GND plane from UW1 through R10 to ANT1")
b["max_component_height_mm"]["bottom"] = 2.0
# The text and tables of the memory, radio and switches of this board. test_spec_6l.py compares them with the schematic.
IDS = {"U60": "UW1", "F_UFL_ANT": "F_ANT", "lpddr4_memory": "ddr3_memory"}


def named(v):
    if isinstance(v, dict):
        return {k: named(x) for k, x in v.items()}
    if isinstance(v, list):
        return [named(x) for x in v]
    return IDS.get(v, v) if isinstance(v, str) else v


d = named(d)
e, b = d["electrical"], d["board"]
for row in d["fidelity"]["must_match"]:
    if row["id"] == "F_USBC_HOST":
        row["notes"] = "Top edge (+Y) center-left USB-C receptacle (USB1 Host 5V VBUS source via U4 TPS22950); edge cutout faces +Y"
    if row["id"] == "F_ANT":
        row.update(name="2.4 GHz chip antenna (ANT1)", notes="Abracon AANI-CH-0070-T on the top edge, in place of the coaxial "
                   "receptacle of the photo. Position and size here are those of the photo")
e["power"] = ("USB-C 5V power input on TYPEC1 (USB0 OTG/FEL, dual 5.1k Rd pull-downs) -> TPS259470 eFuse (U6, 2.51 A nominal limit, "
              "RE2 1.27k) -> +5V. AXP313A PMIC (U2): DCDC1 0.9V VDD-GPU/SYS, DCDC2 0.9-1.1V VDD-CPU, DCDC3 1.35V DDR3L rail "
              "+1V35_VCC_DRAM (a power net, never a DDR signal role), ALDO1 1.8V PLL/DCXO/HDMI, DLDO1 3.3V VCC-IO/USB/EPHY. SY8089AAC "
              "buck (U3): 3.32V +3V3 for Wi-Fi, MicroSD, flash and the headers. TLV76718 (U10): 1.8V +/-1 % +1V8_AVCC from +5V for AVCC, AC_AVCC and VCC_TV. TPS22950 switches: U4 for USB1 host VBUS on TYPEC2, "
              "enabled by U7 (TUSB320LI) through Q2, U5 for HDMI 5V and U9 for the 5V pins of J1 and the 40-pin header. All run from +5V1, 5.05V regulated by the TPS63802 buck-boost U8.")
BLOCKS = {
    "power_pmic": dict(
        purpose="5V input limit (U6), AXP313A triple buck + dual LDO PMIC (U2) with three 1.0uH 2520 inductors (LP1..LP3) on "
                "PL0/PL1 S-TWI, and SY8089AAC 3.3V 2A buck (U3) with 1.5uH inductor (L2) and 45.3k/10k 0.1 % feedback. "
                "TPS63802 buck-boost (U8, L3) from +5V to +5V1, 5.05V, for the USB1, HDMI and J1 switches. "
                "TLV76718 1.8V +/-1 % regulator (U10) from +5V, enabled by +1V8, for AVCC, AC_AVCC and VCC_TV.",
        key_parts=["U2", "U3", "U6", "LP1", "LP2", "LP3", "L2", "R40", "R41", "U8", "L3", "U10"]),
    "ddr3_memory": dict(
        purpose="16-bit 512 MB DDR3L SDRAM (Samsung K4B4G1646E-BYMA, FBGA-96, UD1), one device, point to point from U1. 240R 1% ZQ "
                "resistor (RD1), 1k/1k VREF divider (RD2, RD3), 100R clock termination (RD4), 10k reset pull-down (RD6). U1 has its "
                "own 240R ZQ (RD5). Rail +1V35_VCC_DRAM on In4.Cu. The ball swap follows two working H616 DDR3 boards "
                "(tools/rescope/ddr3_map.py).",
        key_parts=["U1", "UD1", "RD1", "RD2", "RD3", "RD4", "RD5", "RD6"], reference="hardware/ddr3_memory.kicad_sch, docs/rescope"),
    "hdmi_sd_gpio_fpc": dict(
        purpose="Mini-HDMI Type-C transmitter interface (HDMI1, A71-05H4-111N1) with its own 5V switch (U5), 2SK3018 DDC level "
                "shifters (Q4, Q5) and a B5819WS on CEC (D17), 40-pin 2x20 2.54mm GPIO header (DP40), and "
                "24-pin 0.5mm FPC expansion connector (J1) carrying USB2/3, LRADC, PWRON, CIR-RX, 5V through a switch shared with DP40 (U9), +3V3 and GND.",
        key_parts=["HDMI1", "U5", "DP40", "J1", "U9", "Q4", "Q5", "D17"]),
    "usbc_leds_wifi": dict(
        purpose="Dual USB-C receptacles (TYPEC1 USB0 OTG with 5.1K CC1/CC2 pull-downs and PESD24VF1BLYL clamps ED2..ED4; TYPEC2 USB1 "
                "host with the TUSB320LI CC controller U7 and VBUS switch U4), and status LEDs (D1 red, D2 green).",
        key_parts=["TYPEC1", "TYPEC2", "U4", "U7", "Q2", "ED2", "ED3", "ED4", "D1", "D2"]),
}
radio = dict(id="wifi_ap6212",
             purpose="AMPAK AP6212 Wi-Fi 4 + BT 4.1 module (UW1) on SDIO and UART, 26MHz crystal (YW1), 32.768kHz oscillator (Y3) with a "
                     "supply filter (RW22, CW27), core buck inductor (LW1), and the chip antenna (ANT1) behind R10.",
             key_parts=["UW1", "YW1", "Y3", "RW22", "CW27", "LW1", "R10", "ANT1"], reference="hardware/wifi_ap6212.kicad_sch")
card = dict(id="microsd_testpads",
            purpose="MicroSD card slot and test pads: the boot card (TF1) with its ESD parts (ED9, ED10) "
                    "and card detect (RC3, CC2), and test pads TP2 to TP13 for the rails, GND and PWRON.",
            key_parts=["TF1", "ED9", "ED10", "RC1", "RC3", "CC1", "CC2", "TP13"], reference="hardware/microsd_testpads.kicad_sch")
e["blocks"] = [row | BLOCKS.get(row["id"], {}) for row in e["blocks"] if row["id"] not in (radio["id"], card["id"])] + [radio, card]
# One ball pair of each DRAM group. The old four pairs were LPDDR4 balls.
spi = [p for p in e["nets_must_connect"] if not any(q.startswith("UD1.") for q in p)]
e["nets_must_connect"] = [["U1.T14", "UD1.J7"], ["U1.U14", "UD1.K7"], ["U1.P18", "UD1.N3"], ["U1.V15", "UD1.K9"]] + spi
ROLES = {"UD1": dict(role="Samsung 512MB DDR3L SDRAM (FBGA-96)"), "UW1": dict(role="AMPAK AP6212 Wi-Fi 4 + BT 4.1 Module"),
         "ANT1": dict(role="2.4 GHz chip antenna", mates_source="Abracon AANI-CH-0070 data sheet (LCSC C50311081)"),
         "U61": dict(role="Winbond W25Q128JVPIQ 16MB SPI0 NOR Flash, near the SPI0 balls of U1")}
for row in b["placement"]:
    row.update(ROLES.get(row["ref"], {}))


def part(refs, role, mpn, lcsc, footprint, description):
    return dict(refs=refs.split(), role=role, mpn=mpn, lcsc=lcsc, footprint=footprint, description=description)


SWITCH, FET = ("TPS22950YBHR", "C3230039", "lcsc:TI_YBH0006_C02"), ("2SK3018T106", "C113315", "lcsc:SOT-323_L2.0-W1.3-P1.30-LS2.1-TR")
FIXED = [
    part("UD1", "512MB DDR3L SDRAM (256Mx16, FBGA-96)", "K4B4G1646E-BYMA", "C2940213", "lcsc:TFBGA-96_L13.0-W7.5-R16-C6-P0.80-TL",
         "Samsung 4Gb x16 DDR3L-1866, 1.35V, 0.8mm pitch"),
    part("U3", "3.3V 2A Synchronous Buck Regulator", "SY8089AAC", "C5187495", "lcsc:Silergy_SY8089AAC",
         "Silergy 5.5V 2A synchronous step-down converter"),
    part("U4 U5 U9", "Current-limited 5V switches: USB1 host VBUS, HDMI 5V, and 5V of J1 and DP40", *SWITCH, "TI TPS22950, limits set by R45, RH12 and R54"),
    part("U8", "5.05V buck-boost for the USB1, HDMI and J1 switches", "TPS63802DLAR", "C2845237", "tau_zero:VSON-HR-10_2x3_P0.5_TI_DLA0010A", "TI TPS63802"),
    part("L3", "0.47uH 2016 Power Inductor", "DFE201612E-R47M=P2", "C668312", "tau_zero:L_Murata_DFE201612E_2016", "Murata 0.47uH inductor for U8"),
    part("U10", "1.8V +/-1 % regulator for AVCC, AC_AVCC and VCC_TV", "TLV76718DRVR", "C2870458", "tau_zero:WSON-6-1EP_2x2_P0.65_TI_DRV0006A", "TI TLV767, fixed 1.8V"),
    part("U6", "5V input eFuse", "TPS259470ARPWR", "C3662799", "lcsc:VQFN-10_L2.0-W2.0-P0.45-TL", "TI TPS259470, limit set by RE2"),
    part("RE2", "Input current limit resistor", "RC0201DR-071K27L", "C851667", "lcsc:R_Yageo_RC0201", "Yageo 1.27k 0.5% 0201"),
    part("U7", "USB-C CC controller for the host port", "TUSB320LIRWBR", "C2836598", "tau_zero:TUSB320LAI_RWB0012A_TI", "TI TUSB320LI, DFP by strap"),
    part("U61", "16MB SPI NOR Boot Flash", "W25Q128JVPIQ", "C190862", "lcsc:WSON-8_L6.0-W5.0-P1.27-BL-EP",
         "Winbond 128Mbit (16MB) 3.3V Serial NOR Flash WSON-8"),
    part("UW1", "Wi-Fi 4 (802.11n 2.4 GHz) + Bluetooth 4.1 Module", "AP6212", "C2798300", "tau_zero:AP6212_12x12_P0.90_AMPAK",
         "AMPAK AP6212 12x12mm SDIO/UART module"),
    part("Y3", "32.768kHz clock of the radio", "TG-3541CE 32.7680KXA3", "C1987384", "lcsc:OSC_Epson_TG-3541CE", "Epson TCXO, 3.2x2.5mm"),
    part("YW1", "26MHz 16pF Crystal of the radio", "X3S026000BG1S-HU", "C136078", "lcsc:CRYSTAL-SMD_4P-L3.2-W2.5-BL", "3225 26MHz 16pF +-10ppm"),
    part("LP1 LP2 LP3", "1.0uH 2520 Power Inductor", "CMLO252010T1R0MTT", "C5122469", "tau_zero:L_Cybermax_CMLO252010T",
         "Cybermax 1.0uH 2520 inductor for AXP313A DCDC1..3"),
    part("L2", "1.5uH 2520 Power Inductor", "AOTA-B252010S1R5MT", "C24383011", "tau_zero:L_Abracon_AOTA-B252010S", "Abracon 1.5uH inductor for the 3.3V buck"),
    part("LW1", "4.7uH 2520 Power Inductor", "PNLS252010-4R7M", "C2849424", "lcsc:IND-SMD_L2.5-W2.0-B", "4.7uH inductor for the core buck of the radio"),
    part("TYPEC1 TYPEC2", "USB Type-C 16-Pin SMD Receptacle", "TYPE-C-31-M-12", "C165948", "tau_zero:HRO_TYPE-C-31-M-12",
         "Korean Hroparts 16-pin USB 2.0 Type-C right-angle SMD receptacle"),
    part("ANT1", "2.4 GHz chip antenna", "AANI-CH-0070-T", "C50311081", "lcsc:ANT-SMD_4P-L1.0-W0.5_2450AT07A0100001T", "Abracon 1.0x0.5mm chip antenna"),
    part("ED2 ED3 ED4", "24V ESD diode on VBUS and the CC lines of TYPEC1", "PESD24VF1BLYL", "C2443373", "tau_zero:PESD24VF1BL_SOD882_Nexperia",
         "Nexperia 24V 0.3pF ground-referenced ESD diode"),
    part("D17", "40V 1A SOD-323 Schottky Barrier Diode", "B5819WS", "C22624", "lcsc:SOD-323_L1.8-W1.3-LS2.5-RD", "Schottky diode in the CEC pull-up"),
    part("Q4 Q5", "N-Channel MOSFET (SOT-323)", *FET, "ROHM 2SK3018T106 30V 100mA, HDMI DDC level shifters"),
    part("Q2", "P-Channel MOSFET (SOT-23)", "AO3401A", "C15127", "lcsc:SOT-23_L2.9-W1.3-P1.90-LS2.4-BR", "AO3401A 30V, inverts ID of U7 for U4"),
]
taken = {r for row in FIXED for r in row["refs"]}
gone = {"D16", "Q1", "Q3"}
kept = [row for row in d["bom"] if not taken & set(row["refs"]) and not gone & set(row["refs"])]
d["bom"] = kept[:1] + FIXED + kept[1:]
need = {row["id"]: row for row in d["requirements"]}
need["R2_SCHEMATIC_TOPOLOGY"].update(
    how_met="Complete hierarchical schematic in hardware/ (hardware/tau-zero-rpi-clone.kicad_sch + 7 sub-sheets: power_pmic, "
            "soc_core_clock_flash, ddr3_memory, hdmi_sd_gpio_fpc, usbc_leds_wifi, wifi_ap6212, microsd_testpads): Allwinner H616/H618 ball assignments, AXP313A "
            "PL0/PL1 I2C and rail tree, 16-bit DDR3L mapping, SPI0 NOR flash, SDIO1 Wi-Fi, Mini-HDMI, USB0 FEL OTG / USB1 Host, and "
            "24-pin/40-pin I/O. Memory and radio differ from the reference: firmware/BRINGUP.md lists the changes.",
    quantity="Top sheet + 7 hierarchical sub-sheets, 0 ERC errors")
need["R3_6LAYER_IMPEDANCE_POFV"].update(
    how_met="JLCPCB 6-layer stackup JLC06101H-1080B (1.0 mm, 0.0764 mm 1080 outer prepregs), through vias only. In1.Cu and In3.Cu carry "
            "GND, In4.Cu carries power, F.Cu, In2.Cu and B.Cu carry signals. Project min_clearance = 0.09 mm, min_track_width = 0.09 mm and "
            "min_hole_clearance = 0.20 mm in hardware/tau-zero-rpi-clone.kicad_pro with no silenced DRC rules. DDR3L is 50 ohm single-ended "
            "and 100 ohm differential.",
    quantity="6 copper layers, 0.09 mm track/space, 0.20 mm hole clearance, 0 DRC & route_quality errors")
need["R4_JLCPCB_SOURCING"].update(
    how_met="Every placed part has an in-stock LCSC number and a footprint in hardware/ (table bom above and docs/fab/electrical/CHANGES.md). "
            "Gerbers, drill, BOM and CPL are written to fab/ from hardware/tau-zero-rpi-clone.kicad_pcb.",
    quantity="LCSC stock for 5 boards with JLCPCB loss allowance, 6-layer Gerbers")
# Work orders and choices for the LPDDR4 board. They stay in the history of this file and in docs/.
STALE = ("LPDDR4 single-ended", "Staged routing-only execution", "DDR single-ended impedance target", "Routing restart continuation",
         "Routing continuation on", "Component MPNs, ", "Withdrawal of 25 Nov")
rows = [row for row in d["decisions"] if not row["question"].startswith(STALE)]
FIRST = "Memory, radio and process of the six-layer board"
for row in rows:
    q = row["question"]
    if q.startswith("Deliverable scope"):
        row.update(question="Deliverable scope and LCSC sourcing for 0-stock MPNs", choice="Bare SBC PCBA with in-stock LCSC parts (H616 C5365289 for H618)")
    elif q.startswith("Project DRC clearance rules"):
        row.update(choice="Enforce min_clearance >= 0.09 mm and min_track_width >= 0.09 mm in tau-zero-rpi-clone.kicad_pro with zero silenced DRC rules",
                   reason="JLCPCB 6-layer minimum copper clearance and width (0.09 mm) and hole clearance (0.20 mm) without suppressing DRC checks.")
    elif q.startswith("Board origin coordinate lock"):
        row.update(question="Board origin coordinate lock and +1V35_VCC_DRAM power-rail classification",
                   choice="Lock the 65.0 x 30.0 mm board outline origin at (0, 0), and classify +1V35_VCC_DRAM as a power net.",
                   reason="Prevents regressions in board.contract and board.ddr.")
    elif q.startswith("Edge port opening"):
        row.update(choice=row["choice"].replace("F_UFL_ANT\n", "F_ANT ").replace("F_UFL_ANT", "F_ANT").replace(
            "vertical snap-on coax stud without recessed plug cavity", "chip antenna without a port"))
    elif q.startswith("Relocation of U61"):
        row.update(reason=row["reason"].replace("LPDDR4 fan-out vias (DQ5-7, CA5, etc.)", "DRAM fan-out vias"))
if not any(row["question"] == FIRST for row in rows):
    rows.insert(0, dict(question=FIRST, choice="One Samsung K4B4G1646E-BYMA 512 MB DDR3L, AMPAK AP6212 with a chip antenna, JLC06101H-1080B with through "
                                               "vias. No HDI",
                        reason="JLCPCB standard 6-layer assembly. The entries for the 1 GB LPDDR4 ten-layer HDI board were removed here."))
d["decisions"] = rows
yaml.safe_dump(d, open("rea/spec.yaml", "w"), sort_keys=False, width=120, allow_unicode=True)
print("wrote rea/spec.yaml")
