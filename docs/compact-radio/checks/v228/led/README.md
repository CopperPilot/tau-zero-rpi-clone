# D1 clearance experiment · engineering hold

![Actual top copper at matching scales](comparison.png)

Gold shows D1, white the nominal LED and header envelopes, red the routed board edge.
Header position is inferred from the 0.15 mm supplier result for the original body.
The new gap is a prediction at fixed center. The supplier has not verified this trial.

A move beside D2 with R4 at (174.20,115.86) and D1 at (174.20,117.30) connected
but collided twice with H4's courtyard, clipped two silk areas and left a supply
via attached only on one layer. Rejected.

Instead keep the original center and use [XL-0201SURC C3646923](https://www.lcsc.com/product-detail/led-indication-discrete_xinglight-xl-0201surc_C3646923.html).
[Manufacturer drawing p.7](https://datasheet.lcsc.com/datasheet/pdf/304a1d1b2c4d7c7600fa497b228b8358.pdf?productCode=C3646923#page=7)
gives a 0.65 × 0.35 mm body and 0.17 × 0.28 mm lands separated by 0.24 mm.
Pad 1 is the cathode. The cached placement pattern has pin 1 on the opposite side
of its origin from the custom footprint. The physical cathode is on the right.
Determine the new supplier rotation from numbered pads before exporting CPL.
Never reuse the existing placement file.

- Nominal header clearance increases from 0.150 to 0.225 mm. D1 land to edge
  increases from 0.3575 to 0.4675 mm. No interface, stack or via-count change.
- Ground microvia moved 0.220 mm to the right, leaving a 0.175 mm copper gap
  between land and via annulus bridged by a 0.100 mm trace. The anode trace
  grows by 0.165 mm and the cathode gains a 0.385 mm connection.
- [ERC](erc.json), [saved](saved.json) and [refill](refill.json) all clear including parity.
  REA prototype remains blocked. Compared with [selected](../board.prototype.json),
  all metrics except input hashes and checklist state are identical. The changed
  design invalidated the original KiCad acceptance. 38 local pair flags, 41
  unclassified parts and 301 through-land screens remain. The affected microvia
  was outside that through-land count.
- REA inventory lookup on 18 December 2026 returned 27,891 at JLC and 28,050 at
  LCSC. $0.0687 versus $0.0398 adds $0.1445 to five before attrition and feeder
  costs. No assembly quote. Brightness is graded at 20 mA. A 3.3 V supply and
  5.1 kΩ resistor give 0.196–0.314 mA if Vf is 2.3–1.7 V. That Vf range is
  specified at 20 mA. Actual low-current output needs separate confirmation.

The patch targets the 20ef57c hardware. Run `gzip -dc docs/compact-radio/checks/v228/led/trial.diff.gz | git apply` from the experiment branch in a scratch checkout and run
python3 tools/check_kicad.py. The patch retains the previous conservative courtyard
and electrical symbol, updates D1 instance fields and omits the old STEP.
A dedicated symbol, body model, verified rotation, low-current output check and
fresh supplier DFM are outstanding. Keep the experiment out of production files.
