"""Passenger leg simulation for the Furai: which panels thigh and calf cross at 12 seat positions.
Run in the Forge clone: legs.py RUN (a lab run with the window view)."""
import os
import sys,re; sys.path[:0]=["studio","compiler","research","."]; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"../gta5"))
from pathlib import Path
import numpy as np, project
from vehicle_lighting import array
import furai_fit as F
D=Path("../furai-vitello"); doc,blob=project.read_geometry_source(D/"dyfurai.glb"); W=F.world(doc); s=.973
P=[];N=[]
for i,m in W.items():
    n=doc["nodes"][i]
    if "mesh" not in n: continue
    for prim in doc["meshes"][n["mesh"]]["primitives"]:
        mat=doc["materials"][prim["material"]]["name"]
        p=array(doc,blob,prim["attributes"]["POSITION"]).reshape(-1,3); p=(np.c_[p,np.ones(len(p))]@m.T)[:,:3]
        q=np.c_[p[:,0]*s,-p[:,2]*s+.1285,p[:,1]*s+.258]; t=q[array(doc,blob,prim["indices"]).reshape(-1,3)]
        lo,hi=t.min(1),t.max(1); k=(lo<[.75,1.3,.55]).all(1)&(hi>[-.1,.2,-.35]).all(1); t=t[k]
        if len(t): P.append(t);N+=[f"{n['name']}|{mat[13:]}"]*len(t)
T=np.concatenate(P);N=np.array(N);print(len(T),"triangles near the passenger")
a,e,f=T[:,0],T[:,1]-T[:,0],T[:,2]-T[:,0]
def cross(o,g):
    d=g-o; h=np.cross(d,f); det=(e*h).sum(1); ok=np.abs(det)>1e-12; inv=np.where(ok,1/np.where(ok,det,1),0); S=o-a
    u=(S*h).sum(1)*inv; q=np.cross(S,e); v=(q@d)*inv; t=(q*f).sum(1)*inv; k=np.flatnonzero(ok&(u>=0)&(v>=0)&(u+v<=1)&(t>0)&(t<1))
    return sorted((round(float(t[j])*np.linalg.norm(d)*100),N[j]) for j in k)
def bones(run,step):
    l=[x for x in open(Path(run)/"mods/.pengvin/logs/phoenix-drive.log") if f"bones=extra step={step} " in x][0]
    return {k:np.array([-float(y),float(x),float(z)]) for k,x,y,z in re.findall(r"(\w+)=(-?[\d.]+),(-?[\d.]+),(-?[\d.]+)",l)}
b=bones(sys.argv[1],1)
def knee(h,ft,side,tl,cl,k0):
    d=ft-h; D=np.linalg.norm(d); D_=min(D,tl+cl-1e-3); u=d/D; x=(tl**2-cl**2+D_**2)/(2*D_); r=np.sqrt(max(tl**2-x**2,0)); w=k0-h; w=w-(w@u)*u; w/=np.linalg.norm(w); return h+u*x+w*r
for S in "lr":
    k,ft=b[S+"_calf"],b[S+"_foot"]; h=b["pelvis"]+[(-.09 if S=="l" else .09),0,0]
    globals()["J"+S]=(h,k,ft,np.linalg.norm(k-h),np.linalg.norm(ft-k)); print(S,"hip",h.round(2),"knee",k.round(2),"foot",ft.round(2),"lengths",[round(x,2) for x in globals()["J"+S][3:]])
for dx in (0,.06,.12,.18):
    for dy in (0,-.08,-.14):
        out=[]
        for S in "lr":
            h,k,ft,tl,cl=globals()["J"+S]; h2=h+[dx,dy,0]; k2=knee(h2,ft,S,tl,cl,k+[dx/2,0,0])
            out.append((S,k2.round(2).tolist(),"thigh",cross(h2,k2),"calf",cross(k2,ft)))
        sh=b["neck"]+[dx,dy,-.05]; side=cross(sh,sh+[.30,0,0]); back=cross(b["pelvis"]+[dx,dy,.2],b["pelvis"]+[dx,dy-.35,.25])
        print(f"dx={dx} dy={dy}",*[f"{o[0]} knee {o[1]} thigh {len(o[3])} calf {len(o[5])}" for o in out],"| side wall",side[:1],"| behind back",back[:2])
        if (dx,dy) in ((0,0),(.12,-.08),(.18,-.14)): print("    ",out)
