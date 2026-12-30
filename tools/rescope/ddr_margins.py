"""Time left for the H616 on the DRAM channel at the shipped settings, from the files of ddrset.py. Names every setting and assumption behind the figures.

    PYTHONPATH=<rea-hardware>/src
    for ret in capacitors planes; do for set in chosen odt08 near w60 ca; do
        python tools/rescope/ddrset.py BOARD.kicad_pcb tools/rescope $ret $set OUT/ddr-$ret-$set.json; done; done
    python tools/rescope/ddr_margins.py OUT

Judged: write of the set "chosen", read and commands of the set "odt08", with the return current through capacitors only and with the planes joined. All other cases
are printed and not judged. Exit status 0 only if every margin judged is above 0. That is no pass of the DRAM: what the H616 itself needs is not published.
"""
from itertools import product
import json
from math import isfinite
from pathlib import Path
import re
import sys

DEFCONFIG = Path(__file__).resolve().parents[2] / "firmware/u-boot/configs/tau-zero_defconfig"
KEYS = ("CONFIG_DRAM_CLK", "CONFIG_DRAM_SUNXI_DX_ODT", "CONFIG_DRAM_SUNXI_DX_DRI", "CONFIG_DRAM_SUNXI_CA_DRI")
SHIPPED = {"CONFIG_DRAM_CLK": "480", "CONFIG_DRAM_SUNXI_DX_ODT": "0x08080808", "CONFIG_DRAM_SUNXI_DX_DRI": "0x0e0e0e0e", "CONFIG_DRAM_SUNXI_CA_DRI": "0x0e0e"}
RETURNS = {"capacitors": "only the capacitors on the board join GND and the supply planes (too bad)", "planes": "planes joined everywhere (too good)"}
DRIVE, TERMINATION = {29., 34., 40.}, {48., 60., 75.}
DQ, CA, SOC = (.135, .09), (.16, .09), (.05, .05)       # V over VREF: DRAM data, DRAM commands, second assumption for the receiver of the H616
CORNER = ("zs", "rise", "cs", "cl", "rtt")              # and the level


def corners(drive, edge, pF, rtt, level):
    return {(z, e, *c, t, v) for z, e, c, t, v in product(drive, edge, pF, rtt, level)}


# kind: (set of ddrset.py, does the case belong to the shipped settings, every corner that must be there)
JUDGED = {"write": ("chosen", lambda c: c["zs"] in DRIVE, corners((29., 40.), (114., 400.), ((1., 1.4), (3., 2.3)), (54., 99.), (DQ,))),
          "read": ("odt08", lambda c: c["rtt"] in TERMINATION, corners((30.9, 46.), (114., 327.), ((1.4, 1.), (2.3, 3.)), (48., 60., 75.), (DQ, SOC))),
          "command": ("odt08", lambda c: c["zs"] in DRIVE, corners((29., 34., 40.), (114., 400.), ((1., .75), (3., 1.3)), (None,), (CA,)))}
WANTED = [("byte 0", "write"), ("byte 1", "write"), ("byte 0", "read"), ("byte 1", "read"), ("commands", "command")]
NETS = {("byte 0", "read"): [f"DDR_DQ{i}" for i in range(8)], ("byte 1", "read"): [f"DDR_DQ{i}" for i in range(8, 16)],       # each of them in every case
        ("commands", "command"): [f"DDR_{n}" for n in (*(f"A{i}" for i in range(16)), "BA0", "BA1", "BA2", "CAS_N", "CKE", "CS_N", "ODT", "RAS_N", "WE_N")]}
NETS |= {(f"byte {i}", "write"): [*NETS[f"byte {i}", "read"], f"DDR_DM{i}"] for i in (0, 1)}
ASSUMED = ("What the codes mean in ohm: 480 ohm / code, inferred. H616 as driver 29 to 40 ohm (code 0x0e), its termination 48 to 75 ohm (code 0x08)",
           "Edge of the H616 114 or 400 ps, 1 or 3 pF at its balls, 100 ps skew between the bits of a group",
           "Receiver of the H616: levels like the DRAM or 50 mV over VREF", "Vias 0.5 pF. Noise of the supply when many lines switch is left out",
           "From the DRAM's data sheet: driver 30.9 to 46 ohm, edge 114 to 327 ps, termination 54 to 99 ohm, 0.75 to 2.3 pF")


def left(row):
    """Least of setup and hold in ps. None: no eye, or no finite number."""
    pair = [row.get("setup"), row.get("hold")]
    return min(pair) if all(type(v) in (int, float) and isfinite(v) for v in pair) else None


def corner(case):
    return (*(case["c"][k] for k in CORNER), tuple(case["level"]))


def worst(cases):
    """(ps or None, net, case) of the least margin"""
    rows = [(left(q), n, r["c"]) for r in cases for n, q in r["rows"].items()]
    return min(rows, key=lambda v: float("-inf") if v[0] is None else v[0], default=(None, "no net at all", {}))


def tell(value):
    return "no eye" if value is None else f"{value:.0f} ps"


def problems(out):
    config = dict(re.findall(r"^(CONFIG_\w+)=(\S+)$", DEFCONFIG.read_text(), re.M))
    print("Settings, from", DEFCONFIG.name + ":", ", ".join(f"{k.removeprefix('CONFIG_')}={config.get(k)}" for k in KEYS))
    for k in KEYS:
        if config.get(k) != SHIPPED[k]:
            yield f"{k} is {config.get(k)}, the cases stand for {SHIPPED[k]}"
    print("Assumed:", *ASSUMED, sep="\n  ")
    for ret, text in RETURNS.items():
        print(f"\nReturn current: {text}")
        sets = {p.stem.removeprefix(f"ddr-{ret}-"): json.loads(p.read_text()) for p in sorted(Path(out).glob(f"ddr-{ret}-*.json"))}
        for group, kind in WANTED:
            name, ours, need = JUDGED[kind]
            cases = [r for r in sets.get(name, ()) if (r["group"], r["kind"]) == (group, kind) and ours(r["c"])]
            if missing := sorted(need - {corner(r) for r in cases}, key=str):
                yield (f"{ret}, {group}, {kind}: {len(missing)} of {len(need)} cases not calculated, first "
                       + ", ".join(f"{k}={v}" for k, v in zip((*CORNER, "level"), missing[0])))
                continue
            if lost := {n: k for n in NETS[group, kind] if (k := sum(n not in r["rows"] for r in cases))}:
                yield from (f"{ret}, {group}, {kind}: {n} missing in {k} cases" for n, k in lost.items())
                continue
            ps, net, c = worst(cases)
            print(f"  {group:9}{kind:8}{tell(ps):>8} left at {net} (driver {c['zs']:g} ohm, edge {c['rise']:g} ps{', termination %g ohm' % c['rtt'] if c['rtt'] else ''}; {len(cases)} cases)")
            if ps is None or not ps > 0:
                yield f"{ret}, {group}, {kind}: {tell(ps)} left at {net}"
        others = {}
        for name, cases in sets.items():
            for r in cases:
                if not (name == JUDGED[r["kind"]][0] and JUDGED[r["kind"]][1](r["c"])):
                    c = r["c"]
                    others.setdefault((r["kind"], f"termination {c['rtt']:g} ohm" if r["kind"] == "read" else f"driver {c['zs']:g} ohm, edge {c['rise']:g} ps", r["group"]), []).append(r)
        if others:
            print("  Not judged, other settings:")
        for (kind, what, group), cases in sorted(others.items()):
            ps, net, _ = worst(cases)
            print(f"    {group:9}{kind:8}{what:32}{tell(ps):>8} at {net}")


def main():
    bad = list(problems(sys.argv[1]))
    print(*("NOT POSITIVE " + b for b in bad), "Every margin judged is above 0." if not bad else f"{len(bad)} finding(s)", sep="\n")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
