# Five-board stock check with an assembly allowance

**Sourcing gate open.** The [69-line BOM audit](availability.csv) covers
199 placements per board. Its [machine result](stock.json) names the
exact BOM digest and lists the three retail shortages. The JLCPCB
catalog was read on 23 Dec 2026 at 15:28 UTC, LCSC at 15:25–15:26 UTC.
Retail quantities were keyed by LCSC code. Both assembly catalog reads
agreed on code and part number. Recheck at quotation.

| Basis | Quantity | Lines covered | Estimated parts USD |
| --- | ---: | ---: | ---: |
| JLCPCB at fitted counts | 995 | 69/69 | 216.8385 |
| JLCPCB with planning allowance | 1,797 | 69/69 | 229.2886 |
| LCSC retail at fitted counts | 995 | 66/69 | — |

[REA v349](https://github.com/CopperPilot/rea-hardware/pull/214)
checks both inventories. For JLCPCB, aggregate placements by code,
raise the installed count to at least the catalog placement floor,
add the catalog loss number once, then enforce the purchase minimum.
54 codes increase. This assumption is a planning sensitivity. The
[JLCPCB assembly FAQ](https://jlcpcb.com/help/article/pcb-assembly-faqs-part-2)
gives background on attrition. The actual order allocation, packaging
multiples and feeder requirements still need supplier review. We
reprice each line at its own quantity break. The USD 12.45 difference
excludes board manufacture, setup, assembly, tax and shipping. No
reservation, order or supplier quote was made.

| Part | Code | Fitted | Plan | JLCPCB | LCSC retail |
| --- | --- | ---: | ---: | ---: | ---: |
| TUSB320LAIRWBR | C132554 | 5 | 7 | 9 | 9 |
| 2450AT07A0100001T | C17531353 | 5 | 5 | 51 | 2 |
| CL10A226MQ8NRNC | C59461 | 20 | 30 | 2,833,217 | 0 |
| CL03A105MP3NSNC | C170153 | 45 | 65 | 29,962 | 0 |

The USB-C controller leaves two units above the planned count.
Recheck before release. Keep the radio and capacitors assigned while
checking packaging and equivalent sources. Replacing a capacitor requires
bias, temperature, height and land checks. Changing the antenna also
requires a new footprint, keepout, feed and matching review.

Run the live report from the repository root against the current
engineering BOM. Exit 1 flags a shortage even where the assembly line has
inventory. Missing inputs or catalog quantities stop the report.

```sh
python tools/rescope/availability.py path/to/current-bom.csv > availability.csv
```

The paired REA gate records per-code quantities in `build/rea/parts.json`.
Replay checked the code, fitted references, reserve quantity and remaining
stock for every BOM line. The board and its manufacturing outputs are
unchanged. Fabrication remains on hold.
