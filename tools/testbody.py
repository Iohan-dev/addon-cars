"""Writes a primitive car body in the agreed layout of newcar.py: the smallest complete example, and the test of the build chain.
  testbody.py DIR DONOR [NAME [BELT ROOF]]   DIR/body.glb and DIR/car.toml (NAME: 7 letters or more, default boxcar1), sized after the stock car DONOR.
BELT, ROOF: lower edge of the windows and top of the roof in metres above the axles. Left out, they are taken from the donor: windows a little below its own,
roof under the top of its damage cage, and both lids where the donor's cage for them can hold them.
Everything is made of flat grids of 6 cm, so it can dent. Places come from the donor's joints. Coordinates here: x right, y ahead, z up, metres."""
import json, os, struct, subprocess, sys
from pathlib import Path

import numpy as np

import locations  # also puts Vehicle Forge's modules on the path

STEP = .06
MATERIALS = {  # name -> colour, metallic, roughness; a leading pNN is the donor's part number (MAT-004)
    "p0 paint": (.5, .05, .04, .3, .4), "p1 lid": (.5, .05, .04, .3, .4), "p5 lid": (.5, .05, .04, .3, .4), "p9 black": (.02, .02, .02, 0, .8),
    "p44 cabin": (.05, .05, .05, 0, .7), "p46 seat": (.1, .06, .04, 0, .8), "glass": (.05, .06, .06, 0, .05),
    "lamp white": (.9, .9, .9, 0, .3), "lamp red": (.8, .02, .02, 0, .3), "lamp amber": (.9, .4, .02, 0, .3)}


class Glb:
    def __init__(self):
        self.blob, self.nodes, self.meshes = bytearray(), [], []
        self.doc = dict(asset=dict(version="2.0", generator="testbody.py"), scene=0, scenes=[dict(nodes=[])], accessors=[], bufferViews=[], materials=[
            dict(name=n, pbrMetallicRoughness=dict(baseColorFactor=[r, g, b, .35 if n == "glass" else 1], metallicFactor=m, roughnessFactor=s),
                 **(dict(alphaMode="BLEND") if n == "glass" else {}), **(dict(emissiveFactor=[r, g, b]) if n.startswith("lamp") else {}))
            for n, (r, g, b, m, s) in MATERIALS.items()])

    def data(self, a, kind, code, target, **more):
        self.blob += bytes(-len(self.blob) % 4)
        self.doc["bufferViews"].append(dict(buffer=0, byteOffset=len(self.blob), byteLength=a.nbytes, target=target)); self.blob += a.tobytes()
        self.doc["accessors"].append(dict(bufferView=len(self.doc["bufferViews"])-1, componentType=code, count=len(a), type=kind, **more))
        return len(self.doc["accessors"])-1

    def node(self, name, origin=(0, 0, 0), surfaces=(), turn=None):
        """surfaces: (material, points, triangles); turn: quaternion of the node in glTF axes"""
        n = dict(name=name, translation=gltf(np.array([origin], float))[0].tolist())
        if turn is not None:
            n["rotation"] = list(turn)
        prims = []
        for material, xyz, tri in surfaces:
            if not len(tri):
                continue
            p = gltf(xyz-np.array(origin)); a, b, c = (p[tri[:, k]] for k in range(3)); flat = np.cross(b-a, c-a); normal = np.zeros_like(p)
            for k in range(3):
                np.add.at(normal, tri[:, k], flat)
            normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]
            p, normal = p.astype("<f4"), normal.astype("<f4"); uv = np.ascontiguousarray(p[:, [0, 2]])
            prims.append(dict(material=list(MATERIALS).index(material), indices=self.data(tri.reshape(-1).astype("<u4"), "SCALAR", 5125, 34963), attributes=dict(
                POSITION=self.data(p, "VEC3", 5126, 34962, min=p.min(0).tolist(), max=p.max(0).tolist()),
                NORMAL=self.data(normal, "VEC3", 5126, 34962), TEXCOORD_0=self.data(uv, "VEC2", 5126, 34962))))
        if prims:
            self.doc.setdefault("meshes", []).append(dict(name=name, primitives=prims)); n["mesh"] = len(self.doc["meshes"])-1
        self.doc.setdefault("nodes", []).append(n); self.doc["scenes"][0]["nodes"].append(len(self.doc["nodes"])-1)

    def save(self, path):
        prims = [p for m in self.doc["meshes"] for p in m["primitives"]]; used = sorted({p["material"] for p in prims})  # a material nothing uses is left out, as an exporter does
        self.doc["materials"] = [self.doc["materials"][k] for k in used]
        for p in prims:
            p["material"] = used.index(p["material"])
        self.blob += bytes(-len(self.blob) % 4); self.doc["buffers"] = [dict(byteLength=len(self.blob))]
        j = json.dumps(self.doc, separators=(",", ":")).encode(); j += b" "*(-len(j) % 4)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28+len(j)+len(self.blob))+struct.pack("<I4s", len(j), b"JSON")+j+struct.pack("<I4s", len(self.blob), b"BIN\0")+self.blob)


def gltf(v):
    return np.asarray(v, float)[:, [0, 2, 1]]*[1, 1, -1]


def sheet(at, u, v, out, keep=None):
    """grid over the parameters u and v; at(u, v) -> point; seen from the side of 'out'. keep(u, v) of a cell's middle -> bool"""
    us, vs = (np.linspace(a, b, max(2, int(np.ceil(abs(b-a)/STEP))+1)) for a, b in (u, v))
    xyz = np.array([[at(a, b) for b in vs] for a in us]).reshape(-1, 3); n = len(vs); tri = []
    for i in range(len(us)-1):
        for k in range(n-1):
            if keep is None or keep((us[i]+us[i+1])/2, (vs[k]+vs[k+1])/2):
                a, b, c, d = i*n+k, (i+1)*n+k, (i+1)*n+k+1, i*n+k+1; tri += [(a, b, c), (a, c, d)]
    tri = np.array(tri, int).reshape(-1, 3)
    if len(tri):
        a, b, c = (xyz[tri[:, k]] for k in range(3))
        if (np.cross(b-a, c-a)@np.array(out, float)).sum() < 0:
            tri = tri[:, ::-1]
        used, tri = np.unique(tri, return_inverse=True); xyz, tri = xyz[used], tri.reshape(-1, 3)
    return xyz, tri


def box(lo, hi, faces="xXyYzZ"):
    lo, hi = np.array(lo, float), np.array(hi, float); out = []
    for f in faces:
        k = "xyz".index(f.lower()); a, b = [i for i in range(3) if i != k]; far = f.isupper()
        def at(u, v, k=k, a=a, b=b, far=far):
            p = np.zeros(3); p[k], p[a], p[b] = (hi if far else lo)[k], u, v; return p
        n = np.zeros(3); n[k] = 1 if far else -1; out.append(sheet(at, (lo[a], hi[a]), (lo[b], hi[b]), n))
    return out


def heights(donor, J, axle, lids):
    """(belt, roof) above the axles that suit the donor; lids(belt) gives each lid's points"""
    from fit import load, panel_miss
    from damage_lattice import Lattice
    m = load(locations.DONORS/f"{donor}.zft")[""]; want = .72*(J["window_lf"][2]-axle)
    if m.ptr(0xa0) is None:
        return want, want+.45
    lat = Lattice(m.fragment); body = lat.owners[0]; top = lat.nodes[body[3]:body[3]+body[2], 2].max()-axle-.06
    miss = lambda b: max([panel_miss(m, n, v) or 0 for n, v in lids(b).items()], default=0)
    belt = next((b for b in sorted(np.arange(want-.2, want+.3, .02), key=lambda b: abs(b-want)) if miss(b) < .02), want)
    return belt, min(top, belt+.5)


def make(out, donor, name, waist=None, height=None):
    from reference_data import extract
    r = extract(locations.DONORS/f"{donor}_hi.zft"); J = {b["name"]: np.array(b["pivot"]) for b in r["drawable"]["skeleton"]}
    W = {m["bone"][6:]: np.array(m["centre"]) for m in r["wheel_mounts"]}
    front, rear = W["lf"][1], W["lr"][1]; axle = (W["lf"][2]+W["lr"][2])/2; half = abs(W["lf"][0])+.13; R = .40
    low = axle-.16
    seat = J["seat_dside_f"]; dash = J["steeringwheel"][1]+.18; screen = dash+(.30 if J["door_dside_f"][1] > front else .55); back = seat[1]-.55; nose, tail = max(front+.85, screen+.15) if J["door_dside_f"][1] <= front else screen+.20, rear-.85
    lids = {n: (J[n][1], +1 if J[n][1] < J[n+"_mesh"][1]+1e-9 and J[n][1] > 0 or n == "bonnet" and J[n][1] > 0 else -1) for n in ("bonnet", "boot") if n+"_mesh" in J}
    high = lambda y, belt: axle+.40 if J["door_dside_f"][1] > front and y < back-.42 else belt-.22*max(0, (y-screen)/(nose-screen))**1.5-.04*max(0, (back-y)/(back-tail))  # behind a lorry's cab only the flat frame: its damage cage has nothing higher
    g = Glb(); body = []
    span = {n: ((h+.03, nose-.12) if s > 0 else (tail+.10, h-.03)) for n, (h, s) in lids.items()}
    span = {n: (max(a, screen+.02) if lids[n][1] > 0 else a, b if lids[n][1] > 0 else min(b, back-.25)) for n, (a, b) in span.items()}
    lidw = half-.22
    points = lambda b: {n: np.array([(x, y, high(y, axle+b)) for x in np.linspace(-lidw, lidw, 9) for y in np.linspace(*s, 9)]) for n, s in span.items()}
    if waist is None:
        waist, height = heights(donor, J, axle, points); print(f"heights above the axles: windows from {waist:.2f} m, roof {height:.2f} m")
    belt, roof = axle+waist, axle+(height or waist+.44); top = lambda y: high(y, belt)
    four = "door_dside_r" in J and "door_pside_r" in J; barn = four and J["door_dside_r"][1] < rear; four = four and not barn  # rear doors: a second row behind the front seats, or the two halves of a van's back
    over = J["door_dside_f"][1] > front                                    # a cab above the front wheels
    door = (max(rear+R+.10, back+.02), min(J["door_dside_f"][1], nose-.08 if over else front-R-.06))
    doors = [("", *door)]
    if four:
        post = J["door_dside_r"][1]+.02; back = min(back, J["seat_dside_r"][1]-.55 if "seat_dside_r" in J else back); doors = [("", post, door[1]), ("r", max(rear+R*.4, back+.05), post-.01)]
    arch = lambda y, z: min(np.hypot(y-front, z-axle), np.hypot(y-rear, z-axle)) > R
    inside = lambda y, z: any(a < y < b for _, a, b in doors) and z > low+.10 and arch(y, z)
    for side, x in (("l", -half), ("r", half)):
        at = lambda y, z, x=x: (x, y, low+(z-low)*(top(y)-low)/(belt-low))
        body.append(("p0 paint", *sheet(at, (tail, nose), (low, belt), (x, 0, 0), lambda y, z: arch(y, z) and not inside(y, z))))
        body.append(("p9 black", *sheet(lambda y, z, x=x: (x*.72, y, z), (tail+.05, nose-.05), (low, belt-.25), (x, 0, 0), lambda y, z: not arch(y, z))))
        tilt = lambda y, z, x=x: (x*(.96-.22*(z-belt)/(roof-belt)), y, z)
        for k, a, b in doors:
            panel = sheet(at, (tail, nose), (low, belt), (x, 0, 0), lambda y, z, a=a, b=b: a < y < b and inside(y, z))
            lining = sheet(lambda y, z, x=x: (x*.93, y, z), (a, b), (low+.10, belt), (-x, 0, 0), arch)
            g.node(f"door_{side}{k}", (x*.97, b, axle+.3), [("p0 paint", *panel), ("p44 cabin", *lining)])
            g.node(f"hinge_door_{side}{k}", (x*.97, b, axle+.3))
            g.node(f"window_{side}{k}", (x*.9, (a+b)/2, belt), [("glass", *sheet(tilt, (a+.02, min(b-.02, dash+.12)), (belt, roof-.04), (x, 0, 0)))])
        body.append(("p0 paint", *sheet(tilt, (back-.12, doors[-1][1]), (belt, roof), (x, 0, 0))))
    hole = lambda x, y: back < y < screen or any(a < y < b and abs(x) < lidw for a, b in span.values())
    body.append(("p0 paint", *sheet(lambda x, y: (x, y, top(y)), (-half, half), (tail, nose), (0, 0, 1), lambda x, y: not hole(x, y))))
    body.append(("p9 black", *sheet(lambda x, y: (x, y, low), (-half*.72, half*.72), (tail, nose), (0, 0, -1))))
    body.append(("p0 paint", *sheet(lambda x, z: (x, nose, z), (-half, half), (low, top(nose)), (0, 1, 0))))
    gate = lambda x, z: barn and z > low+.10 and abs(x) < half-.08
    body.append(("p0 paint", *sheet(lambda x, z: (x, tail, z), (-half, half), (low, top(tail)), (0, -1, 0), lambda x, z: not gate(x, z))))
    if barn:
        for side, s in (("l", -1), ("r", 1)):
            at = (s*(half-.08), tail, axle+.3)
            g.node(f"door_{side}r", at, [(m, *sheet(lambda x, z, y=y: (x, y, z), (-half, half), (low, top(tail)), (0, o, 0), lambda x, z, s=s: gate(x, z) and x*s > 0)) for m, y, o in (("p0 paint", tail, -1), ("p9 black", tail+.03, 1))])
            g.node(f"hinge_door_{side}r", at)
    body.append(("p0 paint", *sheet(lambda x, y: (x, y, roof), (-half*.74, half*.74), (back-.12, dash+.10), (0, 0, 1))))
    for s in (("p44 cabin", (-half*.72, back, low+.02), (half*.72, screen, low+.03), "Z"), ("p44 cabin", (-half*.9, dash, seat[2]+.12), (half*.9, screen, belt-.02), "yZ"),
              ("p44 cabin", (-half*.9, back-.02, low+.02), (half*.9, back, belt), "Y")):
        body += [(s[0], *b) for b in box(*s[1:])]
    for n in [n for n in ("seat_dside_f", "seat_pside_f", "seat_dside_r", "seat_pside_r") if n in J]:
        x, y, z = J[n]
        body += [("p46 seat", *b) for b in box((x-.23, y-.18, low+.03), (x+.23, y+.32, z-.10), "xXyYZ")+box((x-.23, y-.34, z-.10), (x+.23, y-.20, z+.52), "xXyYZ")]
    for n, (a, b) in span.items():  # tub under each lid
        body += [("p9 black", *(t[0], t[1][:, ::-1])) for t in box((-lidw, a, low+.12), (lidw, b, top((a+b)/2)-.06), "xXyYz")]
    g.node("body", (0, 0, 0), body)
    glass = lambda y0, z0, y1, z1, w0, w1: (lambda x, t: (x*(w0+(w1-w0)*t/STEP/10), y0+(y1-y0)*t/STEP/10, z0+(z1-z0)*t/STEP/10))
    g.node("windscreen", (0, screen, belt), [("glass", *sheet(glass(screen, belt, dash+.10, roof, 1, .78), (-half*.96, half*.96), (0, STEP*10), (0, 1, 1)))])
    if "windscreen_r" in J:
        g.node("windscreen_r", (0, back, belt), [("glass", *sheet(glass(back-.40, belt-.02, back-.12, roof, .9, .78), (-half*.96, half*.96), (0, STEP*10), (0, -1, 1)))])
    for n, (a, b) in span.items():
        lid = sheet(lambda x, y: (x, y, top(y)+.004), (-lidw+.01, lidw-.01), (a+.01, b-.01), (0, 0, 1)); under = sheet(lambda x, y: (x, y, top(y)-.02), (-lidw+.01, lidw-.01), (a+.01, b-.01), (0, 0, -1))
        h = a if lids[n][1] > 0 else b
        g.node(n, (0, (a+b)/2, top((a+b)/2)), [("p1 lid" if n == "bonnet" else "p5 lid", *lid), ("p9 black", *under)])
        g.node(f"hinge_{n}", (0, h, top(h)), turn=(0, 0, .5**.5, .5**.5))  # the empty's own up axis lies across the car
    for lamp, colour, x, y, dx, z in (("headlight", "white", .75, nose, .22, .0), ("headlight_hi", "white", .45, nose, .16, .0), ("drlight", "white", .60, nose, .5, -.09), ("taillight", "red", .70, tail, .36, .0),
                                      ("brakelight", "red", .38, tail, .16, .0), ("reversinglight", "white", .18, tail, .14, .0), ("indicator_f", "amber", .93, nose, .10, .0), ("indicator_r", "amber", .93, tail, .10, .0)):
        for side, s in (("l", -1), ("r", 1)):
            n = f"{lamp[:-2]}_{side}{lamp[-1]}" if lamp.startswith("ind") else f"{lamp}_{side}"+("f" if lamp == "drlight" else "")
            c = (s*x*half, y+(.012 if y > 0 else -.012), top(y)-.16+z)
            g.node(n, c, [(f"lamp {colour}", *sheet(lambda u, v, c=c: (c[0]+u, c[1], c[2]+v), (-dx/2, dx/2), (-.035, .035), (0, y, 0)))])
    wheel = J["steeringwheel"]; tilt = np.radians(65)/2; t = np.linspace(0, 2*np.pi, 25)[:-1]; ring = []
    for k in range(6):  # a torus in its own plane; its axis is the node's own up axis, turned towards the driver
        p = 2*np.pi*k/6; ring.append(np.c_[(.17+.016*np.cos(p))*np.cos(t), (.17+.016*np.cos(p))*np.sin(t), np.full(24, .016*np.sin(p))])
    xyz = np.concatenate(ring); tri = np.array([f for k in range(6) for i in range(24) for a, b, c, d in [(k*24+i, k*24+(i+1) % 24, (k+1) % 6*24+(i+1) % 24, (k+1) % 6*24+i)] for f in ((a, b, c), (a, c, d))])
    spoke = box((-.16, -.02, -.01), (.16, .02, .01))
    g.node("steeringwheel", wheel, [("p44 cabin", xyz+wheel, tri)]+[("p44 cabin", s[0]+wheel, s[1]) for s in spoke], turn=(np.sin(tilt), 0, 0, np.cos(tilt)))
    try:   # the donor's two dial surfaces at the donor's height, seen between the wheel's rim and its spoke; they may stand above the dashboard
        import dials
        at = dials.donor_dials(donor)[1]["film"][1]; dials.add(g, donor, (wheel[0]-(at[:, 0].min()+at[:, 0].max())/2, dash-.012-at[:, 1].max(), 0))
    except SystemExit as e:
        print("no dials:", e)
    for c in W:
        g.node("wheel_"+c, W[c])
    g.node("seat_l", J["seat_dside_f"]); g.node("seat_r", J["seat_pside_f"])
    if "body_storage" in J and "cargo_volume" in J:   # the empty stands for the joint cargo_volume; body_storage keeps its distance to it
        g.node("storage", J["cargo_volume"])
    out.mkdir(parents=True, exist_ok=True); g.save(out/"body.glb")
    (out/"car.toml").write_text(f'''# Settings of one car, read by newcar.py. Only model, name and donor are required.
model = "{name}"        # small letters and digits, 7 or more; no stock car's name
name = "Box Car"
make = "Test"
year = 2026
donor = "{donor}"
body = "body.glb"

[handling]             # optional; field names and tested ranges: findings/HAN-004-effects.md
# fMass = 1200
''')
    print(out/"body.glb", f"{sum(len(m['primitives']) for m in g.doc['meshes'])} surfaces, {sum(g.doc['accessors'][p['attributes']['POSITION']]['count'] for m in g.doc['meshes'] for p in m['primitives'])} vertices")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    out, donor = Path(sys.argv[1]), sys.argv[2]
    if donor not in ("phoenix", "vitello") and "VF_DONORS" not in os.environ:   # the compiler knows only these two by itself; for any other it needs its patched copy and the donor's facts (newcar.sh does the same)
        out.mkdir(parents=True, exist_ok=True); env = dict(os.environ, VR_FORGE=str(locations.CLONE.with_name("vehicle-forge-any")), VF_DONORS="")
        subprocess.run([sys.executable, "-B", Path(__file__).with_name("donorfacts.py"), out/"donor.json", donor], check=True, stdout=subprocess.DEVNULL, env=env)
        sys.exit(subprocess.run([sys.executable, "-B", *sys.argv], env=env | dict(VF_DONORS=str((out/"donor.json").resolve()))).returncode)
    make(out, donor, (sys.argv+["boxcar1"])[3], *map(float, sys.argv[4:6]))
