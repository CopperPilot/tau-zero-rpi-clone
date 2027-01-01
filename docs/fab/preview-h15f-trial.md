# JLCPCB's placement preview of h15f: a trial, and what of it counts for h15g

**TRIAL h15f, not the release.** h15f (board SHA-256 2888f5c4…, MD5 1980e4c3) is withdrawn as release board. The JLCPCB agent looked at the preview on 1 Jan 2027, 08:53 IST. Nothing was ordered, the cart stayed empty, no message went to JLCPCB. Package: commit 1d2a923.

| Uploaded | SHA-256 |
|---|---|
| BOM, 242 parts on 89 lines | `11a25fedd0be721e4acae0f371f677b678efd2beca1c7025fc5bb08c8f1ab75f` |
| CPL, 242 rows | `cd74593ba5861b4689d860fb15d02bec7ff30c8a3b7c67aeffde4722a964cdf0` |
| Gerber zip | `898bc456c9f061049e334c16face427f413879d80bc1e08f7a9a9eb4c0a071ca` |

## What was seen

50 parts: the 47 of the package's `PREVIEW.md`, and LW1, C51 and CS13. **Not all 47 are proven.**

| Result | Parts |
|---|---|
| JLCPCB's own mark agrees with our pin 1 (31) | CP26, ED11, ED12, UW1, D17, U2, U61, U8, Y3, U10, U4, U5, U9, U3, U7, ED10, ED15, ED17, ED9, XS1, YW1, Q2, Q4, U1, UD1, J1, ED7, U6, Q5, D1, D2 |
| No single pin 1 mark. Opening outward, contacts on their lands; the body fits one way only (3) | HDMI1, TYPEC1, TYPEC2 |
| On its lands, but the picture shows no pin 1 (9) | ED20, ED21, ED22, ED23, ED24, ED25, ED26, ED27, DP40. Their angle rests on JLCPCB's library footprints, see [jlc-orientation.md](jlc-orientation.md) |
| No mark and no polarity, in place (3) | C51, CS13, LW1 |
| The dot is at the other end, not turned (2) | ED16, ED8: C2905641, whose data sheet calls it "1-Line Bi-directional TVS Diode", so the end does not matter ([jlc-orientation.md](jlc-orientation.md)) |
| **Seen in a second upload (1)** | **ANT1**, C50311081: not placed in the first one, since it had no stock at 08:55. Uploaded again with the same two files at 09:52, picture of 09:55 IST: on the top at 90, body drawn, JLCPCB's pin 1 mark on our pad 1 at the feed, away from the board edge. Picture, not in the repository: `/media/NG/tau-fab/jlc-work/h15f-ant1r/ANT1.png` (SHA-256 `7d070a37ebabf08e5f12d282f4d52b39a08e29596e740491c41c81b915ee0530`), full view `top.png` (`9107de1dae909e900ea2d0c8621ad6c5bd0b7058d4bfd6345af3c6411e58325d`). Stock then 33, 30 orderable. The fallback C43716014 stays without an angle ([record](jlc-orientation.md#ant1-fallback-c43716014-angle-not-seen)) |
| **OPEN (1)** | **TF1**: JLCPCB draws no body for C49260564. Its angle is accepted by the owner, not seen |
| Outside the 50: position seen, body not drawn (5) | LP1, LP2, LP3 on the top, L2 and RE2 on the bottom. JLCPCB draws a checker square instead of a body. Each square lies within 0.11 mm of its CPL position, on the right face; the next part beside RE2's square, CP27, is 0.93 mm away. Body size, angle and fit on the lands were **not seen**. The ends are equal, so half a turn does not matter. **A quarter turn was not seen** |

TF1 has the same checker square, 0.14 mm from its CPL position. These six are all: a search of both full views found no other. Picture: `/media/NG/tau-fab/jlc-work/h15f-checker/found.png` (SHA-256 `9ce960ce1a4a041087a003986a59b8ca854f47350d17eab6f9043f8577b96c50`), not in the repository. `result.txt` does not name the five.

The fit of the five rests on the makers' recommended lands, not on the preview. The board's lands are the same in number, place and size:

| Part | Maker's recommended lands | Lands on h15f |
|---|---|---|
| LP1, LP2, LP3 (C5122469) | Cybermax CMLO252010T, p1: 1.0 mm apart, 2.8 mm overall, 2.1 mm wide | 0.9 x 2.1 mm at -0.95 and +0.95 mm |
| L2 (C24383011) | Abracon AOTA-B252010S, p3: 1.0 x 2.0 mm, 0.8 mm apart | 1.0 x 2.0 mm at -0.9 and +0.9 mm |
| RE2 (C851667) | Yageo mounting guide V10, p4 table 1, 0201 reflow: 0.35 x 0.4 mm at -0.325 and +0.325 mm | 0.35 x 0.4 mm at -0.325 and +0.325 mm |

The maker's figures stand in `land_patterns` of `rea/critical.json`. h15g's lands are compared with them again.

So `rea/tau-zero-rpi-clone.jlc-preview.json` is not written from this, and the package row "Pin 1 seen in JLCPCB's preview" stays red.
One line for each part: `/media/NG/tau-fab/jlc-work/h15f-preview/result.txt` (SHA-256 `8ff4f142a95b3ddc8343a3d3059fb45b7935460abe1474a2659d2f7f7684db09`), 50 pictures in `parts/` beside it. They are not in the repository. The mark of J1 is cut off in `parts/44-J1.png`; it stands in the full view `/media/NG/tau-fab/jlc-work/shots/h15f-top.png`, a triangle at pin 1. The reviewer looked at all 50 pictures and both full views and finds the same 31 marks.

## Resistors, capacitors and inductors along their lands

Looked at on 1 Jan 2027, all 189 of h15f: **184 lie along their two lands, none of them a quarter turn off. 5 cannot be judged.** Two ways for each of the 184:

- **Calculated:** the pads of JLCPCB's own library, turned by the angle in the CPL and mirrored for the bottom, against the line from pad 1 to pad 2 on the board. All within 1 degree.
- **Seen:** the body in the two full views of the preview. LW1 (C2849424) is the weak case: its drawn body shows no end caps, so the picture alone would not prove it.

**The 5:** LP1, LP2, LP3 (C5122469), L2 (C24383011) and RE2 (C851667). JLCPCB has no footprint for these codes, and a new preview will not change that. They are looked at in JLCPCB's placement picture after the order, like TF1: [README](../../README.md#for-the-order-four-routed-edges-10-mm-jlc06101h-1080b-enig), step 5.

This says nothing about the size of the lands. For h15g it holds for every part whose row in the CPL and code in the BOM are the same. Pictures in `/media/NG/tau-fab/jlc-work/h15f-along/`, not in the repository:

| File | SHA-256 |
|---|---|
| `sheet1.png` | `17ba82c2d444305d25b7a53993c7398588ada3e1bb4a811d1fd8fd5aff0f8c4c` |
| `sheet2.png` | `66a317d8a2a4a1709c4945f95df17dd442512e2f6f046caa5aaa1eb68cb1546a` |
| `axis.py`, the calculation | `1f3c410f3af3f6a9251119326437c68e3a54cfc479f5ecb55d7827952f9db6a1` |

## What counts for h15g

Decided by the coordinator on 1 Jan 2027:

1. **CPL:** every row has to be identical. **BOM:** every line has to be identical, except that of ANT1 if its part number changes.
2. If ANT1 changes, ANT1 and its matching parts are looked at again in h15g's preview. The rest carries over.
3. Any other difference in BOM or CPL: that part is looked at again too.
4. Upload, quote and DFM are done with h15g's files in any case. At least CP26, ED11, ED12, UW1, D17, U2, U61 and the parts whose lands h15g widens are then compared once more, and LP1, LP2, LP3, L2 and RE2 are looked at again.
5. TF1 stays open until a picture shows it. Nothing carries over for it. ANT1 was seen on h15f and carries over under rules 1 and 2.

| | h15f | h15g |
|---|---|---|
| BOM, SHA-256 | `11a25fed…`, in full above | **h15g** ____________ |
| CPL, SHA-256 | `cd74593b…`, in full above | **h15g** ____________ |
| Lines of the BOM that differ | | **h15g** ____________ |
| Rows of the CPL that differ | | **h15g** ____________ |
| Parts looked at again, and the result | | **h15g** ____________ |

## Quote of the trial

5 boards, both sides, rails left on, without ANT1, 1 Jan 2027, 08:54 IST: PCB $204.77 and assembly $515.89, together $720.66 before shipping and tax. It is repeated with h15g.
