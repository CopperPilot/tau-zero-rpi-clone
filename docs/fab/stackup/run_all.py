import json, sys, multiprocessing as mp
from fd2d import *
H=0.003
S=json.load(open('stackups.json'))
def solve_w(f, target, lo=0.05, hi=0.40, w0=0.12):
    # secant/bisection hybrid on monotone decreasing f(w)
    a, b = lo, hi; fa = f(a)-target; fb = f(b)-target
    if fa*fb > 0: return None
    x0, x1 = w0, w0*1.2
    f0 = f(x0)-target; f1 = f(x1)-target
    for _ in range(8):
        if abs(f1) < 0.03: return x1
        if f1 == f0: break
        x2 = x1 - f1*(x1-x0)/(f1-f0); x2 = min(max(x2, a), b)
        x0, f0 = x1, f1; x1 = x2; f1 = f(x1)-target
    return x1
GAPS = (0.10, 0.15, 0.20)
def job(name):
    st = S[name]; R = {'name': name}
    o = lambda w: outer(st, w, hmin=H)
    od = lambda g: (lambda w: outer(st, w, g, True, hmin=H))
    i = lambda w: inner(st, w, hmin=H)
    idf = lambda g: (lambda w: inner(st, w, g, True, hmin=H))
    R['exist'] = {
      'outer_single_0.098': o(0.098), 'outer_single_0.11': o(0.11), 'outer_single_0.13': o(0.13), 'rf_0.155': o(0.155),
      'outer_pair_0.10/0.10': outer(st, 0.10, 0.10, True, hmin=H), 'outer_pair_0.12/0.15': outer(st, 0.12, 0.15, True, hmin=H),
      'in2_pair_0.10/0.20': inner(st, 0.10, 0.20, True, hmin=H),
      'in2_single_0.098': i(0.098), 'in2_single_0.11': i(0.11), 'in2_single_0.13': i(0.13)}
    R['design'] = {}
    R['design']['outer_50_single'] = solve_w(o, 50, w0=0.12)
    R['design']['in2_50_single'] = solve_w(i, 50, w0=0.12)
    for g in GAPS:
        for z in (90, 100):
            R['design'][f'outer_{z}d_gap{g}'] = solve_w(od(g), z, w0=0.10)
            R['design'][f'in2_{z}d_gap{g}'] = solve_w(idf(g), z, w0=0.10)
    return R
if __name__ == '__main__':
    names = [n for n in S if n != 'No requirement']
    with mp.Pool(min(len(names), 8)) as p: res = p.map(job, names, chunksize=1)
    json.dump(res, open('results.json', 'w'), indent=1)
    print('done')
