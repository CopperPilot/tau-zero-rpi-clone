import sys;sys.path.insert(0,'/media/NG/tau-fab/s2/fixes')
from field2d import solve
ipc=lambda w,h,t,er:87/(er+1.41)**.5*__import__('math').log(5.98*h/(.8*w+t))
for w in(.0889,.0975,.1,.105,.11,.115,.12): print('1080A outer SE',w,'IPC %.1f'%ipc(w,.0764,.035,3.91),'FV %.1f'%solve(w,.0764,.035,3.91)['z0'])
for w in(.1,.11,.12): print('1080A In2 SE',w,'FV %.1f'%solve(w,.0918,.0152,4.1,h2=.6,er2=4.6)['z0'])
print('USB In2 pairs',[round(solve(w,.0918,.0152,4.1,s=s,h2=.6,er2=4.6)['zdiff'],1) for w,s in((.1,.118),(.115,.145),(.1,.249))])
print('DQS0 In2 .105/.18',solve(.105,.0918,.0152,4.1,s=.18,h2=.6,er2=4.6)['zdiff'])
for w,p in((.0975,.1975),(.12,.2925),(.0975,.2925)): print('Kb 1080A',w,p,'%.3f'%solve(w,.0764,.035,3.91,s=p-w)['kb'])
for w in (.1,.105,.12,.125,.155): print('RF',w,'FV %.1f'%solve(w,.0764,.035,3.91)['z0'])
