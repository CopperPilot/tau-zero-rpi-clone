"""The one place with the rule for JLCPCB's placement angles. tools/review_package.py writes the CPL with it, tools/jlc_preview.py checks it.

JLCPCB publishes no rule for the bottom. This one was read from its assembly preview of 29 Dec 2026, for one board each of layouts M and D:
pin 1 of the marked parts lay on its land. docs/STATE.md, 29 Dec, names the pictures and the parts whose pin 1 the pictures do not show.

K is the angle of the pipeline's export: KiCad's, or the one that lays the supplier's pads of rea/tau-zero-rpi-clone.jlc-pads.json on ours.
"""

# LCSC code: the angle by which JLCPCB's drawing of the part lies turned against our footprint, seen from the part's own face.
# Seen on the bottom only. By geometry the top would be K - 90, but no picture shows it, so the top is refused
BOTTOM_TURN = {"C2870458": 90}


def cpl_angle(k, face, code):
    """The angle for the CPL. ValueError where the preview gives no evidence."""
    if not code:
        raise ValueError("no LCSC code, so the angle for JLCPCB is unknown")
    if face == "Bottom":
        return (180 - k - BOTTOM_TURN.get(code, 0)) % 360
    if face != "Top":
        raise ValueError(f"unknown face {face!r}")
    if code in BOTTOM_TURN:
        raise ValueError(f"{code} is on the top, but its angle was seen in JLCPCB's preview on the bottom only. Look at the preview, then add the top angle to jlc_angles.py")
    return k % 360


def drawing_angle(angle, face):
    """Back from the CPL: the angle, in KiCad's sense, at which JLCPCB lays its own drawing of the part."""
    return ((180 - angle) if face == "Bottom" else angle) % 360
