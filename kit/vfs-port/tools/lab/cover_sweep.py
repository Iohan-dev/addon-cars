# Does the cover with the wing meet the fixed body on its way up?  Voxels of 1.5 cm.
import sys; sys.path[:0]=["compiler","research","studio",".",__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),"../gta5")]
import numpy as np
from pathlib import Path
from glb_geometry import read_geometry_source, rows
import furai_fit as F
doc,blob=read_geometry_source(Path("../furai-vitello/dyfurai.glb")); W=F.world(doc)
def cloud(n,i,step=.008):
    out=[]
    for p in doc["meshes"][n["mesh"]]["primitives"]:
        v=np.array(rows(doc,blob,p["attributes"]["POSITION"],"VEC3",(5126,)))@W[i][:3,:3].T+W[i][:3,3]
        f=np.array(rows(doc,blob,p["indices"],"SCALAR",(5121,5123,5125))).reshape(-1,3); t=v[f]
        k=np.ceil(np.linalg.norm(t[:,[1,2,0]]-t,axis=2).max(1)/step).astype(int).clip(1,60)
        for m in np.unique(k):
            q=t[k==m]; a,b=np.meshgrid(range(m+1),range(m+1)); ok=a+b<=m; a,b=a[ok]/m,b[ok]/m
            out.append((q[:,0,None]*(1-a-b)[None,:,None]+q[:,1,None]*a[None,:,None]+q[:,2,None]*b[None,:,None]).reshape(-1,3))
    return np.concatenate(out)
move={"misc_f","wing"}; M=[];S=[];N=[]
for i,n in enumerate(doc["nodes"]):
    if "mesh" not in n or i not in W: continue
    c=cloud(n,i)
    if n["name"] in move: M.append((n["name"],c))
    elif c[:,2].max()>-.3 : c=c[c[:,2]>-.3]; S.append(c); N+= [n["name"]]*len(c)
S=np.concatenate(S); N=np.array(N); h=.015
key=lambda p:(np.floor(p/h).astype(np.int64)+1000)@np.array([1,4096,4096**2])
ks=key(S); o=np.argsort(ks); ks=ks[o]; N=N[o]
P=np.array(F.COVER["hood"]["pivot"])
def rot(p,a):
    # axis -x: tail (+z) rises
    c,s=np.cos(a),np.sin(a); q=p-P; return np.c_[q[:,0],c*q[:,1]+s*q[:,2],-s*q[:,1]+c*q[:,2]]+P
base={}
for deg in (0,1,2,3,5,8,12,20,30,40,50):
    line=[]
    for name,c in M:
        u=np.unique(key(rot(c,np.radians(deg)))); j=np.searchsorted(ks,u).clip(0,len(ks)-1); hit=ks[j]==u
        who,n=np.unique(N[j[hit]],return_counts=True); line.append(f"{name}: {hit.sum()} "+str(dict(sorted(zip(who.tolist(),n.tolist()),key=lambda x:-x[1])[:4])))
    print(deg,"|"," | ".join(line))
