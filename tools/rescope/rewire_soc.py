"""Rewire the H616 DRAM balls on the SoC sheet for DDR3 x16 and swap the memory sheet.

Run from the repository root after gen_ddr3_sheet.py. Needs PYTHONPATH with rea_hardware/src.
"""
from __future__ import annotations

import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ddr3_map as M  # noqa: E402
from rea_hardware import schematic as S  # noqa: E402

HW = Path("hardware")
SOC = HW / "soc_core_clock_flash.kicad_sch"
RAIL_OLD, RAIL = "+1V1_VCC_DRAM", "+1V35_VCC_DRAM"
NS = uuid.UUID("0c1d2e3f-4a5b-4c6d-8e7f-90a1b2c3d4e5")


def uid(*k):
    return str(uuid.uuid5(NS, "/".join(map(str, k))))


def block(s, start):
    d = 0
    for k in range(start, len(s)):
        if s[k] == "(":
            d += 1
        elif s[k] == ")":
            d -= 1
            if d == 0:
                return start, k + 1
    raise ValueError


def fmt(v):
    return ("%.4f" % v).rstrip("0").rstrip(".")


def find_at(text, kind, xy, name=None):
    """Span of the first `(kind ...` block whose own (at x y ...) is xy (and first string is name)."""
    pat = re.compile(r"\(" + kind + r" ")
    for m in pat.finditer(text):
        a, b = block(text, m.start())
        blk = text[a:b]
        at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", blk)
        if not at or (round(float(at.group(1)), 3), round(float(at.group(2)), 3)) != xy:
            continue
        if name is not None and not blk.startswith(f'({kind} "{name}"'):
            continue
        return a, b
    return None


def find_wire(text, p, q):
    for m in re.finditer(r"\(wire \(pts \(xy ([-\d.]+) ([-\d.]+)\) \(xy ([-\d.]+) ([-\d.]+)\)\)", text):
        a = (round(float(m.group(1)), 3), round(float(m.group(2)), 3))
        b = (round(float(m.group(3)), 3), round(float(m.group(4)), 3))
        if {a, b} == {p, q}:
            return block(text, m.start())
    return None


def main():
    sheet, _ = S.load_sheet(SOC)
    text = SOC.read_text()
    labels = {}
    for name, xy in sheet.labels:
        labels.setdefault(xy, []).append(name)
    nc = set(sheet.no_connects)
    adj = {}
    for a, b in sheet.wires:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    u1 = [p for p in sheet.parts if p.ref == "U1"]
    cuts, adds = [], []
    done = set()
    for part in u1:
        cx = (part.box[0] + part.box[2]) / 2
        for pin in part.pins:
            ball = pin.number
            if ball not in M.SOC and ball not in M.SOC_UNUSED:
                continue
            done.add(ball)
            xy = pin.xy
            want = M.SOC.get(ball)
            if xy in adj:  # wired to a label through a stub
                (far,) = adj[xy]
                (old,) = labels[far]
                lab = find_at(text, "global_label", far, old)
                assert lab, (ball, old)
                if want:
                    cuts.append((lab, None, ("rename", old, want)))
                else:
                    cuts.append((lab, "", None))
                    cuts.append((find_wire(text, xy, far), "", None))
                    adds.append(f'(no_connect (at {fmt(xy[0])} {fmt(xy[1])}) (uuid "{uid("nc", ball)}"))')
            elif xy in nc:
                if want:
                    span = find_at(text, "no_connect", xy)
                    assert span, ball
                    cuts.append((span, "", None))
                    left = xy[0] < cx
                    sx = round(xy[0] + (-2.54 if left else 2.54), 3)
                    adds.append(f'(wire (pts (xy {fmt(xy[0])} {fmt(xy[1])}) (xy {fmt(sx)} {fmt(xy[1])})) '
                                f'(stroke (width 0) (type default)) (uuid "{uid("w", ball)}"))')
                    ang, just = (180, "right") if left else (0, "left")
                    adds.append(f'(global_label "{want}" (shape bidirectional) (at {fmt(sx)} {fmt(xy[1])} {ang}) '
                                f'(fields_autoplaced yes) (effects (font (size 1.05 1.05)) (justify {just})) '
                                f'(uuid "{uid("gl", ball)}") (property "Intersheetrefs" "${{INTERSHEET_REFS}}" '
                                f'(at {fmt(sx)} {fmt(xy[1])} 0) (effects (font (size 1.0 1.0)) hide)))')
            else:
                raise SystemExit(f"ball {ball} neither wired nor no-connect")
    missing = (set(M.SOC) | set(M.SOC_UNUSED)) - done
    assert not missing, missing
    for (a, b), repl, op in sorted(cuts, key=lambda c: -c[0][0]):
        if op:
            _, old, new = op
            seg = text[a:b].replace(f'(global_label "{old}"', f'(global_label "{new}"', 1)
            text = text[:a] + seg + text[b:]
        else:
            text = text[:a] + repl + text[b:]
    i = text.rstrip().rindex(")")
    text = text[:i] + "\n" + "\n".join(adds) + "\n)" + text[i + 1:]
    text = text.replace("U1A: H616 32-Bit LPDDR4 Controller & SZQ Calibration",
                        "U1A: H616 DRAM Controller (DDR3L x16) & SZQ Calibration")
    SOC.write_text(text)
    print("soc: renamed", sum(1 for c in cuts if c[2]), "removed", sum(1 for c in cuts if c[1] == "") // 1,
          "added", len(adds))

    # bus aliases, rail name, sheet swap
    ca = ["DDR_A%d" % i for i in range(16)] + ["DDR_BA0", "DDR_BA1", "DDR_BA2", "DDR_RAS_N", "DDR_CAS_N",
                                               "DDR_WE_N", "DDR_CS_N", "DDR_ODT", "DDR_CKE", "DDR_CK_P",
                                               "DDR_CK_N", "DDR_RST_N"]
    dq = ["DDR_DQL%d" % i for i in range(8)] + ["DDR_DQU%d" % i for i in range(8)] + \
         ["DDR_DQS0_P", "DDR_DQS0_N", "DDR_DQS1_P", "DDR_DQS1_N", "DDR_DM0", "DDR_DM1"]
    for f in HW.glob("*.kicad_sch"):
        if f.name == "lpddr4_memory.kicad_sch":
            continue
        t = f.read_text()
        t = re.sub(r'\(bus_alias "DDR_CA_CTRL" \(members [^)]*\)\)',
                   '(bus_alias "DDR_CA_CTRL" (members ' + " ".join(f'"{n}"' for n in ca) + "))", t)
        t = re.sub(r'\(bus_alias "DDR_DATA" \(members [^)]*\)\)',
                   '(bus_alias "DDR_DATA" (members ' + " ".join(f'"{n}"' for n in dq) + "))", t)
        t = t.replace(RAIL_OLD, RAIL)
        if f.name == "tau-zero-rpi-clone.kicad_sch":
            t = t.replace('"lpddr4_memory.kicad_sch"', '"ddr3_memory.kicad_sch"')
            t = t.replace('"1GB 32-Bit LPDDR4 SDRAM Subsystem"', '"512MB DDR3L x16 SDRAM"')
            t = t.replace('(text "LPDDR4 32-bit"', '(text "DDR3L x16"')
            t = t.replace('(text "CA[5:0], DQ[31:0], DQS"', '(text "A[15:0], BA[2:0], DQ[15:0]"')
        f.write_text(t)
    old = HW / "lpddr4_memory.kicad_sch"
    if old.exists():
        old.unlink()


if __name__ == "__main__":
    M.check()
    main()
