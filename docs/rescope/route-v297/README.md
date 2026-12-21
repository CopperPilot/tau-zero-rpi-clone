# Routed closures and 0.10 mm track floor · bd8332af

**Fabrication hold.** Parent 7bf9007b. Opens **137 → 131**. Tracks under 0.10 mm **2,748 → 699**.

![Copper F/In2/B before and after; red = new routed copper, blue = widened](route-v297.png)

1. Ran `rea-hw route --passes 40` (REA v271 graft) on a scratch copy. 162 new items, no existing copper
   touched. Snapped six new segment ends onto via centres and pruned new dangling stubs and vias
   until the parent's 85 warnings were back to 85 with no new dangling copper.
2. Kept new copper only on the six nets whose connectivity changed: LRADC (J1.14 to ED17),
   EPHY_TXP/TXN/RXP (J1 to ED16), TYPEC1_CC1 (TYPEC1.A5 to ED3) and the H616 RESET group
   (U1.A16/RS1 to RS7/CS3). Removed 78 redundant items on nets that were already connected
   (GND, +5V, VBUS, PMIC LX1/LX2/VREF and others), so nothing new sits on the switch nodes.
   Net result: 54 segments and 6 vias.
3. Raised 2,049 tracks to JLCDFM's 0.10 mm default (1,650 at 0.0975, 319 at 0.09, 80 at 0.093).
   Widening that broke hole clearance or REA 2W/3W DDR spacing was reverted segment by segment.
   The 699 still under 0.10 mm are DDR address/data/command (691 at 0.0975, 8 at 0.09) plus 3 SDC0_CMD.
   JLC's 6L capability is 0.09/0.09, so these are within process limits but will still show in JLCDFM.

Checks ([verification.json](verification.json)), KiCad 10 with refilled zones, saved:
0 errors, 85 warnings (parent 85), 131 opens, 0 parity issues. ERC 0.
[Pad groups](pad-groups.json): 1,062 pads, 442 → 436 groups, six joins, 0 splits.
REA DDR gate: 79 → 78 findings, with no new findings. One more In2 differential pair meets impedance
([before](ddr-before.json), [after](ddr-after.json)). [Widen map](widen-map.json) lists every changed width.

Review before fab: the EPHY pairs are routed as single-ended traces (each under 7 mm, 100BASE-TX),
and the TYPEC1_CC1 route detours along the top edge.

Still open (131): +3V3_VCC_IO ×15, +3V3 ×8 (power pads off the In4 split), USB1 D± ×8, USB1 VBUS ×3,
HDMI TMDS ×4 pairs + HSDA/HSCL/HHPD, USB3 D±, BT UART RTS/CTS, PMU_SDA, FEL, VRA1 and others.
