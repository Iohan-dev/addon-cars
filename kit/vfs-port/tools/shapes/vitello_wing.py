"""A wing of our own for the stock Vitello (E080): curved plank, end plates, two leaning feet. In the game's axes (right, ahead, up), metres.
  python3 vitello_wing.py OUT.glb"""
import json, struct, sys
import numpy as np

def loft(rings, closed=True):
    """skin through rings of equally many points, with caps; corners are not shared, so edges stay sharp"""
    P,N,F=[],[],[]
    def quad(a,b,c,d,out):
        n=np.cross(np.subtract(b,a),np.subtract(c,a)); n=n if np.linalg.norm(n)>1e-12 else np.cross(np.subtract(c,a),np.subtract(d,a)); n=n/max(np.linalg.norm(n),1e-12); q=[a,b,c,d]
        if n@out<0: q=q[::-1]; n=-n
        k=len(P); P.extend(q); N.extend([n]*4); F.extend([(k,k+1,k+2),(k,k+2,k+3)])
    rings=[np.asarray(r,float) for r in rings]; m=len(rings[0])
    for a,b in zip(rings,rings[1:]):
        mid=(a.mean(0)+b.mean(0))/2
        for i in range(m):
            j=(i+1)%m; quad(a[i],a[j],b[j],b[i],(a[i]+a[j]+b[i]+b[j])/4-mid)
    for r,o in (rings[0],rings[0]-rings[1]),(rings[-1],rings[-1]-rings[-2]):
        o=o.mean(0)
        for i in range(m//2-1): quad(r[i],r[i+1],r[m-2-i],r[m-1-i],o)
    return np.array(P),np.array(N),np.array(F)
def section(chord,thick,camber,n=7):
    """points of a wing's cross-section, (ahead, up), nose first, over the top and back below"""
    t=(1-np.cos(np.linspace(0,np.pi,n)))/2; h=thick*(1.8*np.sqrt(t)*(1-t)+.06*np.sin(np.pi*t)+.03); c=camber*4*t*(1-t)
    top=np.c_[-chord*t,h/2-c]; low=np.c_[-chord*t,-h/2-c]
    return np.r_[top,low[::-1]]
UP,BACK=.90,-1.80        # height and front edge of the plank
def plank():
    rings=[]
    for x in np.linspace(-.86,.86,9):
        s=section(.34-.05*(x/.86)**2,.045,.018); a=np.radians(-9); r=np.c_[s[:,0]*np.cos(a)+s[:,1]*np.sin(a),-s[:,0]*np.sin(a)*-1+s[:,1]*np.cos(a)]
        rings.append(np.c_[np.full(len(r),x),BACK-.03*(x/.86)**2+r[:,0],UP-.03*(x/.86)**2+r[:,1]])
    return loft(rings)
def plate(side):
    o=np.array([(.03,.05),(-.10,.075),(-.37,.115),(-.40,.02),(-.36,-.13),(-.06,-.10),(.02,-.04),(.035,.0)])[::-1]
    return loft([np.c_[np.full(8,side*x),BACK+o[:,0],UP-.03+o[:,1]] for x in (.855,.872)])
def foot(side):
    rings=[]
    for t in np.linspace(0,1,5):
        c=.20-.07*t; s=section(c,.022,0,4); y=-1.80-.03*t-.06*t*t; z=.50+(UP-.02-.50)*t
        rings.append(np.c_[side*(.46-.03*t)+s[:,1],y+s[:,0],np.full(len(s),z)])
    return loft(rings)
def join(*b):
    P,N,F,n=[],[],[],0
    for p,q,f in b: P.append(p);N.append(q);F.append(f+n);n+=len(p)
    return map(np.concatenate,(P,N,F))
objs={"wing":[("p0 paint",[plank()]),("p9 black",[plate(-1),plate(1),foot(-1),foot(1)])]}
blob=b"";acc=[];views=[];mats=[];nodes=[];meshes=[]
def put(a,t,kind,tp):
    global blob
    a=np.ascontiguousarray(a); views.append(dict(buffer=0,byteOffset=len(blob),byteLength=a.nbytes)); blob+=a.tobytes(); blob+=bytes(-len(blob)%4)
    acc.append(dict(bufferView=len(views)-1,componentType=tp,count=len(a) if kind!="SCALAR" else a.size,type=kind,**(dict(min=a.min(0).tolist(),max=a.max(0).tolist()) if t else {}))); return len(acc)-1
g=lambda a:(np.asarray(a)[:,[0,2,1]]*[1,1,-1]).astype("<f4")
for n,groups in objs.items():
    pr=[]
    for m,b in groups:
        P,N,F=join(*b)
        if m not in mats: mats.append(m)
        pr.append(dict(attributes=dict(POSITION=put(g(P),1,"VEC3",5126),NORMAL=put(g(N),0,"VEC3",5126)),indices=put(F.astype("<u4").ravel(),0,"SCALAR",5125),material=mats.index(m)))
    meshes.append(dict(primitives=pr)); nodes.append(dict(name=n,mesh=len(meshes)-1))
j=json.dumps(dict(asset=dict(version="2.0"),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=nodes,meshes=meshes,materials=[dict(name=m) for m in mats],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(blob))])).encode(); j+=b" "*(-len(j)%4)
open(sys.argv[1],"wb").write(struct.pack("<III",0x46546c67,2,28+len(j)+len(blob))+struct.pack("<II",len(j),0x4e4f534a)+j+struct.pack("<II",len(blob),0x4e4942)+blob)
