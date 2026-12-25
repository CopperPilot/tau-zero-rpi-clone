# Plane taps and FreeRouting graft · REA v270

**Fabrication hold.** Board 9fbb0a50 from 405f3f26. Opens **304 → 193**.

![Copper F/In2/B before and after](route-v270.png)

1. `rea-hw plane-taps` on every inner-filled net placed 12 taps (304 → 300).
   38 pads were refused: no plane region within reach (see the In4 split below).
   `--nets '+3V3*'` crashed; fixed in REA v270 (#135).
2. `rea-hw route --passes 30` on a scratch copy. FreeRouting's session import
   **rewrote all existing copper**: 2,568 DDR/USB0 items re-quantized
   (0.0975 → 0.0976 mm, endpoints moved, 0.30/0.15 vias → 0.35/0.15) and the
   `.kicad_pro` netclasses changed. Not used directly.
3. Instead grafted only the 1,026 new items on non-HS nets onto the tapped
   board. Every DDR, USB, HDMI and RF item is byte-identical to 405f3f26.
4. The graft split two existing groups: +3V3 RC1.1, +3V3_VCC_IO RC3.1/RH7.2
   (new through-vias cut the In4 strip along the bottom edge). Removed the
   66 grafted items of SDC0_DET_N, SDC0_CMD and D17-A; no splits.

Checks ([verification.json](verification.json)): KiCad 10 DRC refilled and saved:
0 errors, 0 schematic-parity issues, 547 warnings (542 before), 193 opens.
ERC 0. 1,062 pads: 609 → 498 groups, 0 splits. REA DDR gate 79 → 79 findings,
same types ([before](ddr-before.json), [after](ddr-after.json)).

Still open (193): HDMI TMDS ×4 pairs and DDC/HPD/CEC, USB1 D±, SDIO to AP6212,
microSD CMD/DET, 24 MHz DXIN/DXOUT, power pads off the In4 split (+3V3 ×18,
+3V3_VCC_IO ×17, +5V ×14, +1V8 ×10, VBUS ×11, HDMI_5V). FreeRouting left
long F/B detours along the board edge on GPIO/FPC nets: review before fab.
