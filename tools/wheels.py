import sys,json,struct; from locations import CLONE, DONORS, GAME
from pathlib import Path
import numpy as np
from reference_fragment import ReferenceFragment
o=DONORS
for c in ("phoenix","italirsx","thrax","emerus","vitello"):
    B={b["name"]:b["pivot"] for b in json.loads((o/(c+".json")).read_text())["drawable"]["skeleton"]}
    f=ReferenceFragment(o/(c+".zft")); v=f.v; comp=f.ptr(f.ptr(16)+32); n=struct.unpack_from("<H",v,comp+152)[0]; bo,ma=f.ptr(comp+112),f.ptr(comp+120)
    for w in ("wheel_lf","wheel_lr"):
        best=[]
        for i in range(n):
            if not struct.unpack_from("<Q",v,bo+8*i)[0]: continue
            b=f.ptr(bo+8*i); m=np.frombuffer(bytes(v[ma+64*i:ma+64*i+64]),"<f4").reshape(4,4)[:,:3]
            hi=np.array(struct.unpack_from("<3f",v,b+32)); lo=np.array(struct.unpack_from("<3f",v,b+48)); C=(hi+lo)/2@m[:3]+m[3]
            if np.linalg.norm(C-B[w])<.12: best.append([round(float(x),3) for x in (hi-lo)/2])
        print(c,w,"half size",best)
