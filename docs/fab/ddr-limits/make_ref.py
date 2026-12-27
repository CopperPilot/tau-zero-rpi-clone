"""make_ref.py SRC_DIR DST_WORKSPACE BASE_SPEC: the reference board as a rea workspace, nets renamed to our names.
Geometry, zones and stackup are byte-for-byte those of the reference file."""
import re,sys,shutil,yaml
from pathlib import Path
src,dst,spec=Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3])
t=(src/'H616_devboard.kicad_pcb').read_text()
m={}
for i in range(16): m[f'DQ{i}']=f'DDR_DQ{i}'; m[f'SA{i}']=f'DDR_A{i}'
for i in range(3): m[f'SBA{i}']=f'DDR_BA{i}'
for i in range(2):
    m[f'SDQM{i}']=f'DDR_DM{i}'; m[f'SDQS{i}P']=f'DDR_DQS{i}_P'; m[f'SDQS{i}N']=f'DDR_DQS{i}_N'
m.update(SCKP='DDR_CK_P',SCKN='DDR_CK_N',SRAS='DDR_RAS_N',SCAS='DDR_CAS_N',SWE='DDR_WE_N',SCS0='DDR_CS_N',SCKE0='DDR_CKE',
 SODT0='DDR_ODT',SRST='DDR_RST_N',SVREF='DDR_VREF',SCS1='DDR_CS1',SCKE1='DDR_CKE1',SODT1='DDR_ODT1')
n=0
for a,b in m.items():
    t,k=re.subn(rf'"/DRAM/{a}"',f'"/{b}"',t); n+=k
    assert k,a
(dst/'hardware').mkdir(parents=True,exist_ok=True);(dst/'rea').mkdir(exist_ok=True)
N='tau-zero-rpi-clone'
(dst/'hardware'/f'{N}.kicad_pcb').write_text(t)
shutil.copy(src/'H616_devboard.kicad_pro',dst/'hardware'/f'{N}.kicad_pro'); shutil.copy(src/'H616_devboard.kicad_dru',dst/'hardware'/f'{N}.kicad_dru')
s=yaml.safe_load(spec.read_text())
keep=[g for g in s['electrical']['high_speed'] if g['name'].startswith('DDR')]
for g in keep:
    if g['name']=='DDR_CA': g['nets']+=['DDR_CS1','DDR_CKE1','DDR_ODT1']
s['electrical']['high_speed']=keep
(dst/'rea'/'spec.yaml').write_text(yaml.safe_dump(s,allow_unicode=True,sort_keys=False)); print('renamed',n)
