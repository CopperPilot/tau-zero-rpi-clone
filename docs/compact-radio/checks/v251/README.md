# Can the factory make these routes at their intended impedance?

**Hold fabrication and assembly.** The H19 PCB and its schematic are unchanged from [68c021a](https://github.com/CopperPilot/tau-zero-rpi-clone/tree/68c021a/hardware). The saved core dimensions differ from the listed JLCPCB options. With the listed half-ounce profile, moving just one plane fixes part of the geometry but puts a ground void under a memory line. Keep H19 as the common checkpoint for the next trials.

## Evidence and limits

[REA v250](https://github.com/CopperPilot/rea-hardware/pull/115) adds a section-by-section electrostatic check. [v251](https://github.com/CopperPilot/rea-hardware/pull/116) checks current conservation on thin meshes without relaxing the 1 µA threshold. The [prototype](prototype.json) and [production](critical.json) runs return FAIL with 245 and 284 errors respectively. These counts include overlapping screens and 59 and 66 missing checklist records. Only 01.05 is reviewed. Neither verdict grants a release. [H19](../v249/README.md) remains the source for the clean KiCad 10.0.4 checks, package cross-check, provisional parts estimate and outstanding factory DFM. No order files changed.

The new gate covers 46 memory singles, five memory pairs, four HDMI pairs, four USB pairs and the antenna feed. Singles use all straight runs. Pairs use mutual, parallel, same-layer sections of equal width within three widths, once per pair. For example, only 56.20 mm of the 77.67 mm on the positive memory clock and strobe legs has that coverage. USB1 has no such overlap at all. Its unmodeled length is a failure. Neither a passing segment nor short unpaired portions earn eye or timing approval. The ±10% geometry band and 1 mm cumulative reporting threshold are engineering screens. The 50/100 Ω LPDDR4 nominal targets come from Allwinner. TI AM62x limits remain comparative only.

[Four-case replay](stack.json), unchanged positions, widths, loads, drills and copper patterns. DQ and DQS show a typical 90 µm trace on In2, 105 µm edge gap for DQS. Power loss includes only the modeled copper of 12 nets.

| Stack | Section findings / 60 | DQ Ω | DQS Ω | DDR singles outside / 878.62 mm | DDR pairs outside / 56.20 mm | Copper mW | CYW F7 margin mV |
|---|---:|---:|---:|---:|---:|---:|---:|
| KiCad saved | 35 | 47.42 | 81.50 | 172.54 | 53.72 | 201.30 | −23.82 |
| JLCH10161HN1-1078 | 56 | 71.73 | 98.29 | 878.62 | 15.14 | 196.12 | −23.76 |
| JLCH101611N1-1078 | 48 | 63.14 | 87.45 | 706.08 | 35.93 | 120.49 | −8.89 |
| JLCH101611N1-1078D | 13 | 51.94 | 81.39 | 0 | 41.37 | 121.94 | −8.94 |

One-ounce inner foil still misses the F7 budget. The D option leaves substantial paired-geometry risk even with ideal references. It is a sensitivity case only. The calculator returned blank widths on the D selections tried. There is no confirmation of that stack for the order, approved process change, factory quote or established cost delta.

## Cross-check with the manufacturer

On 19 December 2026 the [JLCPCB calculator](https://jlcpcb.com/pcb-impedance-calculator) gave a 0.2489 mm single-ended 50 Ω width on L3 with L2/L5 references for JLCH10161HN1-1078, or 0.0848 mm with L2/L4. Current DQ width is 0.09 mm. The [replay](reorder.json) records ten displayed non-coplanar examples including width and differential gap. Relative to the requested targets the independent ideal model differed by −5.68% to +3.43%. No correction factor applied. Do not use borderline values for acceptance.

Model assumptions follow the [published coating information](https://jlcpcb.com/impedance). Use 30.48 µm between traces and 15.24 µm over copper, Dk 3.8. The earlier uniform 10 µm, Dk 3.6 RF example gave 53.70 Ω. Updating the coating alone gives 51.70 Ω on saved copper, versus 56.02 Ω bare and 47.03 Ω with ideal continuous guards 0.10 mm away. Actual coverage varies. Use Dk 4.6 for FR4 cores, proxy 1078 by 1080 at 3.91, and proxy 2313 by 3313 at 4.10. The three-ply D gaps use the thickness-weighted mean. The 71.73 Ω single moves to 71.78 Ω at double resolution. Independent ±10% width, ±10% height and ±0.2 Dk sweeps span 68.89 to 74.31 Ω. These are scenario results, with no statistical inference. Launched waves, etch shape, material lots, holes, loss, other nets, actual plane cuts, power-plane impedance and radiation need separate checks.

## One physical experiment

[All 720 permutations](reorder.json) retain F, B, In1, In8 and the via spans. Order is the old artwork number at each new In2 through In7. Rank by findings, aggregate outside length, integrated squared relative error, close overlap then maximum distance to the previously checked ground. Only 14 keep the old selected ground unscreened on every signal layer. Ten also avoid increasing the maximum distance or the overlap of critical trace centerlines with other-net traces on adjacent layers separated by under 0.1 mm. This overlap counts each selected trace and includes crossings. It is a risk proxy. The unrestricted 46-finding option puts an intervening plane between 535.44 mm of signal trace and the old ground.

**S1** exchanged the complete In3 and In4 artwork and layer roles on the listed half-ounce stack. After KiCad refill, [saved](S1-saved.json) and [fresh refill](S1-refill.json) DRC show zero warnings, errors, parity issues and opens. [Replay of the physical trial](trial.json) retains 3,837 tracks, 5,955.01 mm and 1,073 vias. The half-ounce comparison improves from 56 to 47 section findings, 929.48 to 578.40 mm outside the screen, and 225.08 to 91.47 mm of close overlap. Copper loss is 196.23 mW after the swap. Even the best permutation leaves 486.06 mm of single-ended DDR outside.

![DQ27 on the same path over the previous and proposed ground artwork](DQ27.png)

Projection on the old selected ground still shows a worst gap of only 0.0823 mm away from vias. Rechecking In2 against its new nearest ground finds nine nets with gaps over the 0.5 mm screen, including DQ27 at 3.16 mm and HTX0_P at 2.80 mm. HDMI CEC runs through the ground under DQ27. The farther plane remains. Roll S1 back. Any renewed trial must check the nearest actual fill, relocate the interfering signals, assess the complementary layers and remeasure skew and USB branches. No extra process or part was adopted.

Reproduce with REA v251 on PYTHONPATH. Use `python tools/channel_sections.py --dc` for the four cases, `python tools/layer_sweep.py` for the permutation comparison and `python tools/check_design.py` with and without `--prototype` for the full board checks. The permutation study does not write a board. S1 was separately remapped, refilled and checked in an isolated KiCad project.
