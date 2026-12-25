# PI1 reaches GPIO pin 12

**Fabrication hold.** Board 1ba619f2 has [33 opens](checks.json), down
from 34 on [f486b2d1](../hscl-v361/README.md). KiCad 10.0.4 on both the
saved and refilled boards found zero other DRC errors, warnings and
parity issues. ERC is clean. The [second refill](repeat_after.json)
also reproduced the two local copper-clearance screens.

![Front and rear views of the three escape geometries](escape.svg)

## Why two connected layouts got different decisions

The middle trial 50aa9b44 was connected and passed KiCad clearance.
The [board suite](rejected-tests.json) found two problems in that
trial. A 0.15 mm through drill was centered in U1.D4, and the header
clock had lost its 0.13 mm minimum width. REA v363 [replays the
failure](scope_rejected.json) by applying a 0.100 mm through-bore to
array-land gap and a 0.130 mm I²C clock floor. The signed bore gap was
−0.203 mm. Four clock segments measured 0.102 mm. The [earlier
trial rules](original_scope_rejected.json) had missed both problems.

The [accepted escape](scope_after.json) moves the clock via northwest
of D4. PI1 uses the space left by its old via. A 90° rotation and
0.271 mm move of rear R6 makes room without moving R19. The Bluetooth
clock also shifted, while U1.C4 still reaches R6.2. **UW1.44 still needs
its CTS branch.** The closest bore gap across 380 U1 and UD1 lands
is 0.100001 mm at UD1.C9, effectively at the design floor. There are no
partial contacts on [685 through vias](bore335_after.json). At 75 µm
radial displacement [the same 80 bores](drill_after.json) remain exposed
as [before](drill_before.json). This sensitivity is separate from a
supplier registration guarantee.

The [new PI1 path](signals_after.json) measures 35.726 mm from U1.D4
to the front face of DP40.12. It uses three vias plus header travel.
Clock length fell from [17.015 mm](signals_before.json) to 16.994 mm.
All [131 contact checks and 96 path limits](controls_after.json) pass.
The [PI1 geometry](geometry_after.json) includes 30.755 mm of traces,
of which 6.764 mm falls outside the projected ground or DDR supply on
the tested reference layers. Check returns before qualifying fast GPIO
or audio clocks. The [52 DDR signals](projection_after.json) have no new
projection losses. [DDR](ddr_after.json) still reports 78 findings.
[USB0 and USB1](usb_after.json) retain both orientations. USB2 skew
and branches and both controller links for USB3 remain open issues.

## Recovering the CPU supply

![Inner layer 4 copper and worst pin change against a common baseline](cpu.svg)

PI1 crosses In4. Widening the CPU pour west of the new slot recovers
more copper at the existing constriction. REA v362 compares each active
pin against the preceding board and the same d5329c26 reference at
90 and 45 µm mesh pitches, 85 °C copper and 20 µm plating. On the finer
mesh the [CPU](refined_cpu.json) worst change is −1.460 mV against the
parent and −0.836 mV cumulatively at 1 A. The [system rail](refined_sys.json)
is unchanged from the parent and +0.011 mV cumulatively at 1 A. The
[GPIO bank](refined_3v3.json) has a small regression of +0.081 mV at
100 mA, +0.346 mV cumulatively. Both meshes meet the 0.5 mV trial
budgets. Forward copper alone does not validate startup or temperature.

## Manufacturing

[All three JLCDFM runs](factory.json) completed 33 checks. The parent
had 616 dangers and 876 warnings, the rejected trial 615 and 885, and
the revision **614 and 880**. Against the parent, rows 5 and 11 each
lost a danger. Four warnings were added overall. The revised board
eliminates the extra via-in-pad and negative mask expansion warnings of
the rejected trial. [Row 4 locations](spacing.json) still match all 60
visible dangers within 0.025 mm. [Other samples](factory-details.json)
are incomplete. The viewer caps individual layers. There are two pad
spacing dangers. Factory DFM and assembly approval are outstanding.

The clean checkout of 0d9882e passed all 40 six-layer tests and
[package checks](package.json). All 15 machine files matched after date
normalization, as did the BOM and placements. Only R6 changed in the
CPL. All 69 BOM lines are unchanged. There are 50 front and 149 rear
placements. No cost or process change is assumed. There is no new quote.
The published package is unchanged.

The wider audit found that the prototype and production gates stop at
conflicting spacing classes for CD2. The legacy placement contract still
describes the older memory and antenna, and the clock measurement treats
two shunts as possible controllers. Reconcile the six-layer profiles,
check the actual memory pin delays and keep routing the remaining opens.
