"""The start sweep of startup_sim.py with other values of the path from the plug. Input: the folder of startup_sim.py (tools/rescope), ohms in mOhm. Output: lowest +5V, margin to 3.94 V, starts of U8; the corners in OUT.json. About 5 minutes per value. usage: start_path.py TOOLS OUT.json MOHM... [eff=0.70]"""
import sys,json; sys.path.insert(0,sys.argv[1])
import startup_sim as s; sp=s.Spice(); res={}
eff=[float(x[4:]) for x in sys.argv if x.startswith('eff=')] or s.SWEEP['eff']; stops=lambda r:r['dip'] is None or r['dip']<r['corner']['u8'][1]; down=lambda r:not r['eight']>5
for m in [float(x) for x in sys.argv[3:] if 'eff=' not in x]:
    s.LOW['path']=m/1e3; rows=s.sweep(sp,eff=eff); bad=s.start_faults(rows)
    for c in s.SWEEP['caps']:
        q=[x for x in rows if x['corner']['caps']==c and x['dip'] is not None]; w=min(q,key=lambda x:x['dip']); w2=min((x for x in q if x['corner']['u8'][1]==3.94),key=lambda x:x['dip'])
        res[f'{m} {c}']=dict(dip=w['dip'],corner=str(w['corner']),dip_394=w2['dip'],first=min(x['first_dip'] for x in q),starts=max(x['starts'] for x in q),eight=min(x['eight'] for x in q))
        print(f"path {m} mOhm, {c}: {len(q)} corners, lowest +5V {w['dip']:.3f} V, margin {w['dip']-s.HOLD_V:.3f} V; for U8 that stops at 3.94 V {w2['dip']:.3f} V; before 93 % {res[f'{m} {c}']['first']:.2f} V; up to {res[f'{m} {c}']['starts']} starts; +5V1 ends at {res[f'{m} {c}']['eight']:.2f} V",flush=True)
    print('efficiency',*eff,': corners in which +5V1 is not up at the end',sum(map(down,rows)),'; U8 stops after 93 %',sum(map(stops,rows)),'; lowest +5V by stop voltage of U8',{z:round(min(r['dip'] for r in rows if r['corner']['u8'][1]==z and r['dip'] is not None),3) for z in(3.94,3.70,3.47)},flush=True)
    print('faults (under 3.94 V or not up)',len(bad),*bad[:3],flush=True)
open(sys.argv[2],'w').write(json.dumps(res,indent=1))
