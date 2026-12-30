"""Does README name every condition that field.py calculates above a limit? python tools/rescope/heat_list.py MD5 MAP.txt LANDS.txt [README.md]

MAP.txt is what `field.py BOARD` prints, LANDS.txt what `field.py BOARD --lands REF,...` prints. Exit 1 on another board, missing rows, or a condition that
the table "What to do and what to avoid" in README does not name. The owner accepts a condition above a limit only when README lists it (BRIEF, 28 Dec, 3)."""
import re
import sys
from pathlib import Path

import field

ROOT = Path(__file__).resolve().parents[2]
TITLE = "**What to do and what to avoid"
PARTS = "U1", "UD1", "U2", "U3", "U8", "UW1"            # the columns of field.py
NAMES = {"U1": "SoC", "UD1": "memory", "U2": "power chip", "U3": "3.3 V converter", "U8": "5 V converter", "UW1": "radio", "C": "capacitors"}
CORES, MORE, FAST, SLOW = "Four busy cores", "Four busy cores with radio and HDMI", "Everything in use at 1008 MHz", "Everything in use, slowed down to 480 MHz"
SAID = {n: FAST if "1008 MHz" in n else SLOW if "480 MHz" in n else MORE if "HDMI" in n else CORES for n in field.scenes(0)}     # what README calls it
LANDS = CORES, MORE, MORE, SLOW, SLOW                   # the columns of --lands: slowed twice, held at 1008 MHz, SYS 0 and 1.5 W
X5R = 85


def over_map(text):
    """({(condition, air, part)} with the hot end at a limit or over it, {(condition, air)} found). The rows are rounded, so equal counts as over."""
    over, found = set(), set()
    for name, air, rest in re.findall(r"^\| ([^|]+) \| \d+\.\d\d W \| (25|40) C \|(.*)$", text, re.M):
        cells = rest.split("|")[:len(PARTS)]
        hot = [re.search(r"\(\d+ to (\d+)\)", c) for c in cells]
        if name in SAID and all(hot) and len(hot) == len(PARTS):
            found.add((name, int(air)))
            over |= {(SAID[name], int(air), NAMES[p]) for p, h in zip(PARTS, hot) if int(h[1]) >= field.LIMIT[p]}
    return over, found


def over_lands(text):
    """The same for the rows of --lands, and how many parts it has."""
    over, parts = set(), 0
    for line in re.findall(r"^\| C[A-Z]?\d+ \|(.*)\|$", text, re.M):
        cells = [re.findall(r"\((-?\d+)\)", c) for c in line.split("|")]
        if len(cells) != 1 + len(LANDS) or any(len(c) != 2 for i, c in enumerate(cells) if i != 2):
            continue
        parts += 1
        for name, hot in zip(LANDS, cells[:2] + cells[3:]):       # the third says by how much it is over
            over |= {(name, air, NAMES["C"]) for air, h in zip((25, 40), hot) if int(h) >= X5R}
    return over, parts


def named(readme):
    """{(condition, air, part)} of the table in README."""
    if TITLE not in readme:
        return set()
    out = set()
    for line in readme[readme.index(TITLE):].split("\n\n")[1].splitlines()[2:]:
        name, air, parts = (c.strip().replace("*", "") for c in line.split("|")[1:4])
        out |= {(name, int(a), p) for a in re.findall(r"\d+", air) for p in NAMES.values() if re.search(rf"(^|, ){re.escape(p)}\b", parts)}
    return out


def problems(readme, table, lands, md5=None):
    (over, found), (warm, parts) = over_map(table), over_lands(lands)
    out = [f"not calculated on the board {md5}: {what}" for what, text in (("map", table), ("lands", lands)) if md5 and f"md5 {md5}" not in text]
    out += [f"no row: {n}, {a} C air" for n in SAID for a in (25, 40) if (n, a) not in found]
    out += [] if parts else ["no capacitor in the rows of --lands"]
    return out + [f"README does not name: {n}, {a} C air: {p}" for n, a, p in sorted((over | warm) - named(readme))]


def main(md5, table, lands, readme=ROOT / "README.md"):
    said = problems(*(Path(p).read_text() for p in (readme, table, lands)), md5)
    print("\n".join("FAIL " + s for s in said) or "PASS README names every condition above a limit. Named is not solved.")
    return bool(said)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
