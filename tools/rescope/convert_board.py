"""Convert the archived 10-layer HDI board into the 6-layer DDR3L starting board.

- removes every track, via and zone (nothing from the HDI routing is reusable on 6 layers);
- sets six copper layers and writes the JLC06161H-3313 stack-up exactly;
- replaces the memory-sheet footprints and syncs every pad net from the schematic netlist;
- keeps the outline, mounting holes and the placement of every other part.

Run with the system python3 (KiCad pcbnew module) from the repository root:
    python3 tools/rescope/convert_board.py /tmp/tau-net2.xml
"""
from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew

PCB = Path("hardware/tau-zero-rpi-clone.kicad_pcb")
LIBS = {"lcsc": Path("hardware/lcsc.pretty")}

# JLC06161H-3313 (jlcpcb.com/impedance, read 19 Dec 2026): 1 oz outer, 0.5 oz inner, cores without copper.
STACK = [
    ("F.Cu", "copper", 0.035), ("dielectric 1", "prepreg", 0.0994, "3313", 4.1),
    ("In1.Cu", "copper", 0.0152), ("dielectric 2", "core", 0.55, "FR4", 4.6),
    ("In2.Cu", "copper", 0.0152), ("dielectric 3", "prepreg", 0.1088, "2116", 4.16),
    ("In3.Cu", "copper", 0.0152), ("dielectric 4", "core", 0.55, "FR4", 4.6),
    ("In4.Cu", "copper", 0.0152), ("dielectric 5", "prepreg", 0.0994, "3313", 4.1),
    ("B.Cu", "copper", 0.035),
]
LAYER_ROLE = {"F.Cu": "signal", "In1.Cu": "power", "In2.Cu": "signal", "In3.Cu": "power", "In4.Cu": "power",
              "B.Cu": "signal"}


def netlist(path):
    t = ET.parse(path).getroot()
    comps = {}
    for c in t.iter("comp"):
        fields = {f.get("name"): (f.text or "") for f in c.iter("field")}
        comps[c.get("ref")] = (c.findtext("value") or "", c.findtext("footprint") or "", fields)
    pads = {}
    for n in t.iter("net"):
        for nd in n.iter("node"):
            pads[(nd.get("ref"), nd.get("pin"))] = n.get("name")
    return comps, pads


def stackup_text() -> str:
    parts = ['(layer "F.SilkS" (type "Top Silk Screen"))', '(layer "F.Paste" (type "Top Solder Paste"))',
             '(layer "F.Mask" (type "Top Solder Mask") (thickness 0.01))']
    for row in STACK:
        if row[1] == "copper":
            parts.append(f'(layer "{row[0]}" (type "copper") (thickness {row[2]}))')
        else:
            parts.append(f'(layer "{row[0]}" (type "{row[1]}") (thickness {row[2]}) (material "{row[3]}") '
                         f'(epsilon_r {row[4]}) (loss_tangent 0.02))')
    parts += ['(layer "B.Mask" (type "Bottom Solder Mask") (thickness 0.01))',
              '(layer "B.Paste" (type "Bottom Solder Paste"))', '(layer "B.SilkS" (type "Bottom Silk Screen"))']
    return "(stackup " + " ".join(parts) + ' (copper_finish "ENIG") (dielectric_constraints yes))'


def main(net_xml: str) -> None:
    comps, pads = netlist(net_xml)
    b = pcbnew.LoadBoard(str(PCB))
    for t in list(b.GetTracks()):
        b.Remove(t)
    for z in list(b.Zones()):
        b.Remove(z)
    b.SetCopperLayerCount(6)

    # footprints: remove what the schematic no longer has or whose footprint changed; add the new ones
    on_board = {f.GetReference(): f for f in b.GetFootprints()}
    anchor = on_board["UD1"].GetPosition() if "UD1" in on_board else pcbnew.VECTOR2I(0, 0)
    removed, added = [], []
    for ref, f in list(on_board.items()):
        want = comps.get(ref)
        board_only = bool(f.GetAttributes() & pcbnew.FP_BOARD_ONLY) or "MountingHole" in str(f.GetFPID().GetLibItemName())
        if want is None and board_only:
            continue
        if want is None or want[1] != str(f.GetFPID().GetUniStringLibId()):
            b.Remove(f)
            removed.append(ref)
            del on_board[ref]
    x0, y0 = pcbnew.ToMM(anchor.x), pcbnew.ToMM(anchor.y)
    k = 0
    for ref, (value, fpid, fields) in sorted(comps.items()):
        if ref in on_board or not fpid:
            continue
        lib, name = fpid.split(":", 1)
        fp = pcbnew.FootprintLoad(str(LIBS[lib]), name)
        assert fp, fpid
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        fp.SetReference(ref)
        fp.SetValue(value)
        for key in ("LCSC", "MPN", "Manufacturer", "Alternate"):
            if fields.get(key):
                fp.SetField(key, fields[key])
        if ref == "UD1":
            fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x0), pcbnew.FromMM(y0)))
            fp.SetOrientationDegrees(90)
        else:  # parked in a row under the board until placement
            fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(120 + 2.0 * k), pcbnew.FromMM(128)))
            k += 1
        b.Add(fp)
        on_board[ref] = fp
        added.append(ref)

    # nets
    names = sorted(set(pads.values()))
    nets = {}
    for n in names:
        ni = b.FindNet(n)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(b, n)
            b.Add(ni)
        nets[n] = ni
    missing = []
    for ref, f in on_board.items():
        for p in f.Pads():
            num = p.GetNumber()
            if not num:
                continue
            n = pads.get((ref, num))
            if n is None:
                if p.GetNetname():
                    p.SetNetCode(0)
                continue
            p.SetNet(nets[n])
    for ref in comps:
        if ref not in on_board and comps[ref][1]:
            missing.append(ref)
    pcbnew.SaveBoard(str(PCB), b)

    # stack-up and layer roles by text (pcbnew's stack-up API does not take materials from Python reliably)
    s = PCB.read_text()
    i = s.index("(stackup")
    depth, j = 0, i
    for j in range(i, len(s)):
        if s[j] == "(":
            depth += 1
        elif s[j] == ")":
            depth -= 1
            if depth == 0:
                break
    s = s[:i] + stackup_text() + s[j + 1:]
    for name, role in LAYER_ROLE.items():
        s = re.sub(r'\((\d+) "%s" (signal|power|mixed|jumper)' % re.escape(name), r'(\1 "%s" %s' % (name, role), s, 1)
    PCB.write_text(s)
    print("removed", removed)
    print("added", added)
    print("not placed (no footprint)", missing)
    print("nets", len(names))


if __name__ == "__main__":
    main(sys.argv[1])
