import json
S=json.load(open('stackups.json')); R={r['name']:r for r in json.load(open('results.json'))}
R['No requirement']=R['JLC06161H-3313']
def desc(l): return ' + '.join(f"{k} {t:.4f}" if k!='core' else f"core {t:.2f}" for k,t in l)
print('| Stackup | outer prepreg (top, mm) | L2-L3 core | L3-L4 (mid) | L4-L5 core | sum Cu+diel (mm) |\n|---|---|---|---|---|---|')
for n,s in S.items():
    print(f"| {n} | {desc(s['top'])} | {s['core12']} | {desc(s['mid'])} | {s['core45']} | {s['total_cu_dielectric']:.3f} |")
print()
cols=['outer_single_0.098','outer_single_0.11','outer_single_0.13','rf_0.155','outer_pair_0.10/0.10','outer_pair_0.12/0.15','in2_pair_0.10/0.20','in2_single_0.098','in2_single_0.11']
print('| Stackup | '+' | '.join(c for c in cols)+' |\n|---|'+'---|'*len(cols))
for n,r in R.items():
    if n=='No requirement': continue
    print(f"| {n} | "+' | '.join(f"{r['exist'][c]:.1f}" for c in cols)+' |')
print()
f=lambda v:'n/a' if v is None else f"{v:.3f}"
dc=['outer_50_single','outer_90d_gap0.1','outer_90d_gap0.15','outer_90d_gap0.2','outer_100d_gap0.1','outer_100d_gap0.15','outer_100d_gap0.2']
print('OUTER widths\n| Stackup | '+' | '.join(dc)+' |\n|---|'+'---|'*len(dc))
for n,r in R.items():
    if n=='No requirement': continue
    print(f"| {n} | "+' | '.join(f(r['design'][c]) for c in dc)+' |')
dc=[c.replace('outer','in2') for c in dc]
print('\nIN2 widths\n| Stackup | '+' | '.join(dc)+' |\n|---|'+'---|'*len(dc))
for n,r in R.items():
    if n=='No requirement': continue
    print(f"| {n} | "+' | '.join(f(r['design'][c]) for c in dc)+' |')
