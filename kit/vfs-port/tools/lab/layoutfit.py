"""Would another stock layout keep the legs inside the Furai? Run in the Forge clone: layoutfit.py FURAI_RUN RUN...
FURAI_RUN shows the Furai (view swap = passenger seat, step 0; back = driver's seat, step 1) and gives the hips and the size of the legs.
The other runs show copies of the donor that differ in the layout. The layout and the donor's model place the feet (SEA-003), so each copy's
feet are put into the Furai, the knee is bent as in the copy, and every panel that thigh or calf crosses is counted.
The last column is how many cm of leg lie past the first panel: what one would see poking out."""
import os, re, sys
sys.path[:0] = ["studio", "compiler", "research", "."]; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../gta5"))
from pathlib import Path
import numpy as np, project
from vehicle_lighting import array
import furai_fit as F

S = .973
def car(q): return np.c_[q[:, 0]*S, -q[:, 2]*S+.1285, q[:, 1]*S+.258]  # right, ahead, up from the car's origin

doc, blob = project.read_geometry_source(Path("../furai-vitello/dyfurai.glb")); W = F.world(doc); P, N = [], []
for i, m in W.items():
    n = doc["nodes"][i]
    if n.get("name", "").startswith("seat_"): print("seat joint in the file", n["name"], car(m[:3, 3][None])[0].round(3))
    if "mesh" not in n: continue
    for prim in doc["meshes"][n["mesh"]]["primitives"]:
        p = array(doc, blob, prim["attributes"]["POSITION"]).reshape(-1, 3); q = car((np.c_[p, np.ones(len(p))]@m.T)[:, :3])
        t = q[array(doc, blob, prim["indices"]).reshape(-1, 3)]; k = (t.min(1) < [.95, 1.5, .6]).all(1) & (t.max(1) > [-.95, .2, -.35]).all(1)
        P.append(t[k]); N += [f"{n['name']}|{doc['materials'][prim['material']]['name'][13:]}"]*int(k.sum())
T = np.concatenate(P); N = np.array(N); a, e, f = T[:, 0], T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]; SEAT = np.array([x.startswith("seat") or "wheel" in x for x in N])

def cross(o, g):
    d = g-o; h = np.cross(d, f); det = (e*h).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1/np.where(ok, det, 1), 0); s = o-a
    u = (s*h).sum(1)*inv; q = np.cross(s, e); v = (q@d)*inv; t = (q*f).sum(1)*inv; k = np.flatnonzero(ok & ~SEAT & (u >= 0) & (v >= 0) & (u+v <= 1) & (t > .03) & (t < .97))
    return sorted((float(t[j])*np.linalg.norm(d)*100, N[j]) for j in k)

def runs(name):
    t = (Path(name)/"mods/.pengvin/logs/phoenix-drive.log").read_text(errors="replace"); out = {}
    for m in re.finditer(r"bones=(\S+) step=(\d) speed=\S+ (.*)", t):
        out[m[1], int(m[2])] = {k: np.array([-float(y), float(x), float(z)]) for k, x, y, z in re.findall(r"(\w+)=(-?[\d.]+),(-?[\d.]+),(-?[\d.]+)", m[3])}
    order = dict(re.findall(r"(extra\d?)=(\w+)", (Path(str(name)+".out")).read_text()))
    return {(order[k], s): b for (k, s), b in out.items() if k in order}

def knee(h, ft, tl, cl, k0):
    d = ft-h; D = np.linalg.norm(d); D_ = min(D, tl+cl-1e-3); u = d/D; x = (tl**2-cl**2+D_**2)/(2*D_); r = np.sqrt(max(tl**2-x**2, 0)); w = k0-h; w = w-(w@u)*u
    return h+u*x+w/np.linalg.norm(w)*r

base = runs(sys.argv[1]); own = {s: b for (c, s), b in base.items() if c == "dyfurai"}; rows = [(("dyfurai", s), b, True) for s, b in own.items()]
print({s: {k: b[k].round(3).tolist() for k in ("seat_pside_f", "seat_dside_f", "pelvis")} for s, b in own.items()})
for r in sys.argv[2:]: rows += [(k, b, False) for k, b in runs(r).items()]
for who, st in ((0, "passenger"), (1, "driver")):
    print(f"\n{st}: car, feet (right, ahead, up) left / right, panels crossed, cm past the first panel")
    out = []
    for (c, s), b, real in rows:
        if s != who or who not in own: continue
        o = own[who]; crossed, past, names, far = 0, 0, set(), 0
        for S_, dx in (("l", -.09), ("r", .09)):
            h0 = b["pelvis"]+[dx, 0, 0]; h = o["pelvis"]+[dx, 0, 0]; k0, ft = b[S_+"_calf"], b[S_+"_foot"]
            tl, cl = (np.linalg.norm(o[S_+"_calf"]-h), np.linalg.norm(o[S_+"_foot"]-o[S_+"_calf"])); k = o[S_+"_calf"] if real else knee(h, ft, tl, cl, k0+h-h0)
            far = max(far, np.linalg.norm(ft-h)-tl-cl)
            for p, q, rest in ((h, k, cl), (k, ft, 0)):
                x = cross(p, q)
                if x: crossed += len(x); names |= {n for _, n in x}; past = max(past, np.linalg.norm(q-p)*100-x[0][0]+rest*100)
        out.append((past, crossed, c, b["l_foot"].round(2).tolist(), b["r_foot"].round(2).tolist(), sorted(names)[:4], f"{far*100:.0f} cm too far" if far > 0 else ""))
    for past, n, c, l, r, names, far in sorted(out): print(f"{c:10} {l} {r} {n:3} {past:5.0f}  {names} {far}")
