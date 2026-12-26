import sys; sys.path[:0]=["compiler","research","studio","."]
from pathlib import Path
import numpy as np, os
from reference_fragment import ReferenceFragment
from donor_deformation import rigid_samples
from damage_lattice import Lattice
from reference_data import reference
names={b["index"]:b["name"] for b in reference("vitello_hi.zft")[1]["drawable"]["skeleton"]}
S=Path(os.path.expanduser("~/.cache/donors")); D=Path(os.environ["DIR"])
def load(p):
    s=list(rigid_samples(ReferenceFragment(p),0)); ids,pts,val=(np.concatenate(r) for r in zip(*s))
    return ids,pts,np.stack([(val>>(16*k)&0xffff).astype(int) for k in range(4)],1)
cs,cf=Lattice(ReferenceFragment(S/"vitello.zft")),Lattice(ReferenceFragment(D/"dyfurai.zft"))
print("same cage in both:",np.abs(cs.nodes-cf.nodes).max())
for i,b in enumerate(cs.owners):
    n=cs.nodes[b[3]:b[3]+b[2]]; print(f"body {i:2} {names.get(b[6]):18} parent {names.get(cs.owners[b[7]][6]) if b[7]<len(cs.owners) else '-':14} nodes {b[2]:3} cells {b[4]:3} x {n[:,0].min():.2f}..{n[:,0].max():.2f} y {n[:,1].min():.2f}..{n[:,1].max():.2f} z {n[:,2].min():.2f}..{n[:,2].max():.2f}")
idx={v:k for k,v in names.items()}
ids,p,r=load(D/"dyfurai_hi.zft"); m=ids==idx["chassis"]; p,r=p[m],r[m]
print("furai chassis distinct records",len(np.unique(r,axis=0)),"of",len(r),"bounds",p.min(0).round(2),p.max(0).round(2))
place=lambda R:np.array([cs.place(q) for q in R])
rng=np.random.default_rng(1)
for lo,hi in ((-2.6,-1.8),(-1.8,-1),(-1,0),(0,1),(1,1.8),(1.8,2.8)):
    q=np.flatnonzero((p[:,1]>=lo)&(p[:,1]<hi)); 
    if not len(q): continue
    q=rng.choice(q,min(400,len(q)),replace=False); w=place(r[q]); 
    ex=[cs.locate(0,p[i].astype(float))[1] for i in q[:40]]
    print(f"length {lo:+.1f}..{hi:+.1f}: points {np.median(np.linalg.norm(w-p[q],axis=1))*100:5.1f} cm away, record's y mean {w[:,1].mean():+.2f} vs own {p[q][:,1].mean():+.2f}; best possible in chassis cage: median {np.median(ex)*100:.1f} max {max(ex)*100:.1f} cm")
i2,p2,r2=load(S/"vitello_hi.zft")
for n in ("chassis","bodyshell","bumper_f","wing_lf","headlightcase_lf","headlight_l","taillight_l"):
    k=i2==idx.get(n,-1)
    if k.any(): print("stock",n,k.sum(),"y",p2[k][:,1].min().round(2),p2[k][:,1].max().round(2),"z",p2[k][:,2].min().round(2),p2[k][:,2].max().round(2))
