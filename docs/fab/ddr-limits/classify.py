"""classify.py GATES.json... : group board.ddr / board.high_speed findings by type."""
import json,re,sys,collections
T=[("plane",r"no solid GND"),("z_se",r"is about .* ohm on"),("z_diff",r"ohm differential"),("z_nocalc",r"impedance cannot"),
("spacing_len",r"closer than 3w"),("spacing_2w",r"under 2w"),("via_count",r"has \d+ vias"),("via_diff",r"via counts in"),
("return_via",r"no GND via within"),("pn_skew",r"P/N skew"),("dq_dqs",r"vs its byte's DQS"),("ca_ck",r"command/address vs CK"),
("dqs_ck",r"DQS vs CK"),("hs_skew",r"skew .*allowed"),("hs_spread",r"lengths spread"),("hs_zse",r"nets miss \d+ ohm"),("hs_plane",r"miss a reference plane"),("unrouted",r"no routed"),]
def cl(m):
    for k,r in T:
        if re.search(r,m): return k
    return "other"
if __name__=="__main__":
  v="-v" in sys.argv
  for f in [a for a in sys.argv[1:] if a!="-v"]:
    d=json.load(open(f)); print("##",f)
    for r in d["results"]:
        c=collections.Counter((x["severity"],cl(x["message"])) for x in r["findings"])
        print(r["id"],"errors",sum(x["severity"]=="error" for x in r["findings"]),"total",len(r["findings"]),{f"{a}:{b}":n for (a,b),n in sorted(c.items())})
        if v:
            for x in sorted(r["findings"],key=lambda x:cl(x["message"])): print("  ",x["severity"][:4],cl(x["message"]),"|",x["message"][:330])
