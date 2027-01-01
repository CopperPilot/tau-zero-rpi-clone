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
| **OPEN (2)** | **TF1**: JLCPCB draws no body for C49260564. **ANT1**: not placed, C50311081 had no stock at 08:55 |
| Outside the 50: JLCPCB draws a checker square instead of a body (5) | LP1, LP2, LP3 on the top, L2 and RE2 on the bottom. Seen by the reviewer in the two full views; RE2 identified by its place in the CPL. They have no direction, so no turn is open, but their fit on the lands was **not seen** |

So `rea/tau-zero-rpi-clone.jlc-preview.json` is not written from this, and the package row "Pin 1 seen in JLCPCB's preview" stays red.
One line for each part: `/media/NG/tau-fab/jlc-work/h15f-preview/result.txt` (SHA-256 `8ff4f142a95b3ddc8343a3d3059fb45b7935460abe1474a2659d2f7f7684db09`), 50 pictures in `parts/` beside it. They are not in the repository. The mark of J1 is cut off in `parts/44-J1.png`; it stands in the full view `/media/NG/tau-fab/jlc-work/shots/h15f-top.png`, a triangle at pin 1. The reviewer looked at all 50 pictures and both full views and finds the same 31 marks.

## What counts for h15g

Decided by the coordinator on 1 Jan 2027:

1. **CPL:** every row has to be identical. **BOM:** every line has to be identical, except that of ANT1 if its part number changes.
2. If ANT1 changes, ANT1 and its matching parts are looked at again in h15g's preview. The rest carries over.
3. Any other difference in BOM or CPL: that part is looked at again too.
4. Upload, quote and DFM are done with h15g's files in any case. At least CP26, ED11, ED12, UW1, D17, U2, U61 and the parts whose lands h15g widens are then compared once more, and LP1, LP2, LP3, L2 and RE2 are looked at again.
5. TF1 and ANT1 stay open until a picture shows them. Nothing carries over for them.

| | h15f | h15g |
|---|---|---|
| BOM, SHA-256 | `11a25fed…`, in full above | **h15g** ____________ |
| CPL, SHA-256 | `cd74593b…`, in full above | **h15g** ____________ |
| Lines of the BOM that differ | | **h15g** ____________ |
| Rows of the CPL that differ | | **h15g** ____________ |
| Parts looked at again, and the result | | **h15g** ____________ |

## Quote of the trial

5 boards, both sides, rails left on, without ANT1, 1 Jan 2027, 08:54 IST: PCB $204.77 and assembly $515.89, together $720.66 before shipping and tax. It is repeated with h15g.
