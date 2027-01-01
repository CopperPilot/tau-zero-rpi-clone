"""The other cases of startup_sim.py, +5V as one point and with the copper of h15f (at U8). Output: one line per case and model. usage: start_cases.py TOOLS"""
import sys; sys.path.insert(0,sys.argv[1]); import startup_sim as s
class Two(s.Spice):
    def run(self,deck,names): d=super().run(s.with_copper(deck),tuple('fb' if x=='five' else x for x in names)); d['five']=d.pop('fb'); return d
a,b=s.Spice(),Two()
for n in s.CASES: print(n,'\n   one point',s.solve(a,n),'\n   copper   ',s.solve(b,n),flush=True)
