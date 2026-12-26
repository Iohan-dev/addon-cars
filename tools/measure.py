import sys,json,struct,math; from locations import CLONE, DONORS, GAME
from pathlib import Path
import numpy as np
from reference_fragment import ReferenceFragment
o=DONORS; r=lambda a:[round(float(x),2) for x in a]
for c in ("phoenix","italirsx","thrax","emerus","vitello"):
    e=json.loads((o/(c+".json")).read_text()); B=e["drawable"]["skeleton"]; f=ReferenceFragment(o/(c+"_hi.zft")); v=f.v
    sk=f.ptr(f.draw+24); desc=f.ptr(sk+40); key={struct.unpack_from("<I",v,desc+80*b["index"]+28)[0]:b for b in B}
    print("==",c,"joints",len(B),"wheel radius",[ (w.get("name"),{k:(r(x) if isinstance(x,list) else round(x,3)) for k,x in w.items() if isinstance(x,(float,list))}) for w in e["wheel_mounts"][:3:2]] if e["wheel_mounts"] else "")
    lim=f.ptr(f.draw+144); n=struct.unpack_from("<2I",v,lim+40); at=f.ptr(lim+48)
    for i in range(n[0]):
        a=at+48*i; b=key.get(struct.unpack_from("<I",v,a+32)[0]); q=struct.unpack_from("<8f",v,a)
        if not b: print("   limit for unknown"); continue
        m=np.array(b["bind_matrix"]).reshape(4,4)
        for ax in range(3):
            lo,hi=math.degrees(q[ax]),math.degrees(q[ax+4])
            if abs(lo)+abs(hi)>.01: print("   limit",b["name"].ljust(20),"local","XYZ"[ax],"axis",r(m[ax,:3]),"at",r(b["pivot"]),"range %.0f..%.0f"%(lo,hi))
    try:
        comp=f.ptr(f.ptr(16)+32); print("   collision box",r(struct.unpack_from("<3f",v,comp+32)),r(struct.unpack_from("<3f",v,comp+48)),"parts",struct.unpack_from("<2H",v,comp+152))
        print("   raw",[r(struct.unpack_from("<4f",v,comp+k)) for k in (32,48,64,80,96)])
    except Exception as x: print("   collision?",x)
    d=f.draw; print("   drawable box",[r(struct.unpack_from("<4f",v,d+k)) for k in (32,48,64)])
    bones=[b["name"] for b in B]; print("   ",[x for x in bones if any(k in x for k in("wing","aero","engine","hatch","cover","roof","louv"))][:14])
