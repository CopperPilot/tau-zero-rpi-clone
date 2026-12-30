"""Write the schematic link of every footprint into a board, and nothing else.

python3 tools/rescope/relink_board.py NETLIST.xml BOARD.kicad_pcb [--check]

NETLIST.xml comes from `kicad-cli sch export netlist --format kicadxml`. The link is the footprint's path (sheet UUID and symbol
UUID), its sheet name and its sheet file: the fields that KiCad's "Update PCB from Schematic" sets. A part that moves to another
sheet keeps its symbol UUID but gets a new path. The file is edited as text, line by line: tracks, vias, zones, pads and all other
lines keep their bytes. Footprints that the schematic does not have (holes, fiducials) stay as they are.
--check writes nothing and returns 1 when a link is wrong.
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

LINK = ("path", "sheetname", "sheetfile")


def links(text):
    """{ref: ([paths, one per unit], sheet name, sheet file)}"""
    out = {}
    for c in ET.fromstring(text).iter("comp"):
        sheet = c.find("sheetpath")
        file = next(p.get("value") for p in c.iter("property") if p.get("name") == "Sheetfile")
        out[c.get("ref")] = ([sheet.get("tstamps") + u for u in c.findtext("tstamps").split()], sheet.get("names"), file)
    return out


def relink(board, want):
    """(new text, refs whose link changed). Raises when a part of the schematic is not on the board exactly once."""
    lines, out, seen, changed, k = board.splitlines(keepends=True), [], [], [], 0
    while k < len(lines):
        if not lines[k].startswith("\t(footprint "):
            out.append(lines[k])
            k += 1
            continue
        end = next(i for i in range(k, len(lines)) if lines[i].rstrip("\n") == "\t)")
        block, k = lines[k:end + 1], end + 1
        ref = re.search(r'^\t\t\(property "Reference" "([^"]*)"', "".join(block), re.M)[1]
        if ref not in want:
            out += block
            continue
        seen.append(ref)
        paths, name, file = want[ref]
        own = {m[1]: m[2] for x in block if (m := re.fullmatch(r'\t\t\((path|sheetname|sheetfile) "([^"]*)"\)\n', x))}
        new = dict(path=own["path"] if own.get("path") in paths else paths[0], sheetname=name, sheetfile=file)
        if own != new:
            changed.append(ref)
            block = [x for x in block if not re.match(r"\t\t\((path|sheetname|sheetfile) ", x)]
            last = max(i for i, x in enumerate(block) if x.startswith("\t\t(property "))
            at = next(i for i in range(last, len(block)) if block[i] == "\t\t)\n") + 1  # KiCad's own place: after the properties
            block[at:at] = [f'\t\t({key} "{new[key]}")\n' for key in LINK]
        out += block
    if sorted(seen) != sorted(want):
        raise ValueError(f"not on the board exactly once: {sorted(set(want) ^ set(seen) | {r for r in seen if seen.count(r) > 1})}")
    return "".join(out), changed


def main(netlist, board, *flags):
    if set(flags) - {"--check"}:
        raise SystemExit(__doc__)
    path = Path(board)
    text, changed = relink(path.read_text(), links(Path(netlist).read_text()))
    print(f"{len(changed)} links {'are wrong' if flags else 'written'}:", *changed)
    if not flags:
        path.write_text(text)
    return bool(flags and changed)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    sys.exit(main(*sys.argv[1:]))
