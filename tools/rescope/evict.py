"""evict.py BOARD [--keep PREFIX] -- make room for fixed copper (default: the DDR_ nets).

Runs DRC; for every error between a kept item and another item: a ground/power track or via is removed (it is a
fan-out stub or plane tap, re-tapped later); any other net is unrouted whole (re-routed later); a pad of another
part is reported (move the part). Repeats until no kept-vs-other copper error is left."""
import json, re, subprocess, sys, tempfile, shutil, os
import pcbnew
B = sys.argv[1]; KEEP = sys.argv[sys.argv.index("--keep") + 1] if "--keep" in sys.argv else "DDR_"
PRO = "/media/NG/hs-routing-2026-12-04/r5/tau/hardware/tau-zero-rpi-clone"
plane = lambda n: n == "GND" or n.startswith("+")


def drc():
    d = tempfile.mkdtemp(); shutil.copy(B, d + "/c.kicad_pcb"); shutil.copy(PRO + ".kicad_pro", d + "/c.kicad_pro")
    shutil.copy(PRO + ".kicad_dru", d + "/c.kicad_dru")
    subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "-o", d + "/d.json", d + "/c.kicad_pcb"], capture_output=True)
    r = json.load(open(d + "/d.json")); shutil.rmtree(d); return r


net_of = lambda s: (re.search(r"\[([^\]]+)\]", s) or [None, ""])[1]
for rnd in range(4):
    d = drc(); b = pcbnew.LoadBoard(B)
    items = {t.m_Uuid.AsString(): t for t in b.GetTracks()}
    kill, unroute, pads = set(), set(), set()
    for v in d["violations"]:
        if v["severity"] != "error" or v["type"].startswith("silk") or len(v["items"]) < 2:
            continue
        it = v["items"]; ns = [net_of(i["description"]) for i in it]
        if not any(n.startswith(KEEP) for n in ns):
            continue
        for i, n in zip(it, ns):
            if n.startswith(KEEP):
                continue
            u = i.get("uuid")
            if u in items:
                (kill.add(u) if plane(n) else unroute.add(n))
            else:
                m = re.search(r"of (\S+)", i["description"]); pads.add((m.group(1) if m else i["description"][:40], n))
    if not (kill or unroute):
        break
    for u in kill:
        b.Remove(items[u])
    for t in list(b.GetTracks()):
        if t.GetNetname() in unroute:
            b.Remove(t)
    b.Save(B)
    print(f"round {rnd}: removed {len(kill)} plane items, unrouted {len(unroute)} nets: {sorted(unroute)}")
print("pads of other parts touched:", sorted(pads))
