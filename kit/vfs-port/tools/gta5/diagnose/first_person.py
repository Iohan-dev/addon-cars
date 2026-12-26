import sys,json; sys.path[:0]=["studio","compiler","research","."]; sys.path.insert(0,"../../tools/gta5")
from pathlib import Path
import numpy as np, project
from vehicle_lighting import array
import furai_fit as F
D=Path("../furai-vitello"); doc,blob=project.read_geometry_source(D/"dyfurai.glb"); W=F.world(doc); s=.973
V=[];N=[]
for i,m in W.items():
    n=doc["nodes"][i]
    if "mesh" not in n: continue
    for prim in doc["meshes"][n["mesh"]]["primitives"]:
        mat=doc["materials"][prim["material"]]["name"]
        if "glass" in mat.lower() or "window" in n["name"] or "windscreen" in n["name"]: 
            N_=n["name"]+"|"+mat; continue
        p=array(doc,blob,prim["attributes"]["POSITION"]).reshape(-1,3); p=(np.c_[p,np.ones(len(p))]@m.T)[:,:3]
        q=np.c_[p[:,0]*s,-p[:,2]*s+.1285,p[:,1]*s+.258]
        t=q[array(doc,blob,prim["indices"]).reshape(-1,3)]; V.append(t); N+= [(n["name"],mat)]*len(t)
T=np.concatenate(V); a,e,f=T[:,0],T[:,1]-T[:,0],T[:,2]-T[:,0]
print("nodes",sorted({n for n,_ in N}))
def hit(o,d):
    h=np.cross(d,f); det=(e*h).sum(1); ok=np.abs(det)>1e-12; inv=np.where(ok,1/np.where(ok,det,1),0); S=o-a
    u=(S*h).sum(1)*inv; q=np.cross(S,e); v=(q@d)*inv; t=(q*f).sum(1)*inv; k=np.flatnonzero(ok&(u>=0)&(v>=0)&(u+v<=1)&(t>.03))
    if not len(k): return None
    j=k[t[k].argmin()]; return t[j],N[j]
x,y,z=F.STEER_SHIFT  # the camera keeps its distance to the wheel
cam=np.array([-.180,.117,.577])+[x*s,-z*s,y*s]
print("camera",cam)
for deg in range(20,-31,-2):
    r=np.radians(deg); h=hit(cam,np.array([0,np.cos(r),np.sin(r)])); print(f"{deg:+3} deg", "open" if h is None else f"{h[0]:.2f} m {h[1]}")
print("open angles straight ahead (deg) by camera height, camera x/y unchanged; ground 30 m ahead lies at about -2")
for dz in (0,-.04,-.08,-.12,-.16,-.2):
    for dy in (0,.15,.25):
        c=cam+[0,dy,dz]; o=[d for d in np.arange(-20,20.1,1) if (h:=hit(c,np.array([0,np.cos(np.radians(d)),np.sin(np.radians(d))]))) is None or h[0]>3]
        print(f"height {c[2]:.2f} ahead {c[1]:.2f}: open {min(o) if o else '-'}..{max(o) if o else '-'} n={len(o)}")
