import json,sys,re,collections
A,B=[json.load(open(f)) for f in sys.argv[1:3]]
F=lambda j:{(r['id'],f['severity'],f['message']) for r in j['results'] for f in r['findings']}
a,b=F(A),F(B)
for g in('board.ddr','board.high_speed'):
  print(g,'errors',sum(x[0]==g and x[1]=='error' for x in a),'->',sum(x[0]==g and x[1]=='error' for x in b))
sw={'F.Cu':'B.Cu','B.Cu':'F.Cu','In2.Cu':'In3.Cu','In3.Cu':'In2.Cu','In1.Cu':'In4.Cu','In4.Cu':'In1.Cu'}
n=lambda s:re.sub(r'(F|B|In[1-4])\.Cu',lambda m:sw[m.group(0)],s)
an={(g,s,n(m)) for g,s,m in a}
print('ONLY A');[print('  ',x[0][6:],x[1][0],x[2][:230]) for x in sorted(an-b)]
print('ONLY M');[print('  ',x[0][6:],x[1][0],x[2][:230]) for x in sorted(b-an)]
