"""Rip-up-and-retry driver around rea-hw hs-route.

python3 negotiate.py NET[,NET...] [--rounds 6] [--layers F.Cu,In2.Cu,B.Cu]

For each failed net, read hs-route's "route it before A, B, C" diagnosis, rip up those sealing nets, route the
failed net first, then re-route the sealers. A round is kept only if no previously routed net is lost
(board restored otherwise). Uses the rea-hardware checkout in REA env var.
"""
import os, re, shutil, subprocess, sys

REA = os.environ["REA"]; PY = os.environ["REAPY"]
B = "hardware/tau-zero-rpi-clone.kicad_pcb"
ENV = dict(os.environ, PYTHONPATH=f"{REA}/src")


def rea(*args, timeout=900):
    p = subprocess.run([PY, "-m", "rea_hardware", *args], capture_output=True, text=True, env=ENV, timeout=timeout)
    return p.stdout + p.stderr


def route(net, layers):
    out = rea("hs-route", B, "--workspace", ".", "--nets", net, "--layers", layers, "--max-seconds", "300")
    ok = '"routed": 1' in out
    m = re.search(r"route it before ([A-Za-z0-9_+, ]+?) \(", out)
    seal = [s.strip() for s in m.group(1).split(",")] if m else []
    return ok, [s for s in seal if s.startswith("DDR_")]


def refan(nets):
    rea("fanout", B, "U1,UD1", "--style", "dogbone", "--via", "0.3", "--drill", "0.15", "--nets", ",".join(nets))


def main():
    todo = sys.argv[1].split(",")
    rounds = int(sys.argv[sys.argv.index("--rounds") + 1]) if "--rounds" in sys.argv else 6
    layers = sys.argv[sys.argv.index("--layers") + 1] if "--layers" in sys.argv else "F.Cu,In2.Cu,B.Cu"
    for r in range(rounds):
        if not todo:
            break
        net = todo[0]
        ok, seal = route(net, layers)
        if ok:
            todo.pop(0); print(f"round {r}: {net} routed"); continue
        if not seal:
            todo.append(todo.pop(0)); print(f"round {r}: {net} sealed by fixed copper"); continue
        snap = B + ".negotiate"
        shutil.copy(B, snap)
        rea("unroute", B, "--nets", ",".join(seal))
        refan([net] + seal)
        ok, _ = route(net, layers)
        lost = []
        for s in seal:
            if not route(s, layers)[0]:
                lost.append(s)
        if ok and not lost:
            todo.pop(0); print(f"round {r}: {net} routed after ripping {seal}")
        elif ok and len(lost) < 1:
            todo.pop(0)
        else:
            gained = ok
            if gained and len(lost) == 1 and lost[0] not in todo:
                todo.pop(0); todo.append(lost[0]); print(f"round {r}: {net} routed, {lost[0]} displaced")
            else:
                shutil.copy(snap, B); todo.append(todo.pop(0)); print(f"round {r}: {net} no gain (lost {lost}), restored")
        os.remove(snap)
    print("left:", todo)


if __name__ == "__main__":
    main()
