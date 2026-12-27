"""Write rea/spec.yaml for the 6-layer DDR3L re-scope from the archived workspace spec."""
import sys
import yaml

src = sys.argv[1]
d = yaml.safe_load(open(src))
d["product"]["name"] = "Tau Zero 512MB Quad-Core SBC (6-layer)"
d["product"]["summary"] = ("65 x 30 mm 6-layer Allwinner H616/H618 quad-core Cortex-A53 single-board computer with 512 MB "
                           "16-bit DDR3L, AXP313A PMIC, 16 MB SPI NOR, Wi-Fi 4 + BT 4.1 (AMPAK AP6212), Mini-HDMI, dual "
                           "USB-C, MicroSD, 24-pin FPC and 40-pin GPIO, for JLCPCB standard 6-layer PCBA (no HDI).")
f = d["fab"]
f.update(process_variant="jlc-6l-std", layers=6, thickness_mm=1.6, jlc_lcsc_stock_boards=5, assembly_sides=["top", "bottom"], via_process="POFV_epoxy_filled_capped",
         min_clearance_mm=0.09, min_track_mm=0.09, min_via_drill_mm=0.15, min_via_diameter_mm=0.3,
         min_hole_clearance_mm=0.2, min_copper_to_edge_mm=0.3,
         stackup=("JLC06161H-1080A, 1.6 mm: F.Cu (sig) / 1080 0.0764 / In1 GND / core 0.6 / In2 sig / 3313 0.0918 / "
                  "In3 GND / core 0.6 / In4 power / 1080 0.0764 / B.Cu (sig). Saved exactly in Board Setup."))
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
yaml.safe_dump(d, open("rea/spec.yaml", "w"), sort_keys=False, width=120, allow_unicode=True)
print("wrote rea/spec.yaml")
