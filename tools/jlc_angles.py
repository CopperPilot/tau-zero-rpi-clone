"""The one place with the rule for JLCPCB's placement angles. tools/review_package.py writes the CPL with it, tools/jlc_preview.py checks it.

JLCPCB publishes no rule for the bottom. This one was read from its assembly preview of 29 Dec 2026, for one board each of layouts M and D:
pin 1 of the marked parts lay on its land. docs/STATE.md, 29 Dec, names the pictures.
The pictures do not show pin 1 of DP40, HDMI1, ED20-27 and TF1. For these, TF1 as C114218, our pads were laid on the footprint in JLCPCB's own part library:
the rule fits, and no other angle does. Table: docs/fab/jlc-orientation.md.

K is the angle of the pipeline's export: KiCad's, or the one that lays the supplier's pads of rea/tau-zero-rpi-clone.jlc-pads.json on ours.
"""
from dataclasses import dataclass
from pathlib import Path
import re

BRIEF = Path(__file__).resolve().parents[1] / "docs/BRIEF.md"
# LCSC code: the angle by which JLCPCB's drawing of the part lies turned against our footprint, seen from the part's own face.
# Seen on the bottom only. By geometry the top would be K - 90, but no picture shows it, so the top is refused
BOTTOM_TURN = {"C2870458": 90}
# Half a turn is the same from both faces, so these have an angle on the top too.
# C50311081 (ANT1): JLCPCB's library footprint has feed 1 and 4 where ours has GND 3 and 2. Read 30 Dec 2026 and seen the
# same day in the preview of layout D on the top: at K 270 the CPL angle 90 puts pin 1 on our pad 1. The bottom is by geometry
# C600583 (CP26, polymer tantalum): JLCPCB's library footprint has pad 1 and the stripe on the right, ours has pad 1 (+) on the left, as
# C696794 before it had. The old angle would reverse the part on +5V. By geometry, 30 Dec 2026, and the stripe seen in the preview
HALF_TURN = {"C50311081", "C600583"}


# Every code on the BOM stands in SEEN or SYMMETRIC, with how its angle was proven, or in OWNER. Any other code is refused, a new one too.
# LCSC code: (how, date, what). Seen in JLCPCB's assembly preview. "mark": its pin 1 or polarity mark on our pin 1. "one way": no single mark, but
# the body lies on its lands and fits one way only. "equal ends": the body lies on its lands, and half a turn changes nothing by the maker's sheet.
# 1 Jan 2027 is h15f: docs/fab/preview-h15f-trial.md names each part. tools/test_jlc_preview_6l.py compares this list with it
SEEN = {code: (how, date, what) for how, date, what, codes in (
    ("mark", "1 Jan 2027", "h15f", "C600583 C2798300 C22624 C5365290 C190862 C2845237 C1987384 C2870458 C3230039 C5187495 C2836598 C907837 C5210655 C136078 C15127 "
     "C113315 C5365289 C2940213 C5362158 C3662799 C130719 C130723"),
    ("mark", "1 Jan 2027", "ANT1 on the top, second upload of h15f. Before, on 30 Dec, on layout D: docs/fab/jlc-orientation.md", "C50311081"),
    ("one way", "1 Jan 2027", "h15f, opening outward, contacts on their lands", "C2682170 C165948"),
    ("equal ends", "1 Jan 2027", "h15f. Bidirectional clamp, drawn so between pins 1 and 2: TechPublic TPESD0P2RF-02LS p1", "C970028"),
    ("equal ends", "1 Jan 2027", "h15f. '1-Line Bi-directional TVS Diode': TECH PUBLIC AZ5825-01F p1", "C2905641"),
    ("equal ends", "1 Jan 2027", "h15f. Plain 2x20 pin header, no pin is numbered: BOOMELE C50980 sheet", "C50980")) for code in codes.split()}
MLCC = "multilayer ceramic, two equal terminations: "
# LCSC codes of two-pad parts that may be turned by 180 degrees, with the maker's sheet that shows it. Links: docs/fab/parts-audit.md. Read on
# 28 Dec 2026. A code that is not here counts as polarised, so a new or changed part is listed until somebody has read its sheet.
SYMMETRIC = {code: source for codes, source in (
    ("C106224 C106225 C138135 C138163 C138165 C142018 C155737 C155745 C273283 C274341 C274346 C295780 C295785 C295718 C295786 C295794 C295802 "
     "C327390 C327392 C57784 C77623 C851667", "thick film resistor: YAGEO RC_L series V.12, marking and construction"),
    ("C852211 C852795 C852949", "thin film resistor: YAGEO RT series V.16, marking and construction"),
    ("C100162", "thick film resistor: LIZ, Approval Specification for Thick Film Chip Resistors Type CR"),
    ("C15525", MLCC + "Samsung CL05A106MQ5NUNC reference sheet p1"), ("C315248", MLCC + "Samsung CL05A106MP5NUNC reference sheet p1"),
    ("C96446", MLCC + "Samsung CL10A106MA8NRNC reference sheet p1"), ("C59461 C86295 C170153 C307331 C368809", MLCC + "Samsung MLCC catalogue Nov 2015, CL series"),
    ("C6204143", MLCC + "Murata GRM035R61C225ME01 sheet"), ("C5140319", MLCC + "Murata product page of GRM035C80J225ME01"), ("C335103", MLCC + "Murata GRM035R60J475ME15 sheet"), ("C140782", MLCC + "Murata GRM188R60J476ME15-01A sheet p2"), ("C2981729", MLCC + "Murata product page of GRT033C81A105ME13"), ("C161457", MLCC + "Murata product page of GRM033C80J224ME90"), ("C2169138", MLCC + "Taiyo Yuden product page of MSASL063BC6474KFNB33"),
    ("C85901 C85923", MLCC + "Murata chip MLCC catalogue 2018, GRM series"), ("C62164 C285110", MLCC + "FH General Series MLCC specification"),
    ("C272854", MLCC + "YAGEO X7R series V.26, fig. 1"), ("C190183", MLCC + "YAGEO X5R series V.30, fig. 1"), ("C541189 C541209", MLCC + "YAGEO NP0 series V.21, fig. 1"),
    ("C24383011", "inductor without a start mark: Abracon AOTA-B252010S sheet, 'No Marking'"),
    ("C668312", "inductor without a start mark: Murata J(E)TE243A-0006B-01 p1, 'No Marking'"),
    ("C5122469", "inductor without a start mark: Cybermax CMLO252010T sheet p1, drawing and picture"),
    ("C2849424", "inductor without a start mark: DMBJ PNLS specification A2 p3, fig. 1 (larger sizes in fig. 2 have one)"),
    ("C1329438", "coil without a start mark, both ends drawn alike, blue sides: Murata JELF243C-0021H-01 p5"),
    ("C2443373", "bidirectional clamp with two cathodes: Nexperia PESD24VF1BL, 14 Feb 2014, p2"),
    ("C461221", "bidirectional clamp with two cathodes: Nexperia PESD5V0R1BSF, 7 May 2015, p2"),
    ("C231329", "push button, one contact between two equal terminals: Omron B3U sheet A162-CN1-04, drawing of B3U-1000P")) for code in codes.split()}
# Codes of the board that are refused until somebody has seen them in JLCPCB's preview, and why. Then they move to SEEN, with a turn above if they need one.
# This list is stronger than SYMMETRIC: equal ends say nothing about a quarter turn
NOT_SEEN = {"C461221": "ED11, ED12, ED28, ED29: new on h15g", "C436349": "ED30: new on h15g"}


@dataclass(frozen=True)
class Accepted:
    """An angle that nobody has seen, accepted by the owner for one part. It holds while his words stand in docs/BRIEF.md under that heading."""
    ref: str
    face: str
    angle: float   # in the CPL
    date: str
    section: str
    words: str


# Accepted by the owner, not proven. Letter 3, question 6 (docs/fab/OWNER-LETTER-3.md), told him that the rotation is inferred: JLCPCB draws no body for
# this code. Neither the letter nor his answer names the angle: 90 is ours, from docs/fab/jlc-orientation.md. The preview row stays red, R9.01 is his check
OWNER = {"C49260564": Accepted("TF1", "Top", 90, "1 Jan 2027", "Owner decisions, 1 Jan",
                               "Question 6, microSD socket C49260564: accepted. I will order with \"Confirm Parts Placement: Yes\" and \"Do not confirm automatically\", "
                               "and check the socket in JLCPCB's picture before production.")}


def turned(k, face, code):
    """The rule alone. It does not ask whether anybody has proven it for this code: cpl_angle does."""
    if code in HALF_TURN:
        k += 180
    if face == "Bottom":
        return (180 - k - BOTTOM_TURN.get(code, 0)) % 360
    if face != "Top":
        raise ValueError(f"unknown face {face!r}")
    if code in BOTTOM_TURN:
        raise ValueError(f"{code} is on the top, but its angle is known for the bottom only. Look at the preview, then add the top angle to jlc_angles.py")
    return k % 360


def decided(accepted):
    """Do the owner's words stand in the brief, under their heading?"""
    if not BRIEF.is_file():
        return False
    parts = re.split(r"^## (.*)$", BRIEF.read_text(), flags=re.M)
    return any(head.strip() == accepted.section and accepted.words in body for head, body in zip(parts[1::2], parts[2::2]))


def cpl_angle(k, face, code, ref=None):
    """The angle for the CPL. ValueError for every code whose angle is neither proven nor accepted by the owner for this very part."""
    if not code:
        raise ValueError("no LCSC code, so the angle for JLCPCB is unknown")
    if code in OWNER:
        own = OWNER[code]
        if (ref, face, turned(k, face, code)) != (own.ref, own.face, own.angle):
            raise ValueError(f"{code}: its angle is not proven. The owner accepted it for {own.ref} on the {own.face.lower()} at {own.angle} degrees only, not for {ref} on the {face.lower()} at {turned(k, face, code):g}")
        if not decided(own):
            raise ValueError(f"{code}: its angle is not proven, and docs/BRIEF.md does not hold the owner's words of {own.date} that accept it")
        return own.angle
    if code in NOT_SEEN or code not in SEEN and code not in SYMMETRIC:
        raise ValueError(f"{code} ({NOT_SEEN.get(code, 'in no list')}): its angle is not proven. Look at it in JLCPCB's preview and enter it in SEEN of jlc_angles.py, "
                         "or read in the maker's sheet that its two ends are equal and enter it in SYMMETRIC")
    return turned(k, face, code)


def drawing_angle(angle, face):
    """Back from the CPL: the angle, in KiCad's sense, at which JLCPCB lays its own drawing of the part."""
    return ((180 - angle) if face == "Bottom" else angle) % 360
