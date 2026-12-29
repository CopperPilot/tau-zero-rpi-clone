"""Write JLC06101H-1080B, 1.0 mm, into the Board Setup of a board file. Copper, vias, zones and rules stay byte for byte.

    python tools/rescope/set_stackup.py IN.kicad_pcb OUT.kicad_pcb

Source: https://jlcpcb.com/impedance, six layers, thickness 1.0 mm, 1 oz / 0.5 oz, read 29 Dec 2026. It is JLC06161H-1080A with both cores
0.3 instead of 0.6 mm. Every prepreg, every foil and every Dk is the same. Works only on a board with one of the two builds in it.
"""
import re
import sys
from pathlib import Path

CORE = re.compile(r'(\(layer "dielectric [24]"\s+\(type "core"\)\s+\(thickness )(0\.6|0\.3)(\))')
GENERAL = re.compile(r"(\(general\s+\(thickness )([\d.]+)(\))")
PREPREG = re.compile(r'\(layer "dielectric ([135])"\s+\(type "prepreg"\)\s+\(thickness ([\d.]+)\)\s+\(material "(\w+)"\)\s+\(epsilon_r ([\d.]+)\)')
PLIES = [("1", "0.0764", "1080", "3.91"), ("3", "0.0918", "3313", "4.1"), ("5", "0.0764", "1080", "3.91")]


def thin(text):
    if PREPREG.findall(text) != PLIES or len(CORE.findall(text)) != 2 or len(GENERAL.findall(text)) != 1:
        raise SystemExit("not a JLC06161H-1080A or JLC06101H-1080B board: set its stackup in Board Setup first")
    return GENERAL.sub(r"\g<1>1.0\3", CORE.sub(r"\g<1>0.3\3", text))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    Path(sys.argv[2]).write_text(thin(Path(sys.argv[1]).read_text()))
