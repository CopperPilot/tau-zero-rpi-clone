# Rear 1.8 V connections and DRAM regression · REA v291

**Fabrication hold.** Board 1ce2985a reduces [KiCad opens from 150 to 147](checks.json) and warnings from 92 to 87 on both saved and refilled copper. Five dangling vias are now connected. There are still 75 dangling vias, ten dangling tracks and two isolated copper warnings. ERC, DRC errors and parity remain zero. [All 1,062 assigned pads](stable.json) retained their connectivity across refill with 452 groups. No new drills or placement changes.

![Rear copper before and after](map.svg)

D11 to D12 and D18 to F18 use 0.16 mm rear traces. The straight F18 to H17 route shorted HCEC. A 0.12 mm detour ran too close to HHPD. The retained 0.10 mm section passes between the vias with 0.20 mm nominal hole-to-trace clearance, exactly at the configured limit. Review process tolerance. The [1.8 V rail](islands.json) fell from ten groups to seven. **U2.15 is still isolated** and none of these processor pins has a supply path yet.

## Rejected D10 trials

The In4 extension from E18 disconnected LP3.2, CP10.1, CP15.1 and U2.4 from the other 37 DRAM pads. A 0.10 mm In4 bridge from (136.91, 99.7709) to (137.56, 99.7709) restored topology at 149 opens and zero errors. Moving a U1.A18 ground via instead shorted USB0_DM. Neither trial was retained.

[The bridge](bridge.json) increased worst drop from 22.54 to 38.45 mV at UD1.C1. All 23 loads exceeded the 1 mV comparison tolerance. [The retained route](final.json) had zero increase. Run REA v291 on refilled boards with the [same load file](loads.json).

```
rea-hw compare-rail BEFORE AFTER --net +1V35_VCC_DRAM --source LP3.2 --loads loads.json --pitch-mm .09 --copper-c 85 --wall-um 20 --tolerance-mv 1
```

The 1 A equal split and tolerance are experiment assumptions. These are sheet and barrel estimates. They do not qualify the supply or account for transient loads. Under the [previous cases](../feeds-v288/README.md), [CPU and SYS](fixpower.json) remain 37.05 and 19.29 mV, [Wi-Fi](ccthree.json) 34.61 mV and [5 V](ccfive.json) 114.49 mV. [USB0](pair.json), [DQS0](dqs.json), [selected reference coverage](planes.json), 79 DDR messages and 37 decoupling findings are unchanged.

## Verification and next work

The [scratch package](package.json) matched independent exports of 13 layers and two drill files. The BOM and CPL hashes are unchanged. The 427 pin mappings and 198 placement screens reproduced the [previous results and limitations](../feeds-v288/README.md). No supplier signoff, stock or price confirmation.

A source via at (130.88, 99.75) collided with CP2 ground and the CPU feed. The CP2.1 center hits LP1 on the opposite side. A third trial at (130.70, 100.115) shorted U2-LX1 and missed LP1 and CPU hole clearance. Next test a coordinated CP2 and ground-return move with the CPU feed and LX1 protected. Keep the D10 route out until the DRAM path has a lower-resistance crossing.

[Matched CopperPilot JLCDFM reports](record.json) completed all 34 checks. Danger stayed at 875. Warnings rose from 859 to 860, entirely in via-within-pad (56 to 57). The via UUIDs, nets, locations, diameters and drill sizes are identical on both boards. The cause is unresolved. Retain this only as a routing checkpoint and inspect the supplier detail locations before any release.
