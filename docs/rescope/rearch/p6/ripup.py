import subprocess,re,json,shutil,sys,os
WS='/dev/shm/ri'; PCB=WS+'/hardware/tau-zero-rpi-clone.kicad_pcb'
env=dict(os.environ,REA_TAU=WS)
def rea(*a,t=900):
    p=subprocess.run(['/tmp/rea.sh',*a],env=env,capture_output=True,text=True,timeout=t)
    return p.stdout+p.stderr
def summ(out):
    m=[l for l in out.splitlines() if l.startswith('{"routed"') or l.startswith('{"routed')]
    return json.loads(m[-1]) if m else {}
def whys(out):
    w={}
    for l in out.splitlines():
        m=re.match(r'\s+why (\S+): fenced by ([^;]+);',l)
        if m: w[m.group(1)]=[x.strip() for x in re.sub(r'\(\+\d+\)','',m.group(2)).split(',') if x.strip()]
    return w
log=open(WS+'/ripup.log','a')
out=open(WS+'/why0.log').read()
fails=[l.split(': ')[1].split(':')[0].strip() for l in out.splitlines() if l.startswith('FAILED')]
w=whys(out)
print('start fails',fails,file=log,flush=True)
for rnd in range(3):
    progress=False
    for X in list(fails):
        fence=w.get(X,[])[:3]
        shutil.copy(PCB,PCB+'.bak')
        if fence: rea('unroute',PCB,'--nets',','.join(fence))
        a=summ(rea('hs-route',PCB,'--nets',X,'--max-seconds','300'))
        b=summ(rea('hs-route',PCB,'--nets',','.join(fence),'--max-seconds','600')) if fence else {'failed':0}
        ok=a.get('routed',0)>=1 and a.get('failed',1)==0 and b.get('failed',1)==0
        print(rnd,X,'fence',fence,'X',a.get('routed'),a.get('failed'),'fence',b.get('routed'),b.get('failed'),'KEEP' if ok else 'revert',file=log,flush=True)
        if ok: fails.remove(X); progress=True
        else: shutil.copy(PCB+'.bak',PCB)
    if not fails or not progress: break
    # refresh diagnostics for what remains
    o=rea('hs-route',PCB,'--group','DDR','--dry-run','--max-seconds','600',t=1200)
    w.update(whys(o))
print('end fails',fails,file=log,flush=True)
