"""Lets the game's own liveries and wraps show on a car of ours (E087): liverymap.py PROJECT.vehicle [OUT.vehicle]
Reads a Vehicle Forge project and its model, writes both again (default: PROJECT itself and livery.glb beside it) with two more sets of picture coordinates on every painted surface.

The game lays a livery over a body by a second set of coordinates (stream 30), a wrap by a third (stream 31). A new body has none, so nothing shows although the workshop sells them.
On the stock Vitello both sets are almost plain views of the car: from above, from each side, from ahead and from behind, each with a place of its own on the picture (fitted on
its near model, 49,391 painted triangles). This tool cuts our painted surfaces into the same five views and gives each the same place, so a livery drawn for the donor lands where its maker meant it.
Idea to give an added body such coordinates: CarsVIMod by Lqpv. The figures and the code are our own."""
import json, struct, sys
from pathlib import Path

import numpy as np

import locations                                        # noqa: F401, paths of Vehicle Forge

PAINT = 0, 1, 5, 59, 60, 61, 62
VIEWS = "top", "left", "right", "front", "rear"
# picture = (right, ahead, up, 1) @ matrix, per view: livery (stream 30), wrap (stream 31); then the livery's own field on the picture
LIVERY = {"top": ((0, -.166, .02, .443), (-.165, 0, 0, .637)), "left": ((0, -.18, 0, .402), (-.091, 0, -.195, .846)), "right": ((0, -.18, 0, .402), (-.091, 0, .195, .431)),
          "front": ((-.2, 0, 0, .25), (0, 0, -.17, .056)), "rear": ((.17, 0, 0, .74), (0, 0, -.16, .13))}
WRAP = {"top": ((0, -.146, .029, .465), (-.144, 0, 0, .75)), "left": ((0, -.154, 0, .436), (-.016, 0, -.17, .922)), "right": ((0, -.154, 0, .436), (-.016, 0, .17, .578)),
        "front": ((0, 0, .176, .035), (-.155, 0, 0, .75)), "rear": ((0, 0, -.149, .953), (-.136, 0, 0, .75))}
FIELD = {"top": (.03, .49, .83, .79), "left": (.02, .785, .94, .995), "right": (.02, .28, .94, .495), "front": (.02, .003, .48, .15), "rear": (.55, .003, .93, .26)}
BEHIND = .078                                           # the side's rear part (behind the door, and the sill) lies this much further along the picture
OFF = 0., 1.                                            # where the game puts everything that shows no livery


def welded(points, step=.001):
    return np.unique(np.round(points/step).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)


def views(corners, rounds=8, island=.012):
    """the view of each triangle (index into VIEWS) from its corners in car space: by the way it faces, evened out over its neighbours, without islands below `island` m2"""
    n = np.cross(corners[:, 1]-corners[:, 0], corners[:, 2]-corners[:, 0]); area = np.linalg.norm(n, axis=1)/2; n = np.abs(n/np.maximum(2*area, 1e-12)[:, None]); mid = corners.mean(1); k = len(corners)
    score = np.zeros((k, 5)); score[:, 0] = n[:, 2]; score[np.arange(k), np.where(mid[:, 0] < 0, 1, 2)] = 1.33*n[:, 0]
    score[:, 3] = np.where(mid[:, 1] > 1.5, 1.33*n[:, 1], 0); score[:, 4] = np.where(mid[:, 1] < -1.5, 1.33*n[:, 1], 0)
    at = welded(corners.reshape(-1, 3)).reshape(-1, 3); size = at.max()+1; w = area+1e-9; total = np.bincount(at.ravel(), np.repeat(w, 3), size)
    for _ in range(rounds):
        s = np.stack([np.bincount(at.ravel(), np.repeat(w*score[:, j], 3), size)/total for j in range(5)], 1); score = .5*score+.5*s[at].mean(1)
    view = score.argmax(1)
    for _ in range(4):                                  # islands go to the view most of their edge touches
        label = np.arange(size*5).reshape(size, 5); mine = label[at, view[:, None]]; low = np.arange(size*5)
        while True:
            old = low.copy(); m = low[mine].min(1)
            for j in range(3):
                np.minimum.at(low, mine[:, j], m)
            low = low[low]
            if (low == old).all():
                break
        piece = low[mine[:, 0]]; big = np.bincount(piece, area, size*5); small = big[piece] < island
        if not small.any():
            break
        votes = np.stack([np.bincount(at[~small].ravel(), np.repeat(w[~small]*(view[~small] == j), 3), size) for j in range(5)], 1); per = np.zeros((size*5, 5))
        np.add.at(per, piece[small], votes[at[small]].sum(1)); best = per[piece]; move = small & (best.sum(1) > 0)
        if not move.any():
            break
        view[move] = best[move].argmax(1)
    return view, area


def coordinates(points, view, behind, table, field=None):
    out = np.zeros((len(points), 2)); X = np.c_[points, np.ones(len(points))]
    for j, name in enumerate(VIEWS):
        k = view == j; uv = X[k]@np.array(table[name]).T
        if field:
            uv[:, 0] += np.where(behind[k], BEHIND, 0)*(name in ("left", "right")); a, b, c, d = field[name]; uv = np.clip(uv, (a, b), (c, d))
        out[k] = uv
    return out


class Model:
    """a .glb that gets more data at its end"""
    def __init__(self, path):
        d = Path(path).read_bytes(); n, = struct.unpack_from("<I", d, 12); self.doc = json.loads(d[20:20+n]); size, = struct.unpack_from("<I", d, 20+n); self.blob = bytearray(d[28+n:28+n+size])

    def add(self, rows, kind, target=34962):
        self.blob += b"\0"*(-len(self.blob) % 4); a = rows.astype("<u4" if kind == "SCALAR" and target == 34963 else "<f4"); at = len(self.blob); self.blob += a.tobytes(); views, access = self.doc["bufferViews"], self.doc["accessors"]
        views.append(dict(buffer=0, byteOffset=at, byteLength=a.nbytes, target=target)); access.append(dict(bufferView=len(views)-1, componentType=5125 if target == 34963 else 5126, count=len(a), type=kind))
        if kind == "VEC3":
            access[-1].update(min=a.min(0).tolist(), max=a.max(0).tolist())
        return len(access)-1

    def write(self, path):
        self.blob += b"\0"*(-len(self.blob) % 4); self.doc["buffers"][0]["byteLength"] = len(self.blob); text = json.dumps(self.doc, separators=(",", ":")).encode(); text += b" "*(-len(text) % 4)
        Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28+len(text)+len(self.blob))+struct.pack("<I4s", len(text), b"JSON")+text+struct.pack("<I4s", len(self.blob), b"BIN\0")+self.blob)


def convert(project, out):
    from complex_drawable import scene_instances
    from glb_geometry import read_geometry_source, rows
    from light_assignments import fingerprint
    from panels import assignments
    from reference_data import reference
    from vehicle_scene import point
    p = json.loads(project.read_text()); src = project.parent/p["source"]; config, fit = p["config"], p["fit"]; doc, blob = read_geometry_source(src); had = config.get("lighting", {}).get("source")
    if had and had != fingerprint(doc, blob):
        raise SystemExit("FAIL the lamp settings belong to another model: write the project again first")
    ref = reference(p["template"]+"_hi.zft")[1]; placed = scene_instances(doc, config, ref, with_nodes=True); role = assignments(doc, config, placed); numbers = fit.get("native_parts", {}); model = Model(src); take = []
    if any("TEXCOORD_2" in q["attributes"] or "TEXCOORD_3" in q["attributes"] for m in doc["meshes"] for q in m["primitives"]):
        raise SystemExit("FAIL the model already has a third or fourth set of picture coordinates")
    users = [n["mesh"] for n in doc["nodes"] if "mesh" in n]
    for node, m, corner in placed:
        for i, q in enumerate(doc["meshes"][doc["nodes"][node]["mesh"]]["primitives"]):
            if not corner and numbers.get(doc["materials"][q["material"]].get("name", ""), -1) in PAINT:
                if users.count(doc["nodes"][node]["mesh"]) > 1:
                    raise SystemExit(f"FAIL {doc['nodes'][node].get('name')}: a painted surface is used twice; make the copies single")
                v = np.array(rows(doc, blob, q["attributes"]["POSITION"], "VEC3", (5126,))); v = np.array([point(m, x) for x in v.tolist()])[:, [0, 2, 1]]*[1, -1, 1]
                t = np.array(rows(doc, blob, q["indices"], "SCALAR", (5121, 5123, 5125))).reshape(-1, 3) if "indices" in q else np.arange(len(v)).reshape(-1, 3); take.append((node, i, v, t))
    if not take:
        raise SystemExit("no painted surface: nothing to do")
    view, area = views(np.concatenate([v[t] for *_, v, t in take])); door = [(n, i) for n, i, *_ in take if (role.get((n, i)) or "").startswith("door")]
    ahead = max((v[:, 1].max() for n, i, v, _ in take if (n, i) in door), default=-.3); k = 0; made = 0
    for node, i, v, t in take:
        w = view[k:k+len(t)]; k += len(t); back = np.zeros(len(t), bool) if (node, i) in door else v[t].mean(1)[:, 1] < ahead; key = w*2+back
        used, index = np.unique(np.c_[t.ravel(), np.repeat(key, 3)], axis=0, return_inverse=True); old, kind = used.T; made += len(used)-len(v); q = model.doc["meshes"][doc["nodes"][node]["mesh"]]["primitives"][i]
        for name, a in list(q["attributes"].items()):
            shape = doc["accessors"][a]["type"]; q["attributes"][name] = model.add(np.array(rows(doc, blob, a, shape, (5126,)))[old], shape)
        q["indices"] = model.add(index.reshape(-1), "SCALAR", 34963); q["attributes"]["TEXCOORD_2"] = model.add(coordinates(v[old], kind//2, kind % 2 == 1, LIVERY, FIELD), "VEC2")
        q["attributes"]["TEXCOORD_3"] = model.add(coordinates(v[old], kind//2, None, WRAP), "VEC2"); q["attributes"]["_VIEW"] = model.add(kind.astype(float), "SCALAR")
    mine = {(doc["nodes"][n]["mesh"], i) for n, i, *_ in take}; blank = {}
    for a, mesh in enumerate(model.doc["meshes"]):       # everything else says plainly that it shows none
        for i, q in enumerate(mesh["primitives"]):
            if (a, i) not in mine:
                n = doc["accessors"][q["attributes"]["POSITION"]]["count"]; blank[n] = blank[n] if n in blank else model.add(np.tile(OFF, (n, 1)), "VEC2"); q["attributes"]["TEXCOORD_2"] = q["attributes"]["TEXCOORD_3"] = blank[n]
    glb = out.parent/("livery.glb" if out == project else out.stem+".glb"); model.write(glb); p["source"] = glb.name
    if had:
        config["lighting"]["source"] = fingerprint(*read_geometry_source(glb))
    out.write_text(json.dumps(p, indent=1)+"\n"); share = np.bincount(view, area, 5)/area.sum()
    print(f"liveries: {len(take)} painted surfaces, {area.sum():.1f} m2: "+", ".join(f"{n} {100*s:.0f} %" for n, s in zip(VIEWS, share))+f"; {made} corners more at the seams")


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    convert(Path(sys.argv[1]), Path(sys.argv[-1]))
