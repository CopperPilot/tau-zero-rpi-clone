"""zmm.py GATES.json..: length of single-ended DDR copper by impedance bin (gate metric)."""
import sys,json
for f in sys.argv[1:]:
    m={r['id']:r['metrics'] for r in json.load(open(f))['results']}['board.ddr']['ddr_single_ended_impedance'];b=[0]*4;n55=n60=0
    for r in m.values():
        z=[(s['ohm'],s['mm']) for s in r['sections']];n55+=all(o<=55 for o,_ in z);n60+=all(o<=60 for o,_ in z)
        for o,l in z: b[0 if o<=55 else 1 if o<=60 else 2 if o<=61 else 3]+=l
    print(f,'mm <=55 / 55-60 / 60-61 / >61 ohm:',[round(x,1) for x in b],'nets all<=55:',n55,'all<=60:',n60,'of',len(m))
