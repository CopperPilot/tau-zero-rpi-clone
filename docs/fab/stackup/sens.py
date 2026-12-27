"""Sensitivity of key numbers to modelling assumptions (hmin 0.003)."""
import json
from fd2d import *
S=json.load(open('stackups.json'))
for n in ('JLC06161H-3313','JLC06161H-1080B'):
    st=S[n]
    print(n)
    print(' outer 0.098: ref(mask,trap0.7mil)=%.1f | rectangular=%.1f | no mask=%.1f | width taken as top (base+0.7mil)=%.1f'%(
        outer(st,0.098,hmin=.003),outer(st,0.098,trap=0.0,hmin=.003),outer(st,0.098,mask=False,hmin=.003),outer(st,0.098+TRAP,hmin=.003)))
    print(' outer pair .10/.10: ref=%.1f rect=%.1f top-width=%.1f'%(outer(st,.1,.1,True,hmin=.003),outer(st,.1,.1,True,trap=0.0,hmin=.003),outer(st,.1+TRAP,.1-TRAP,True,hmin=.003)))
    print(' In2 pair .10/.20: ref=%.1f rect=%.1f'%(inner(st,.1,.2,True,hmin=.003),inner(st,.1,.2,True,trap=0.0,hmin=.003)))
