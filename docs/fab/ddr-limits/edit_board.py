"""edit_board.py IN OUT [--stack 1080A] [--planes] [--dqs0 W] : text-level copper / stackup edits, everything else untouched."""
import sys,re,argparse
a=argparse.ArgumentParser();a.add_argument('i');a.add_argument('o');a.add_argument('--stack');a.add_argument('--planes',action='store_true');a.add_argument('--dqs0',type=float);a=a.parse_args()
t=open(a.i).read()
if a.stack=='1080A':   # jlcpcb.com/impedance, JLC06161H-1080A: 1080 0.0764/3.91, core 0.6, 3313 0.0918/4.1
    i=t.index('(stackup');j=t.index('(copper_finish',i) if '(copper_finish' in t[i:i+6000] else t.index('(pad_to_mask',i);s=t[i:j]
    s=re.sub(r'\(thickness 0\.0994\)(\s*)\(material "3313"\)(\s*)\(epsilon_r 4\.1\)',r'(thickness 0.0764)\1(material "1080")\2(epsilon_r 3.91)',s)
    s=s.replace('(thickness 0.55)','(thickness 0.6)')
    s=re.sub(r'\(thickness 0\.1088\)(\s*)\(material "2116"\)(\s*)\(epsilon_r 4\.16\)',r'(thickness 0.0918)\1(material "3313")\2(epsilon_r 4.1)',s)
    assert s.count('0.0764')==2 and s.count('"3313"')==1 and s.count('(thickness 0.6)')==2; t=t[:i]+s+t[j:]
def zone(uuid,sub):
    global t
    k=t.index(f'(uuid "{uuid}")'); p=t.index('(polygon',k); q=t.index('\n\t\t)',p); b=t[p:q]
    for o,n in sub:
        r=re.compile(r'\(xy '+re.escape(f'{o[0]:g}')+' '+re.escape(f'{o[1]:g}')+r'\)'); assert len(r.findall(b))==1,(o,r.findall(b)); b=r.sub(' '.join(f'(xy {x:g} {y:g})' for x,y in n),b)
    t=t[:p]+b+t[q:]
if a.planes:
    zone('968cb150-6df8-4a25-b43f-d3cb41a2064d',[((146.88,95.88),[(146.925,95.65)]),((145.42,97.34),[(145.42,97.155)]),((157.1,95.88),[(157.33,95.65)]),((145.42,100.175),[(145.42,99.7)]),
      ((145.37,100.225),[(144.95,99.7)]),((145.37,100.59),[(144.95,100.59)]),((145.11,100.85),[(144.95,100.85)])])
    zone('070de1ea-f8cf-4019-ad7c-cb982f771adc',[((144.52,103.45),[(144.38,103.45)]),((144.52,108.7),[(144.38,108.7)])])
if a.dqs0:
    n=0
    def f(m):
        global n
        s=m[0]
        if 'DDR_DQS0_' in s and '"In2.Cu"' in s: 
            near=re.search(r'(110\.08|109\.189)',s) and 'DQS0_P' in s and '155.4394' not in s   # beside SDC0: 0.214 mm centre to centre
            n+=1; s=re.sub(r'\(width [\d.]+\)',f'(width {0.1 if near else a.dqs0:g})',s)
        return s
    t=re.sub(r'\n\t\(segment\n.*?\n\t\)',f,t,flags=re.S); print('dqs0 segments',n)
open(a.o,'w').write(t)
