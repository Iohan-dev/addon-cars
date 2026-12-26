import os; exec(open(os.path.join(os.path.dirname(__file__),"cage.py")).read().split("cs,cf=")[0])
import copy
rng=np.random.default_rng(2)
def test(label,lat,ids,p,r,joints):
    bent=copy.deepcopy(lat); n=bent.nodes; front=n[:,1]>1.5; n[front,1]-=.2*np.clip((n[front,1]-1.5)/.6,0,1)   # front pushed back up to 20 cm, fading at y=1.5
    rear=None
    for lo,hi in ((1.5,1.8),(1.8,2.1),(2.1,2.7)):
        q=np.flatnonzero((p[:,1]>=lo)&(p[:,1]<hi)&(r[:,0]<0x8000)&np.isin(ids,joints)); q=rng.choice(q,min(400,len(q)),replace=False)
        if not len(q): continue
        d=np.array([bent.place(r[i])-lat.place(r[i]) for i in q]); L=100*np.linalg.norm(d,axis=1)
        want=100*.2*np.clip((p[q,1]-1.5)/.6,0,1)
        out=[]
        if label=="FURAI":
            for i in q[:80]:
                e,_=lat.locate(0,p[i].astype(float)); out.append(100*np.linalg.norm(bent.place(e)-lat.place(e)))
        print(f"{label} {lo}-{hi} m ahead: should move {want.mean():.1f} cm, moves {L.mean():.1f} (10-90%: {np.percentile(L,10):.1f}-{np.percentile(L,90):.1f})"+(f", with exact records {np.mean(out):.1f}" if out else ""))
idx={v:k for k,v in names.items()}
for label,folder,stem in (("STOCK",S,"vitello"),("FURAI",D,"dyfurai")):
    lat=Lattice(ReferenceFragment(folder/(stem+".zft"))); ids,p,r=load(folder/(stem+"_hi.zft")); test(label,lat,ids,p,r,list(names))
# joint coverage: how many separate deformable/breakable parts carry the visible mesh
from collections import Counter
for label,folder,stem in (("STOCK",S,"vitello"),("FURAI",D,"dyfurai")):
    ids,p,r=load(folder/(stem+"_hi.zft")); c=Counter(names[i] for i in ids.tolist()); print(label,len(c),"joints carry mesh; largest",[(k,f"{100*v/len(ids):.0f}%") for k,v in c.most_common(6)])
