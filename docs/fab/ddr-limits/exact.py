"""exact.py WORKSPACE.. : unrounded reduced-spacing lengths, per-net delays and lengths (run with PYTHONPATH=tool/src)."""
import sys,inspect
from rea_hardware.gates import ddr
src=inspect.getsource(ddr._spacing).replace('over = {n','global TIGHT; TIGHT=dict(tight)\n    over = {n');exec(src,ddr.__dict__)
class R:
    def __init__(s): s.metrics={}
    def error(s,*a): pass
    warn=error
for w in sys.argv[1:]:
    B=ddr.load(w+'/hardware/tau-zero-rpi-clone.kicad_pcb');dn,_=ddr.ddr_nets(B,[]);dn={n:d for n,d in dn.items() if n.split('/')[-1].startswith('DDR_')}
    ddr._spacing(R(),B,dn,dict(ddr.NAMED_RULES['micron-tn4113-ddr3']));T=ddr.TIGHT
    print(w,'reduced spacing total %.1f mm'%sum(T.values()),{n[4:]:round(v,3) for n,v in sorted(T.items(),key=lambda x:-x[1])[:10]})
    M={n.split('/')[-1]:ddr.measure(B,n) for n in dn};L={n:m.mm for n,m in M.items() if m};P={n:m.ps for n,m in M.items() if m}
    ck=(P['DDR_CK_P']+P['DDR_CK_N'])/2
    ca=[n for n in P if n[4:] in {f'A{i}' for i in range(16)}|{'BA0','BA1','BA2','RAS_N','CAS_N','WE_N','CS_N','CS0_N','CS0','ODT','ODT0','CKE','CKE0'}]
    print('  CA nets',len(ca),'spread mm %.2f'%(max(L[n] for n in ca)-min(L[n] for n in ca)),'CA-CK ps %.1f..%.1f'%(min(P[n]-ck for n in ca),max(P[n]-ck for n in ca)),'CK P-N %.2f'%(P['DDR_CK_P']-P['DDR_CK_N']))
    for b in(0,1):
        q=[f'DDR_DQ{i}' for i in range(8*b,8*b+8)]+[f'DDR_DM{b}'];s=(P[f'DDR_DQS{b}_P']+P[f'DDR_DQS{b}_N'])/2
        print('  byte',b,'spread mm %.2f'%(max(L[n] for n in q)-min(L[n] for n in q)),'DQ-DQS ps %.1f..%.1f'%(min(P[n]-s for n in q),max(P[n]-s for n in q)),'DQS-CK %.1f'%(s-ck),'P-N %.2f'%(P[f'DDR_DQS{b}_P']-P[f'DDR_DQS{b}_N']))
