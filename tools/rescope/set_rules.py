"""Net classes, rules and DRU for the 6-layer JLC06101H-1080B board (DDR3L x16).

RF50 comes from rea_hardware.quasitem on JLC06161H-1080A (27 Dec 2026). JLC06101H-1080B has the same outer prepreg, so the same values:
  outer microstrip (h 0.0764, Dk 3.91, mask): 0.12 -> 51.1 ohm, 0.122 -> 50.7 ohm, 0.155 -> 44.9 ohm
The In2.Cu and pair values below are from the 3313 stack. docs/fab/stackup/REPORT.md has them for 1080A:
  In2.Cu stripline (0.1088 to In3, 0.55 to In1): 0.12 -> 52.0 ohm, 0.13 -> ~50 ohm
  pair 0.10/0.15: F.Cu 100.7, In2.Cu 94.8 ohm;  pair 0.10/0.10: F.Cu 90.3, In2.Cu 86.4 ohm
Run from the repository root.
"""
import json
from pathlib import Path

PRO = Path("hardware/tau-zero-rpi-clone.kicad_pro")
DRU = Path("hardware/tau-zero-rpi-clone.kicad_dru")


def cls(name, track, clearance=0.1, via=(0.4, 0.2), dp=(0.1, 0.15), prio=0):
    return {"bus_width": 12, "clearance": clearance, "diff_pair_gap": dp[1], "diff_pair_via_gap": 0.25,
            "diff_pair_width": dp[0], "line_style": 0, "microvia_diameter": 0.25, "microvia_drill": 0.1, "name": name,
            "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": prio, "schematic_color": "rgba(0, 0, 0, 0.000)",
            "track_width": track, "tuning_profile": "", "via_diameter": via[0], "via_drill": via[1], "wire_width": 6}


CLASSES = [
    cls("Default", 0.1, clearance=0.09, prio=2147483647),
    cls("Power", 0.25, via=(0.45, 0.25), prio=1),
    cls("RF50", 0.122, clearance=0.15, prio=2),
    cls("HS_DDR_CA", 0.12, clearance=0.09, via=(0.3, 0.15), prio=3),
    cls("HS_DDR_CK", 0.1, clearance=0.09, via=(0.3, 0.15), dp=(0.1, 0.15), prio=4),
    cls("HS_DDR_BYTE0", 0.12, clearance=0.09, via=(0.3, 0.15), prio=5),
    cls("HS_DDR_BYTE1", 0.12, clearance=0.09, via=(0.3, 0.15), prio=6),
    cls("HS_DDR_DQS0", 0.1, clearance=0.09, via=(0.3, 0.15), dp=(0.1, 0.15), prio=7),
    cls("HS_DDR_DQS1", 0.1, clearance=0.09, via=(0.3, 0.15), dp=(0.1, 0.15), prio=8),
    cls("HS_HDMI_TMDS", 0.1, clearance=0.09, via=(0.3, 0.15), dp=(0.1, 0.15), prio=9),
    cls("HS_USB_DIFF", 0.1, clearance=0.09, via=(0.3, 0.15), dp=(0.1, 0.1), prio=10),
]

PATTERNS = [("RF50", "*RF_LINE"), ("RF50", "*ANT_FEED")]
PATTERNS += [("Power", p) for p in ("+*", "/+*", "*/+*", "VBAT*", "*VBAT*", "VBUS*", "*VBUS*", "VSYS*", "*VSYS*",
                                    "VIN*", "*VIN*", "*5V*", "*3V3*", "*12V*", "GND", "/GND", "*PGND*")]
PATTERNS += [("HS_DDR_CK", "DDR_CK_P"), ("HS_DDR_CK", "DDR_CK_N"),
             ("HS_DDR_DQS0", "DDR_DQS0_P"), ("HS_DDR_DQS0", "DDR_DQS0_N"),
             ("HS_DDR_DQS1", "DDR_DQS1_P"), ("HS_DDR_DQS1", "DDR_DQS1_N")]
PATTERNS += [("HS_DDR_BYTE0", f"DDR_DQ{i}") for i in range(8)] + [("HS_DDR_BYTE0", "DDR_DM0")]
PATTERNS += [("HS_DDR_BYTE1", f"DDR_DQ{8 + i}") for i in range(8)] + [("HS_DDR_BYTE1", "DDR_DM1")]
PATTERNS += [("HS_DDR_CA", f"DDR_A{i}") for i in range(16)]
PATTERNS += [("HS_DDR_CA", n) for n in ("DDR_BA0", "DDR_BA1", "DDR_BA2", "DDR_RAS_N", "DDR_CAS_N", "DDR_WE_N",
                                        "DDR_CS_N", "DDR_ODT", "DDR_CKE")]
PATTERNS += [("HS_HDMI_TMDS", f"HTX{c}_{s}") for c in "012C" for s in "PN"]
PATTERNS += [("HS_USB_DIFF", f"USB{i}_{s}") for i in range(4) for s in ("DP", "DM")]

RULES = {
    "max_error": 0.005, "min_clearance": 0.09, "min_connection": 0.0, "min_copper_edge_clearance": 0.3,
    "min_groove_width": 0.0, "min_hole_clearance": 0.2, "min_hole_to_hole": 0.2, "min_microvia_diameter": 0.25,
    "min_microvia_drill": 0.1, "min_resolved_spokes": 2, "min_silk_clearance": 0.05, "min_text_height": 0.8,
    "min_text_thickness": 0.15, "min_through_hole_diameter": 0.15, "min_track_width": 0.09,
    "min_via_annular_width": 0.075, "min_via_diameter": 0.3, "solder_mask_to_copper_clearance": 0.0,
    "use_height_for_length_calcs": True,
}

DRU_TEXT = """(version 1)
# JLC06101H-1080B, standard 6-layer process: through vias only, 0.15 mm drill minimum,
# POFV (filled and capped) via-in-pad allowed. No blind, buried or micro vias.
(rule "no_hdi_vias"
  (condition "A.Type == 'Via' && A.Via_Type != 'Through'")
  (constraint disallow via))
(rule "via_annular_ring"
  (condition "A.Type == 'Via'")
  (constraint annular_width (min 0.075mm)))
# 0.09 mm neck-down only inside the BGA fields
(rule "bga_neckdown"
  (condition "A.intersectsArea('neck_U1') || A.intersectsArea('neck_UD1') || A.intersectsArea('neck_UW1')")
  (constraint track_width (min 0.09mm))
  (constraint clearance (min 0.09mm)))
# inner pairs: 0.10/0.20 is 100 ohm on the inner signal layer, the gap is at least 0.15
# KiCad 10 judges a whole pair with the rule of its first track, and that is on an outer layer. A rule with an inner (layer ...) is then never used.
# So the first rule has no layer. The second one takes the outer layers out again: it needs B, which KiCad only gives when it looks at one place.
(rule "inner_100R_pairs"
  (condition "A.hasNetclass('HS_DDR_CK') || A.hasNetclass('HS_DDR_DQS0') || A.hasNetclass('HS_DDR_DQS1') || A.hasNetclass('HS_HDMI_TMDS')")
  (constraint diff_pair_gap (min 0.15mm) (opt 0.2mm)))
(rule "outer_100R_pairs"
  (layer outer)
  (condition "(A.hasNetclass('HS_DDR_CK') || A.hasNetclass('HS_DDR_DQS0') || A.hasNetclass('HS_DDR_DQS1') || A.hasNetclass('HS_HDMI_TMDS')) && B.Type != ''")
  (constraint diff_pair_gap (min 0.09mm) (opt 0.15mm)))

# JLCPCB asks more at the plated hole of a part than at a via (min_hole_clearance, 0.20): "PTH to Track 0.28mm" and
# "Inner layer PTH pad hole to copper clearance 0.3mm", tracks and fills. The hole counts, not its ring: on an inner layer the ring may be gone.
# Vias are left out: KiCad would also measure from the hole of a via to the land of the part. process_checks.py measures their copper.
(rule "part_hole_to_outer_track"
  (layer outer)
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole' && B.Type == 'Track'")
  (constraint hole_clearance (min 0.28mm)))
(rule "part_hole_to_inner_copper"
  (layer inner)
  (condition "A.Type == 'Pad' && A.Pad_Type == 'Through-hole' && B.Type != 'Via'")
  (constraint hole_clearance (min 0.3mm)))
"""


def main():
    d = json.loads(PRO.read_text())
    d["net_settings"]["classes"] = CLASSES
    d["net_settings"]["netclass_patterns"] = [{"netclass": c, "pattern": p} for c, p in PATTERNS]
    bd = d["board"]["design_settings"]
    bd["rules"].update(RULES)
    bd["track_widths"] = [0.0, 0.09, 0.1, 0.12, 0.122, 0.2, 0.25, 0.4, 0.6]
    bd["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.3, "drill": 0.15},
                            {"diameter": 0.4, "drill": 0.2}, {"diameter": 0.45, "drill": 0.25},
                            {"diameter": 0.6, "drill": 0.3}]
    PRO.write_text(json.dumps(d, indent=2) + "\n")
    DRU.write_text(DRU_TEXT)
    print("classes", len(CLASSES), "patterns", len(PATTERNS))


if __name__ == "__main__":
    main()
