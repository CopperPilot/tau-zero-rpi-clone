"""DC resistance of the copper from the TYPEC1 plug to the loads on +5V and back in GND, 85 C, for startup_sim.py. Output: mOhm per path. usage: start_copper.py BOARD TOOLS OUT.json
Contacts of the plug are fed with equal currents. The return leaves at the GND pads of the load in equal parts."""
import sys,json; sys.path.insert(0,sys.argv[2])
import numpy as np, pdn; from pathlib import Path; from rea_hardware import routing, sexpr as sx
f=Path(sys.argv[1]); b,r=routing.load(f,f.with_suffix('.kicad_pro')),sx.load(f); g=pdn.planes(r)
name=lambda p:f'{p.ref}.{p.num}'; VB=next(p.net for p in b.pads if p.ref=='U6' and p.num=='5'); FV=next(p.net for p in b.pads if p.ref=='U6' and p.num=='6'); print('nets',VB,FV)
def ohm(rail,a,z):
    I={}
    for P,s in((a,1),(z,-1)):
        P=[p for p in P if p in rail.ports]; assert P,(a,z)
        for p in P: I[rail.node(p)]=I.get(rail.node(p),0)+s/len(P)
    v=rail.solve(1e-3,[],[I],rail.node(next(p for p in a if p in rail.ports)),copper_C=85.)[0][:,0].real
    m=lambda P:np.mean([v[rail.node(p)] for p in P if p in rail.ports]); return float(1e3*(m(a)-m(z)))
pads=lambda ref,net:sorted({name(p) for p in b.pads if p.ref==ref and p.net==net})
plug=pads('TYPEC1',VB); R=pdn.Rail(b,VB,r,g); out={'plug to U6.5':ohm(R,plug,['U6.5'])}; print(plug,out,flush=True)
F=pdn.Rail(b,FV,r,g); G=pdn.Rail(b,'GND',r,g); gp=pads('TYPEC1','GND'); L={'U8':['U8.10'],'U3':['U3.4'],'U2':['U2.2','U2.17','U2.20'],'CP26':pads('CP26',FV)}
for k,p in L.items():
    out['U6.6 to '+k]=ohm(F,['U6.6'],p); out[k+' GND to plug']=ohm(G,pads(k,'GND'),gp); print(k,p,pads(k,'GND'),round(out['U6.6 to '+k],2),round(out[k+' GND to plug'],2),'mOhm; whole copper',round(out['plug to U6.5']+out['U6.6 to '+k]+out[k+' GND to plug'],2),flush=True)
Path(sys.argv[3]).write_text(json.dumps(out,indent=1))
