import json,sys,re
j=json.load(open(sys.argv[1]))
for v in j['violations']:
  if v['severity']=='error' and v['type'] not in sys.argv[2:]:
    print(v['type'],'|',' || '.join(re.sub(r' on (F|B|In).*','',i['description'])[:70]+f" @{i['pos']['x']:.2f},{i['pos']['y']:.2f}" for i in v['items']))
