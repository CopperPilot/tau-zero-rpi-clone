"""Solver validation: (1) mesh convergence, (2) vs Hammerstad-Jensen microstrip, (3) parallel-plate-like stripline vs Cohn."""
import json, math
import fd2d
from fd2d import *
S=json.load(open('stackups.json'))
st=S['JLC06161H-3313']
print('convergence 3313 w=0.098 single (mask, trapezoid):')
for h in (0.008,0.004,0.0025):
    print(' hmin',h,round(outer(st,0.098,hmin=h),3))
print(' diff 0.10/0.10', [round(outer(st,0.10,0.10,True,hmin=h),2) for h in (0.008,0.004,0.0025)])
print(' In2 single 0.10', [round(inner(st,0.10,hmin=h),2) for h in (0.008,0.004,0.0025)])
def hj(w,h,er,t=0):
    u=w/h; a=1+math.log((u**4+(u/52)**2)/(u**4+0.432))/49+math.log(1+(u/18.1)**3)/18.7
    b=0.564*((er-0.9)/(er+3))**0.053
    ee=(er+1)/2+(er-1)/2*(1+10/u)**(-a*b)
    f=6+(2*math.pi-6)*math.exp(-(30.666/u)**0.7528)
    z=376.73/(2*math.pi)*math.log(f/u+math.sqrt(1+(2/u)**2))
    return z/math.sqrt(ee)
print('bare microstrip (no mask, rectangular, t=0.035) vs Hammerstad (t=0):')
fake=dict(top=[('7628',0.2)],core12=.5,mid=[('7628',0.2)])
for w in (0.1,0.2,0.35):
    z=outer(fake,w,mask=False,trap=0.0)
    print(' w',w,'FD',round(z,2),'HJ(t=0)',round(hj(w,0.2,4.4),2))
