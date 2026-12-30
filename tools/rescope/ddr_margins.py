"""Time left for the H616 on the DRAM channel at the shipped settings, from the files of ddrset.py. Names every setting and assumption behind the figures.

    PYTHONPATH=<rea-hardware>/src
    for ret in capacitors planes; do for set in chosen odt08 near w60 ca; do
        python tools/rescope/ddrset.py BOARD.kicad_pcb tools/rescope $ret $set OUT/ddr-$ret-$set.json; done; done
    python tools/rescope/ddr_margins.py OUT

Judged: write of the set "chosen", read and commands of the set "odt08", with the return current through capacitors only and with the planes joined. All other cases
are printed and not judged. Exit status 0 only if every margin judged is above 0. That is no pass of the DRAM: what the H616 itself needs is not published.
"""
import json
from pathlib import Path
import re
import sys

DEFCONFIG = Path(__file__).resolve().parents[2] / "firmware/u-boot/configs/tau-zero_defconfig"
KEYS = ("CONFIG_DRAM_CLK", "CONFIG_DRAM_SUNXI_DX_ODT", "CONFIG_DRAM_SUNXI_DX_DRI", "CONFIG_DRAM_SUNXI_CA_DRI")
SHIPPED = {"CONFIG_DRAM_CLK": "480", "CONFIG_DRAM_SUNXI_DX_ODT": "0x08080808", "CONFIG_DRAM_SUNXI_DX_DRI": "0x0e0e0e0e", "CONFIG_DRAM_SUNXI_CA_DRI": "0x0e0e"}
RETURNS = {"capacitors": "only the capacitors on the board join GND and the supply planes (too bad)", "planes": "planes joined everywhere (too good)"}
DRIVE, TERMINATION = {29., 34., 40.}, {48., 60., 75.}
# kind: (set of ddrset.py, does the case belong to the shipped settings, every value that must be there)
JUDGED = {"write": ("chosen", lambda c: c["zs"] in DRIVE, {("zs", 29.), ("zs", 40.), ("rise", 114.), ("rise", 400.), ("rtt", 54.), ("rtt", 99.)}),
          "read": ("odt08", lambda c: c["rtt"] in TERMINATION, {("rtt", 48.), ("rtt", 60.), ("rtt", 75.), ("zs", 30.9), ("zs", 46.), ("rise", 114.), ("rise", 327.)}),
          "command": ("odt08", lambda c: c["zs"] in DRIVE, {("zs", 29.), ("zs", 34.), ("zs", 40.), ("rise", 114.), ("rise", 400.)})}
WANTED = [("byte 0", "write"), ("byte 1", "write"), ("byte 0", "read"), ("byte 1", "read"), ("commands", "command")]
ASSUMED = ("What the codes mean in ohm: 480 ohm / code, inferred. H616 as driver 29 to 40 ohm (code 0x0e), its termination 48 to 75 ohm (code 0x08)",
           "Edge of the H616 114 or 400 ps, 1 or 3 pF at its balls, 100 ps skew between the bits of a group",
           "Receiver of the H616: levels like the DRAM or 50 mV over VREF", "Vias 0.5 pF. Noise of the supply when many lines switch is left out",
           "From the DRAM's data sheet: driver 30.9 to 46 ohm, edge 114 to 327 ps, termination 54 to 99 ohm, 0.75 to 2.3 pF")


def left(row):
    """Least of setup and hold in ps. None: no eye."""
    pair = [row.get("setup"), row.get("hold")]
    return min(pair) if all(isinstance(v, (int, float)) for v in pair) else None


def worst(cases):
    """(ps or None, net, case) of the least margin"""
    rows = [(left(q), n, r["c"]) for r in cases for n, q in r["rows"].items()]
    return min(rows, key=lambda v: float("-inf") if v[0] is None else v[0])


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
            if missing := need - {(k, v) for r in cases for k, v in r["c"].items()}:
                yield f"{ret}, {group}, {kind}: not calculated for {sorted(missing)}"
                continue
            ps, net, c = worst(cases)
            print(f"  {group:9}{kind:8}{tell(ps):>8} left at {net} (driver {c['zs']:g} ohm, edge {c['rise']:g} ps{', termination %g ohm' % c['rtt'] if c['rtt'] else ''}; {len(cases)} cases)")
            if ps is None or ps <= 0:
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
