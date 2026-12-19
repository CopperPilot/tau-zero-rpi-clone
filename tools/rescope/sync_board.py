"""Update the PCB from the schematic netlist without touching copper (like KiCad's Update PCB from Schematic).

python3 tools/rescope/sync_board.py /tmp/net.xml

- adds footprints that are new in the schematic (parked below the board), removes ones the schematic dropped
  (board-only footprints such as mounting holes stay), replaces footprints whose library id changed;
- renames nets in place when every pad of an old net moves to the same new net (tracks and vias follow);
- otherwise reassigns pad nets;
- copies Value, LCSC, MPN, Manufacturer, Datasheet, Alternate from the schematic.
"""
import collections
import sys
import xml.etree.ElementTree as ET

import pcbnew

PCB = "hardware/tau-zero-rpi-clone.kicad_pcb"
LIBS = {"lcsc": "hardware/lcsc.pretty"}
FIELDS = ("LCSC", "MPN", "Manufacturer", "Alternate")


def esc(name: str) -> str:
    """The XML netlist leaves '/' unescaped inside unconnected-(REF-PIN-PadN) names; the board stores {slash}."""
    if name.startswith("unconnected-("):
        return name.replace("/", "{slash}")
    return name


def netlist(path):
    t = ET.parse(path).getroot()
    comps = {}
    for c in t.iter("comp"):
        f = {x.get("name"): (x.text or "") for x in c.iter("field")}
        comps[c.get("ref")] = (c.findtext("value") or "", c.findtext("footprint") or "", c.findtext("datasheet") or "", f)
    pads = {}
    for n in t.iter("net"):
        for nd in n.iter("node"):
            pads[(nd.get("ref"), nd.get("pin"))] = esc(n.get("name"))
    return comps, pads


def main(net_xml):
    comps, pads = netlist(net_xml)
    b = pcbnew.LoadBoard(PCB)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    removed, added, replaced = [], [], []
    for ref, f in list(fps.items()):
        want = comps.get(ref)
        board_only = bool(f.GetAttributes() & pcbnew.FP_BOARD_ONLY) or "MountingHole" in str(f.GetFPID().GetLibItemName())
        if want is None:
            if not board_only:
                b.Remove(f)
                del fps[ref]
                removed.append(ref)
            continue
        if want[1] and want[1] != str(f.GetFPID().GetUniStringLibId()):
            lib, name = want[1].split(":", 1)
            new = pcbnew.FootprintLoad(LIBS[lib], name)
            new.SetFPID(pcbnew.LIB_ID(lib, name))
            new.SetPosition(f.GetPosition())
            new.SetOrientation(f.GetOrientation())
            if f.IsFlipped():
                new.Flip(new.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
            new.SetReference(ref)
            b.Remove(f)
            b.Add(new)
            fps[ref] = new
            replaced.append(ref)
    k = 0
    for ref, (value, fpid, ds, fields) in sorted(comps.items()):
        if ref in fps or not fpid:
            continue
        lib, name = fpid.split(":", 1)
        f = pcbnew.FootprintLoad(LIBS[lib], name)
        f.SetFPID(pcbnew.LIB_ID(lib, name))
        f.SetReference(ref)
        f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(120 + 2.0 * k), pcbnew.FromMM(128)))
        k += 1
        b.Add(f)
        fps[ref] = f
        added.append(ref)
    # values and fields
    for ref, f in fps.items():
        if ref not in comps:
            continue
        value, fpid, ds, fields = comps[ref]
        f.SetValue(value)
        f.SetField("Datasheet", ds)
        for key in FIELDS:
            if fields.get(key):
                f.SetField(key, fields[key])
    # nets: in-place renames first
    moves = collections.defaultdict(set)
    for ref, f in fps.items():
        for p in f.Pads():
            want = pads.get((ref, p.GetNumber()))
            if want is not None and p.GetNetname() and p.GetNetname() != want:
                moves[p.GetNetname()].add(want)
    existing = {str(n) for n in b.GetNetsByName().keys()}
    renamed = 0
    for old, news in moves.items():
        if len(news) == 1:
            new = next(iter(news))
            if new not in existing:
                ni = b.FindNet(old)
                ni.SetNetname(new)
                renamed += 1
    b.BuildListOfNets() if hasattr(b, "BuildListOfNets") else None
    nets = {}
    for n in set(pads.values()):
        ni = b.FindNet(n)
        if ni is None:
            ni = pcbnew.NETINFO_ITEM(b, n)
            b.Add(ni)
        nets[n] = ni
    reassigned = 0
    for ref, f in fps.items():
        for p in f.Pads():
            num = p.GetNumber()
            if not num:
                continue
            want = pads.get((ref, num))
            if want is None:
                if p.GetNetname():
                    p.SetNetCode(0)
                continue
            if p.GetNetname() != want:
                p.SetNet(nets[want])
                reassigned += 1
    pcbnew.SaveBoard(PCB, b)
    print(f"removed {removed} added {added} replaced {replaced} renamed nets {renamed} reassigned pads {reassigned}")


if __name__ == "__main__":
    main(sys.argv[1])
