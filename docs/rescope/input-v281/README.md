# USB-C input to eFuse · engineering only

![TYPEC1 VBUS copper before and after](vbus.svg)

On fcd40a9, only B4A9 and C5 were joined. The rear feed now connects both TYPEC1 supply groups to U6.5, ED2.1, RE1.2, R47.1 and C5.1. Four through vias added, including two in U6.5. The ground via at (129.3, 95.125) moved 0.185 mm left. The connector and the USB traces stayed fixed.

[KiCad trials](trials.json) all showed 163 opens versus 168 before. The first route shorted protected and raw power. Two alternatives violated hole and trace clearance. The narrow route passed, while widening to 0.40/0.50 mm caused six errors. Selected 0.34 mm front and 0.42 mm rear contact escape widths with a 0.80 mm rear trunk. The first clean route added an isolated +3V3 In4 patch of 0.115 mm² near (128.8, 95.6). Shifting the ground via back by 0.060 mm and moving the contact escape right 0.040 mm removed it. [Final saved and refilled checks](checks.json) have zero DRC errors, zero parity issues and 155 warnings. ERC is clean. All 1,062 assigned pads were compared, with 473 groups reduced to 468 and no split.

## Power sensitivity

Compare [narrow](narrow.json) and [selected](selected.json) at 2.5 A total, 85 °C copper, 20 µm plating, 0.07 and 0.04 mm meshes. Sweep the share from A4B9 in 25% steps. The endpoints stress one contact group at a time. They do not predict current sharing. On the finer mesh equal-share worst drop fell from 24.70 to 22.29 mV and copper loss from 58.88 to 53.93 mW. Maximum drop fell from 37.28 to 32.40 mV. A single barrel can carry all 2.5 A in that stress case. REA v281 compares active terminals because sensing the idle A4B9 land gives only 12.18 mV in the worst case. Connector, return, eFuse and downstream losses, dynamics and temperature rise remain unverified.

[USB0 geometry](pair.json) and [In2 reference coverage](planes.json) stayed unchanged. Coverage records total and uncovered centerline mm against each ground plane. The aggregate 4.412 mm length difference and all 79 DDR messages remain open for review. The [scratch package](package.json) matched 13 Gerbers and two drill files. BOM and placements were byte unchanged. Published manufacturing files remain frozen.

## Next electrical checks

The [net inventory](inventory.json) counts unconnected items per net. Presence in the associated pad list does not establish which endpoint is disconnected. EF_EN, ILIM and EF_OVLO show zero opens. The protected +5V rail still has eight. U2.18 to LP1.1 and U2.19 to LP2.1 remain open, as do reset and PMIC data. Prioritize compact switch loops before routing signal detours. For Wi-Fi, WL_LPO has zero opens but WL_REG_ON from U1.A2 to UW1.12 and both SDIO D2 and D3 are open. UW1.2 has no RF connection to R10.1. Startup timing and RF performance cannot pass on this board.

Three isolated follow-up trials joined U2.8 to CP12.1 with a 0.30/0.15 mm through via at X 132.5 mm. Each reached 162 opens on refill with one extra isolated copper warning. See Y [97.705](vref97.705.json), [97.730](vref.json) and [97.780](vref97.78.json) mm. None are included. Address the +3V3 island with the local plane and return layout before adopting a VREF escape.

## Supplier review

[Intermediate board 191f15f4](first-review.json) completed all 34 JLCDFM checks. Danger remained 864. Warnings increased from 800 to 803 with one each for trace spacing, mask opening exposing a trace and via-to-pad. Locate them before assuming causality. Four additional through holes bring the drill count to 728, with 177 potential via-in-pad sites including two new intersections at U6.5.

[Final candidate 4b7f3d7c](factory.json) was recognized as six layers and 30 × 65 mm. The CopperPilot job returned 30 unanalyzed rows after its 240 second analysis window. Zero analyzed checks gives no clearance evidence. Re-read the existing viewer with dfm-summary and confirm the filename Tau6L-4b7f3d7c-DFM-ONLY before considering another upload.
