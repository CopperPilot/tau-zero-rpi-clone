"""Largest load at which +5V survives a short on J1, or a device on TYPEC2 with 180 uF behind U4: +5V as one point, and at U8 with the copper of h15f. Output: lowest +5V, and +5V1 at the end. usage: start_limits.py TOOLS"""
import sys; sys.path.insert(0,sys.argv[1]); import startup_sim as s
sp=s.Spice()
def low(copper,**kw):
    t=s.deck(**kw,c=s.BIASED); n='fb' if copper else 'five'; d=sp.run(s.with_copper(t) if copper else t,('time',n,'eight'))
    at=[(v,e) for x,v,e in zip(d['time'],d[n],d['eight']) if x>.03]; return min(v for v,_ in at),at[-1][1]
for what,kw in {'short on J1, 5.1 V, nominal limits':dict(volt=5.1,short_ms=30),'short on J1, 4.845 V, lowest limit of U6, highest of U9':dict(s.LOW,u9_limit=.99,short_ms=30),'180 uF behind U4, 4.845 V, lowest limit':dict(s.LOW,extra=s.attach(port_uF=180))}.items():
    for copper in (False,True):
        print(what,'; copper of h15f:' if copper else '; one point:',*(f"{x:.0%} {v:.2f} V/+5V1 {e:.2f}" for x in(.2,.3,.4,.5,.6,.7,.8,.9) for v,e in[low(copper,peak=dict(s.part(x),u8_load=.061) if '180' in what else s.part(x),**kw)]),flush=True)
