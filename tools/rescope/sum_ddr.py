"""Least time left in ps, set-up or hold, and least spare voltage in mV, by return path, kind, group, drive and edge, from files of ddrset.py or ddr_near.py.

    python3 tools/rescope/sum_ddr.py FILE.json...

Input: the files. Output: one line per case with the worst net. Cases that the shipped settings do not use are in it too; ddr_margins.py judges only those settings.
Read lines give the termination of the SoC in place of the edge."""
import json, sys
least={}; spare={}
for f in sys.argv[1:]:
    for r in json.load(open(f)):
        c=r['c']; k=(f.rsplit('/',1)[-1],r['kind'],r['group'],c['zs'],f"termination {c['rtt']:g} ohm" if r['kind']=='read' else f"edge {c['rise']:g} ps")
        for n,q in r['rows'].items():
            t=min(-999 if q[x] is None or isinstance(q[x],str) else q[x] for x in('setup','hold'))
            if t<least.get(k,(1e9,))[0]: least[k]=(t,n)
            v=q['height_mV']-1e3*r['level'][0]
            if v<spare.get(k,(1e9,))[0]: spare[k]=(v,n)
if not least: sys.exit(__doc__)
for (f,kind,group,zs,what),(t,n) in sorted(least.items()): print(f,kind,group,f'{zs:g} ohm, {what}:','no eye' if t==-999 else f'{t:.1f} ps',n,'| spare %.1f mV %s'%spare[(f,kind,group,zs,what)])
