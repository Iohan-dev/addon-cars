"""Read-only: where each part index of a stock vehicle fragment sits (bones, bounds, shaders).

Usage: partmap.py phoenix_hi.zft
"""
import sys,struct,json
import numpy as np
import locations
from reference_data import reference
from reference_fragment import ReferenceFragment
from position_buffer import decode_positions
path,ref=reference(sys.argv[1]); f=ReferenceFragment(path); s,g=f.v,f.p
bones={b["index"]:b["name"] for b in ref["drawable"]["skeleton"]}
def ptr(o):return struct.unpack_from("<Q",s,o)[0]-0x50000000
def w(b,o,t="I"):return struct.unpack_from("<"+t,b,o)[0]
draw=f.draw; grp=ptr(draw+16); table=ptr(grp+16)
fam=lambda j:"%08x"%w(s,ptr(table+8*j))
lst=ptr(draw+80); acc={}
for k in range(w(s,lst+8,"H")):
    m=ptr(ptr(lst)+8*k); n=w(s,m+16,"H"); slots=struct.unpack_from(f"<{n}H",s,ptr(m+32))
    for i in range(n):
        geom=ptr(ptr(m+8)+8*i); vb=ptr(geom+8); decl=ptr(vb+64)
        off=w(s,vb+24,"Q")-0x60000000; length=4*w(s,vb+8); count=w(s,decl+312,"Q")>>10
        xyz=decode_positions(g,off,length,count)
        width=s[decl+208+20]
        if width in (1,2):
            st=w(s,decl+80); ids=np.frombuffer(g,"<u"+str(width),count,off+st)
        else: ids=np.zeros(count,int)
        word=w(g,off+4)
        if word&255!=0x26: continue
        at=off+2*(word>>8)
        col=np.frombuffer(g,np.uint8,count*4,at).reshape(-1,4)
        for p in np.unique(col[:,3]):
            sel=col[:,3]==p
            e=acc.setdefault(int(p),dict(n=0,lo=np.full(3,9.),hi=np.full(3,-9.),bones={},shaders=set(),rgb={}))
            e["n"]+=int(sel.sum()); e["lo"]=np.minimum(e["lo"],xyz[sel].min(0)); e["hi"]=np.maximum(e["hi"],xyz[sel].max(0))
            for b in np.unique(ids[sel]): e["bones"][bones.get(int(b),b)]=e["bones"].get(bones.get(int(b),b),0)+int((ids[sel]==b).sum())
            e["shaders"].add(f"{slots[i]}:{fam(slots[i])}")
            r=bytes(col[sel][0,:3]).hex(); e["rgb"][r]=e["rgb"].get(r,0)+1
for p,e in sorted(acc.items()):
    top=sorted(e["bones"].items(),key=lambda x:-x[1])[:3]
    print(p,e["n"],"lo",np.round(e["lo"],2).tolist(),"hi",np.round(e["hi"],2).tolist(),top,sorted(e["shaders"]))
