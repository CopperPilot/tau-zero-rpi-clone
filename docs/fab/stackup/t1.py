import json,time
from fd2d import *
S=json.load(open('stackups.json'))
st=S['JLC06161H-3313']
for w in (0.098,0.155):
    t=time.time(); print('3313 outer single',w,outer(st,w),time.time()-t)
print('nomask',outer(st,0.098,mask=False))
print('1080 outer 0.098',outer(S['JLC06161H-1080'],0.098))
