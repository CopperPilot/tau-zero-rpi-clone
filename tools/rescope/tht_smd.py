"""SMD parts nearer than 2.03 mm to a plated land of another part, against rea/tht-smd-6l.json.  python tools/rescope/tht_smd.py [--write | --exact] [BOARD]

2.03 mm is the step of JLCPCB's automatic screen (JLCDFM, "tht to smd"), no published limit of the process. So each part under it is named with
its side, the joint and the distance, and each joint with its process. Exit 1 when a part is not named or is nearer than recorded.
--exact, for a release: a pair that is farther than recorded, or gone, fails too.
--write puts the distances of this board into the record and lists what is new or nearer; the joints are described by hand."""
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "rea/tht-smd-6l.json"
BOARD = ROOT / "hardware/tau-zero-rpi-clone.kicad_pcb"


def measured(rows):
    """{"R6 B.Cu": {"DP40.37": mm}} of the rows of the gate under the threshold, rounded down to 0.001 mm."""
    found = {}
    for r in rows:
        if r["band"] == "below_min":
            near = found.setdefault(f"{r['smd'].rsplit('.', 1)[0]} {r['side']}", {})
            near[r["tht"]] = min(near.get(r["tht"], math.inf), math.floor(r["gap_mm"] * 1000 + 1e-6) / 1000)
    return found


def undescribed(found, joints):
    refs = {hole.rsplit(".", 1)[0] for near in found.values() for hole in near}
    return [f"{ref}: joint and process are not described" for ref in sorted(refs)
            if not all(str(joints.get(ref, {}).get(k, "")).strip() for k in ("joint", "process"))]


def compare(found, record, under):
    """([what fails], [recorded nearer than it is now, or no longer near])"""
    bad = undescribed(found, record["joints"])
    if record["under_mm"] != under:
        bad.append(f"the record is for parts under {record['under_mm']} mm, the check looks under {under} mm")
    for part, near in sorted(found.items()):
        for hole, mm in sorted(near.items(), key=lambda x: x[1]):
            old = record["parts"].get(part, {}).get(hole)
            if old is None:
                bad.append(f"{part} beside {hole}: {mm} mm, not in the record")
            elif mm < old:
                bad.append(f"{part} beside {hole}: {mm} mm, recorded {old}")
    gone = [f"{part} beside {hole}" for part, near in sorted(record["parts"].items()) for hole, mm in near.items()
            if found.get(part, {}).get(hole, math.inf) > mm]
    return bad, gone


def read(pcb):
    from rea_hardware import routing
    from rea_hardware.gates import load_fab_profile
    from rea_hardware.gates.fabrication import tht_smd_inventory

    under = float(load_fab_profile("jlcpcb", ROOT)["pcb"]["tht_to_smd_mm"])
    return measured(tht_smd_inventory(routing.load(pcb), under, under)["rows"]), under


def main(argv):
    write = "--write" in argv
    pcb = Path(next((a for a in argv if not a.startswith("--")), BOARD))
    found, under = read(pcb)
    record = json.loads(RECORD.read_text())
    bad, gone = compare(found, record, under)
    print(f"{len(found)} parts and sides under {under} mm from a plated land of another part, record {len(record['parts'])}")
    for line in bad:
        print("  " + line)
    if gone:
        print(f"  farther than recorded, write the record again: {', '.join(gone)}")
    if write:
        lost = undescribed(found, record["joints"])
        if lost:
            print("FAIL, nothing written")
            return 1
        record |= {"under_mm": under, "parts": {p: dict(sorted(found[p].items(), key=lambda x: (x[1], x[0]))) for p in sorted(found)}}
        head = json.dumps({k: v for k, v in record.items() if k != "parts"}, indent=1, ensure_ascii=False)[:-2]
        rows = ",\n".join(f"  {json.dumps(p)}: {json.dumps(n)}" for p, n in record["parts"].items())
        RECORD.write_text(f'{head},\n "parts": {{\n{rows}\n }}\n}}\n')
        print(f"written: {RECORD}")
        return 0
    failed = bool(bad or "--exact" in argv and gone)
    print("FAIL" if failed else "PASS")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
