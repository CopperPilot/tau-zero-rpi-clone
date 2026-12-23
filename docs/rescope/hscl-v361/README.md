# HDMI control clock and hot-plug escape

**Engineering checkpoint f486b2d1. Keep fabrication on hold.** The [saved and
refilled KiCad 10.0.4 results](checks.json) agree on 34 opens, down from
35 at [c0a20d3f](../pi3-v360/README.md). ERC, schematic parity, other DRC
errors and warnings are zero. Neither board can be released.

![Back copper and the rejected R49 bore placement](clock.svg)

## What changed

The pull-up and Q4 previously formed a separate island. A rear route
under the USB power area now joins U1.F19 to Q4.2 and RH13.2. The
[before](signals_before.json) and [after](signals_after.json) paths include
barrel travel. U1 to Q4 measures 17.973 mm, U1 to RH13 measures 19.942 mm
through Q4, with one transition. Hot plug from U1.G18 to RH3.1 shortened
from 73.815 to 72.171 mm with four transitions, and the path to RH15.1
from 49.060 to 47.416 mm with two. CEC to RH6.1 stayed at 20.579 mm.
SDA and the eight transmitter connections still need routing.

Only Q2 moved, 0.22246 mm without rotation. Its rear pin mark followed it.
The [scope check](scope.json) bounds Q2 travel to 0.25 mm, identifies
the five changed nets and verifies no split. The [control tests](controls_after.json)
cover 130 connections and 95 length bounds. [Added and removed copper](copper.json)
gives a net increase of one through via, to 682. One short IO feed now
necks to 0.132 mm. [New narrow gaps](route-gaps.json) remain at zero under
the 0.10 mm screen. Existing flags remain. The [saved and fresh fill
screens](repeat.json) match on both thresholds.

[USB](usb_after.json) retains both plug orientations for ports 0 and 1.
Port 2 still fails skew and branch checks and port 3 still lacks controller
links. [DDR](ddr_after.json) still has 78 findings. The [93 reference
comparisons](reference_after.json) found no regression on the 52 DDR nets.
Of 18.439 mm of HSCL trace, 18.255 mm lies outside the projected ground or
DRAM supply on the candidate reference layers in the [geometry screen](geometry_after.json).
The rear face borders a mixed power layer. Return current, hot-plug length,
DDC rise time, level shifting and interference still need review. This
route counts as connected only.

## Manufacturing evidence

Moving the R49 ground via by 36 µm passed the [KiCad checks except opens](rejected-r49-checks.json)
but the [bore inspection](rejected-r49-bores.json) found a 14 µm overhang.
That geometry was rejected. Keeping the via centered as before restores
22 µm inset at R49.2 and 15 µm at R49.1. [Nominal checks](bore335_after.json)
find zero partial contacts and 142 contained via faces. The [registration
sweep](registration.json) at 0, 25, 75 and 106.066 µm radial offsets flags
0, 27, 80 and 119 bores. At 75 µm the same 85 via and pad pairs are exposed
as before. The 75 µm example uses the [general hole position figure](https://jlcpcb.com/capabilities/pcb-capabilities).
The larger case tests the diagonal of two independent axis limits.
These are geometric sensitivities. Neither cap quality nor actual
post-fill registration is known.

[JLCDFM](factory.json) analyzed 33 checks per file. The starting board
had 616 dangers and 865 warnings. The first joined board 1b6ba256 had
620 and 872. Widening four hot-plug segments from 0.100 to 0.102 mm and
moving one nearby ground via by 4 µm on each axis reduced this to 616
and 876. Four width dangers became warnings. The first upload of the
last archive had no receipt and a stalled transfer. One retry reached
the labeled viewer. All three reports are bound to the DFM-only archives.
The [detail samples](factory-details.json) and [60 visible trace-spacing
danger locations](spacing.json) do not establish clearance of the entire
design. That location set did not change at 25 µm matching tolerance.
Three other viewer rows exposed 50 of 108, 133 and 466 findings each.
Two pad-spacing dangers remain.

## Power and release checks

The [CPU](refined_cpu.json), [system](refined_sys.json) and [GPIO bank](refined_3v3.json)
paired checks remain within 0.5 mV at both mesh pitches. The [fixed
reference](cpu-anchor.json) reveals 0.624 mV cumulative CPU regression
at 1 A since d5329c26. **This fails the new 0.5 mV cumulative check.**
Recover CPU copper before retaining the next inner-layer route. DC
sensitivities exclude return drop, source dynamics and thermal coupling.

A clean checkout of board commit 19e2d2b passed 40 six-layer tests. Its
[package check](package.json) and fresh export matched all 15 machine files
after date normalization, BOM and CPL. The board has 199 placements,
50 front and 149 rear. The [placement change](bom_changes.json) keeps the
69 BOM lines, process and connector locations. There is no new quote,
supplier assembly approval or replacement of published manufacturing data.
Next, test the PI1 escape and a wider CPU pour together.
