import re,sys,math; import numpy as np
def R(x,y,z):
    cx,sx,cy,sy,cz,sz=math.cos(x),math.sin(x),math.cos(y),math.sin(y),math.cos(z),math.sin(z)
    return np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])@np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])
runs={}
for l in open(sys.argv[1],errors="replace"):
    m=re.search(r"wheels=(\S+) step=\d+ cage (\S+) (\d+) rot=(\S+) health=(\S+) body=(\S+) (.*)",l)
    if not m: continue
    car,view,t,rot,h,b,rest=m.groups(); r=R(*map(float,rot.split(",")))
    runs.setdefault(car,[]).append((view,int(t),float(h),float(b),{k:r.T@np.array(list(map(float,v.split(",")))) for k,v in (p.split("=") for p in rest.split())}))
for car,rows in runs.items():
    base=rows[0][4]; ref=[k for k in ("bodyshell","interior") if k in base][:1]
    print(car,"rows",len(rows),"health",[(v,t,h,b) for v,t,h,b,_ in rows[::max(1,len(rows)//10)]])
    for view,t,h,b,p in (rows[len(rows)//2],rows[-1]):
        print("  ",view,t,"moved cm:"," ".join(f"{k}={100*np.linalg.norm((p[k]-base[k])):.1f}" for k in base if k in p))
