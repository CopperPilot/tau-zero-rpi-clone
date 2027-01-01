"""The start sweep of startup_sim.py with the copper of +5V between U6 and U8 in it. Input: the folder of startup_sim.py (tools/rescope), ohms in mOhm. Output: the same as start_path.py, at U8. About 5 minutes. usage: start_two.py TOOLS OUT.json PATH_MOHM RAIL_MOHM ESR_MOHM [eff=0.70]
Node five: U6, U2, half of the ceramics (CP1, CP6, CP9, C59: 76 of 152 uF). Node fb: U8, R52, U3, CP26, the other half (C40, C44, C45, C48). The voltage judged is that at U8."""
import sys,json; sys.path.insert(0,sys.argv[1]); import startup_sim as s
path,rail,esr=(float(x)/1e3 for x in sys.argv[3:6])
class Two(s.Spice):
    def run(self,deck,names):
        out=[]; n=0
        for l in deck.splitlines():
            w=l.split(' ')[0]
            if w=='Cfive': c=float(l.split()[3])/2; l=f'Cfive five 0 {c} ic=0\nCfb fb 0 {c} ic=0\nRx five fb {rail}'; n+=1
            elif w in('Rbulk','Bthree','B8in'): l=l.replace(w+' five',w+' fb').replace('v(five)','v(fb)'); assert ' fb ' in l; n+=1
            elif w=='Bla': l=l.replace('v(five)','v(fb)'); n+=1
            out.append(l)
        assert n==5,n
        d=super().run('\n'.join(out),tuple('fb' if x=='five' else x for x in names)); d['five']=d.pop('fb'); return d
eff=[float(x[4:]) for x in sys.argv if x.startswith('eff=')] or s.SWEEP['eff']; stops=lambda r:r['dip'] is None or r['dip']<r['corner']['u8'][1]; down=lambda r:not r['eight']>5
sp=Two(); s.LOW['path']=path; rows=s.sweep(sp,bulk_esr=esr,eff=eff); bad=s.start_faults(rows); res={}
for c in s.SWEEP['caps']:
    q=[x for x in rows if x['corner']['caps']==c]; up=[x for x in q if x['dip'] is not None]; w=min(up,key=lambda x:x['dip']); v=min((x for x in up if x['corner']['u8'][1]==3.94),key=lambda x:x['dip'])
    res[c]=dict(corners=len(q),up=len(up),dip=w['dip'],corner=str(w['corner']),dip_394=v['dip'],first=min(x['first_dip'] for x in up),starts=max(x['starts'] for x in up),eight=min(x['eight'] for x in q))
    print(f"{sys.argv[3:6]} {c}: {len(up)} of {len(q)} corners pass 93 %, lowest at U8 {w['dip']:.3f} V ({w['corner']}), margin {w['dip']-s.HOLD_V:.3f} V; U8 that stops at 3.94 V {v['dip']:.3f} V; before 93 % {res[c]['first']:.2f} V; up to {res[c]['starts']} starts; +5V1 ends at {res[c]['eight']:.2f} V",flush=True)
print('efficiency',*eff,': corners in which +5V1 is not up at the end',sum(map(down,rows)),'; U8 stops after 93 %',sum(map(stops,rows)),'; lowest at U8 by stop voltage of U8',{z:round(min(r['dip'] for r in rows if r['corner']['u8'][1]==z and r['dip'] is not None),3) for z in(3.94,3.70,3.47)})
print('faults (under 3.94 V or not up)',len(bad),*bad[:5],sep='\n'); open(sys.argv[2],'w').write(json.dumps(res,indent=1))
