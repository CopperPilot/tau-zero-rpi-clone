"""order_search.py FANNED_PCB WORK_PCB [--iters 8] -- find a routing order for the DDR CA bus.

Each iteration starts from the fanned-out board, routes nets one at a time in priority order with hs-route, and
moves the nets that failed to the front for the next iteration (failed-first). Keeps the best board in WORK_PCB.best.
"""
import os, re, shutil, subprocess, sys, json
REA = os.environ["REA"]; PY = os.environ["REAPY"]; ENV = dict(os.environ, PYTHONPATH=f"{REA}/src")
fanned, work = sys.argv[1], sys.argv[2]
iters = int(sys.argv[sys.argv.index("--iters") + 1]) if "--iters" in sys.argv else 8
LAY = "F.Cu,In2.Cu,B.Cu"
ORDER = ["DDR_CK_P+DDR_CK_N", "DDR_BA1", "DDR_BA2", "DDR_A0", "DDR_A11", "DDR_CS_N", "DDR_A10", "DDR_A12", "DDR_A13",
         "DDR_A15", "DDR_A3", "DDR_A4", "DDR_A1", "DDR_A2", "DDR_A5", "DDR_A6", "DDR_A7", "DDR_A8", "DDR_A9",
         "DDR_A14", "DDR_BA0", "DDR_RAS_N", "DDR_CAS_N", "DDR_WE_N", "DDR_ODT", "DDR_CKE"]


def route(net):
    p = subprocess.run([PY, "-m", "rea_hardware", "hs-route", work, "--workspace", ".", "--nets", net.replace("+", ","),
                        "--layers", LAY, "--max-seconds", "120"], capture_output=True, text=True, env=ENV, timeout=400)
    want = net.count("+") + 1
    return f'"routed": {want}' in p.stdout + p.stderr


best = (99, None)
order = list(ORDER)
for it in range(iters):
    shutil.copy(fanned, work)
    failed = [n for n in order if not route(n)]
    print(f"iter {it}: failed {len(failed)} {failed}", flush=True)
    if len(failed) < best[0]:
        best = (len(failed), list(order)); shutil.copy(work, work + ".best")
    if not failed:
        break
    order = failed + [n for n in order if n not in failed]
print("best", json.dumps(best))
