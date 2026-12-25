import json,sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Circle
d=json.load(open(sys.argv[1])); out=sys.argv[2]; lay=sys.argv[3] if len(sys.argv)>3 else "In2.Cu"
fig,ax=plt.subplots(figsize=(20,15))
col={'F.Cu':'red','In2.Cu':'green','B.Cu':'blue'}
for x,y,w,n in d['vias']:
    c='orange' if n.startswith('DDR') else ('black' if n=='GND' else ('purple' if n.startswith('+') else 'gray'))
    ax.add_patch(Circle((x,y),w/2,color=c,alpha=0.8))
for x1,y1,x2,y2,w,l,n in d['tracks']:
    if l in lay.split(','):
        ax.plot([x1,x2],[y1,y2],color=col.get(l,'k'),lw=max(0.5,w*60),alpha=0.7 if n.startswith('DDR') else 0.3)
for r,num,x,y,sx,sy,n,side in d['pads']:
    if r in ('U1','UD1'):
        ax.add_patch(Circle((x,y),0.12,fill=False,color='k',lw=0.4))
        if n.startswith('DDR'): ax.text(x,y,n[4:],fontsize=4,ha='center',va='center')
    elif 140<x<165 and 96<y<116:
        ax.add_patch(plt.Rectangle((x-sx/2,y-sy/2),sx,sy,fill=False,color='red' if side=='F' else 'blue',lw=0.5))
ax.set_xlim(140,165); ax.set_ylim(116,96.5); ax.set_aspect('equal'); ax.grid(alpha=0.2)
ax.set_title(f'{sys.argv[1]} {lay}  orange=DDR via black=GND purple=power gray=other')
plt.savefig(out,dpi=110,bbox_inches='tight')
