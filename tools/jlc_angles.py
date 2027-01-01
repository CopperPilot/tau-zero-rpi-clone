"""The one place with the rule for JLCPCB's placement angles. tools/review_package.py writes the CPL with it, tools/jlc_preview.py checks it.

JLCPCB publishes no rule for the bottom. This one was read from its assembly preview of 29 Dec 2026, for one board each of layouts M and D:
pin 1 of the marked parts lay on its land. docs/STATE.md, 29 Dec, names the pictures.
The pictures do not show pin 1 of DP40, HDMI1, ED20-27 and TF1. For these, TF1 as C114218, our pads were laid on the footprint in JLCPCB's own part library:
the rule fits, and no other angle does. Table: docs/fab/jlc-orientation.md.

K is the angle of the pipeline's export: KiCad's, or the one that lays the supplier's pads of rea/tau-zero-rpi-clone.jlc-pads.json on ours.
"""

# LCSC code: the angle by which JLCPCB's drawing of the part lies turned against our footprint, seen from the part's own face.
# Seen on the bottom only. By geometry the top would be K - 90, but no picture shows it, so the top is refused
BOTTOM_TURN = {"C2870458": 90}
# New codes of h15g, refused until somebody has seen them in JLCPCB's preview. Then the code leaves this table, and the angle gets an entry above if it needs one
NOT_SEEN = {"C1973332": "ED11, ED12, ED28, ED29", "C436349": "ED30"}
# Half a turn is the same from both faces, so these have an angle on the top too.
# C50311081 (ANT1): JLCPCB's library footprint has feed 1 and 4 where ours has GND 3 and 2. Read 30 Dec 2026 and seen the
# same day in the preview of layout D on the top: at K 270 the CPL angle 90 puts pin 1 on our pad 1. The bottom is by geometry
# C600583 (CP26, polymer tantalum): JLCPCB's library footprint has pad 1 and the stripe on the right, ours has pad 1 (+) on the left, as
# C696794 before it had. The old angle would reverse the part on +5V. By geometry, 30 Dec 2026: look at the stripe in the preview
HALF_TURN = {"C50311081", "C600583"}


def cpl_angle(k, face, code):
    """The angle for the CPL. ValueError where the preview gives no evidence."""
    if not code:
        raise ValueError("no LCSC code, so the angle for JLCPCB is unknown")
    if code in HALF_TURN:
        k += 180
    if code in NOT_SEEN:
        raise ValueError(f"{code} ({NOT_SEEN[code]}): its angle was not seen in JLCPCB's preview. Look, then take the code out of NOT_SEEN in jlc_angles.py")
    if face == "Bottom":
        return (180 - k - BOTTOM_TURN.get(code, 0)) % 360
    if face != "Top":
        raise ValueError(f"unknown face {face!r}")
    if code in BOTTOM_TURN:
        raise ValueError(f"{code} is on the top, but its angle is known for the bottom only. Look at the preview, then add the top angle to jlc_angles.py")
    return k % 360


def drawing_angle(angle, face):
    """Back from the CPL: the angle, in KiCad's sense, at which JLCPCB lays its own drawing of the part."""
    return ((180 - angle) if face == "Bottom" else angle) % 360
