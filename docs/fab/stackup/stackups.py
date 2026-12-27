"""Parse JLC's published 6-layer impedance stackups from the saved copy of https://jlcpcb.com/impedance
(tmp/web/imp.txt; fetched 2026-12-27). Output: dict name -> description usable by fd2d.py."""
import re, json, os
HERE = os.path.dirname(os.path.abspath(__file__))
ER = {'7628': 4.4, '3313': 4.1, '2313': 4.1, '1080': 3.91, '2116': 4.16}
ER_CORE = 4.6
CU_OUT, CU_IN = 0.035, 0.0152

def parse(path=os.path.join(HERE, '..', 'tmp', 'web', 'imp.txt')):
    t = open(path).read()
    t = t[t.index('6-Layer Impedance Control Stackup'):]
    t = t[:t.index('8-Layer Impedance') if '8-Layer Impedance' in t else len(t)]
    blocks = re.split(r'\d+\) (?=(?:JLC06161H-\S+|No requirement) Stackup)', t)[1:]
    out = {}
    pp = re.compile(r'Prepreg\|(\d+)\*1\|([\d.]+)mm')
    for b in blocks:
        name = b.split(' Stackup')[0]
        i2 = b.index('Inner Layer L2'); i4 = b.index('Inner Layer L4'); ib = b.index('Bottom Layer')
        A, B, C = b[:i2], b[i2:i4], b[i4:ib]
        top = [(m[0], float(m[1])) for m in pp.findall(A)]
        c1 = float(re.search(r'0\.0152mm\|([\d.]+)mm\|0\.0152mm', B).group(1))
        mid = []
        for m in re.finditer(r'Prepreg\|(\d+)\*1\|([\d.]+)mm|Core\|Core\|([\d.]+)mm', B):
            if m.group(1): mid.append((m.group(1), float(m.group(2))))
            else: mid.append(('core', float(m.group(3))))
        c2 = float(re.search(r'0\.0152mm\|([\d.]+)mm\|0\.0152mm', C).group(1))
        bot = [(m[0], float(m[1])) for m in pp.findall(C)]
        tot = 2*CU_OUT + 2*CU_IN*2 + sum(x[1] for x in top) + c1 + sum(x[1] for x in mid) + c2 + sum(x[1] for x in bot)
        out[name] = dict(top=top, core12=c1, mid=mid, core45=c2, bot=bot, total_cu_dielectric=round(tot, 4))
    return out

def er_of(k): return ER_CORE if k == 'core' else ER[k]

if __name__ == '__main__':
    s = parse()
    json.dump(s, open(os.path.join(HERE, 'stackups.json'), 'w'), indent=1)
    for k, v in s.items(): print(k, v['top'], v['core12'], v['mid'], v['total_cu_dielectric'])
