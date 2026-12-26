"""Cuts the wing's two struts off the body at the height of the engine cover, so that their upper part rises with cover and wing.

In the mod the struts are two plates of the body that pass through slots in the cover (furai_fit.py: COVER). Works on the fitted
output only, on whatever piece of the body fills the box LOW to HIGH. Oriented source units (X right, Y up, Z rear).
"""
import numpy as np

LOW, HIGH = (0.107, -0.41, 1.88), (0.117, 0.25, 2.26)  # the box round the right strut; the left one mirrors it
HEIGHT = 0.115                   # just below the cover's skin at the slots (0.126 to 0.138)


def clip(points, data, faces, height):
    """The faces below and above a level, cut there. Gives points, data, both face lists and the cut's new points."""
    side = points[:, 1]-height
    points, data, extra, below, above = [points], [data], {}, [], []
    base = points[0], data[0]

    def cut(i, j):
        i, j = min(i, j), max(i, j)
        if (i, j) not in extra:
            t = side[i]/(side[i]-side[j]); extra[i, j] = len(base[0])+len(extra)
            points.append((base[0][i]*(1-t)+base[0][j]*t)[None]); data.append((base[1][i]*(1-t)+base[1][j]*t)[None])
        return extra[i, j]

    for f in faces.tolist():
        rings = [], []
        for i, j in zip(f, f[1:]+f[:1]):
            rings[int(side[i] > 0)].append(i)
            if (side[i] > 0) != (side[j] > 0):
                c = cut(i, j); rings[0].append(c); rings[1].append(c)
        for ring, out in zip(rings, (below, above)):
            out += [[ring[0], ring[k], ring[k+1]] for k in range(1, len(ring)-1)]
    return np.concatenate(points), np.concatenate(data), np.array(below), np.array(above), np.arange(len(base[0]), len(base[0])+len(extra))


def cap(points, up):
    """A thin lid over the cut: the outline of its points, seen from above or below."""
    p = np.unique(points.round(5), axis=0); p = p[np.lexsort((p[:, 0], p[:, 2]))]

    def half(rows):
        out = []
        for q in rows:
            while len(out) > 1 and (out[-1][0]-out[-2][0])*(q[2]-out[-2][2])-(out[-1][2]-out[-2][2])*(q[0]-out[-2][0]) <= 0:
                out.pop()
            out.append(q)
        return out[:-1]
    ring = np.array(half(p)+half(p[::-1]))
    faces = np.array([[0, k, k+1] for k in range(1, len(ring)-1)])
    a, b, c = ring[faces[0]]
    if (np.cross(b-a, c-a)[1] > 0) != up:
        faces = faces[:, ::-1]
    return ring, np.tile([0., 1. if up else -1., 0.], (len(ring), 1)), faces


def split(doc, blob, matrix, body, primitive):
    """Moves the upper part of both struts into the node wing_struts. `primitive` appends one glTF primitive (furai_fit)."""
    from glb_geometry import rows
    from vehicle_lighting import array
    prims = doc["meshes"][body["mesh"]]["primitives"]
    turn = matrix[:3, :3]; back = np.linalg.inv(turn).T
    upper, sides = [], []
    for j, prim in enumerate(list(prims)):
        keys = list(prim["attributes"])
        points = np.asarray(array(doc, blob, prim["attributes"]["POSITION"]), float).reshape(-1, 3)@turn.T+matrix[:3, 3]
        faces = np.asarray(array(doc, blob, prim["indices"])).reshape(-1, 3).astype(int); mine = np.zeros(len(faces), bool); caps = []
        for sign in (-1, 1):
            q = points*[sign, 1, 1]; inside = ((q > LOW) & (q < HIGH)).all(1)[faces].all(1)
            if inside.any() and np.ptp(points[faces[inside]][:, :, 1]) > .6:  # not a bolt or a bracket that happens to lie there
                mine |= inside; caps.append(sign)
        if not caps:
            continue
        sides += caps
        rest = [k for k in keys if k != "POSITION"]
        if "NORMAL" not in rest or not set(rest) <= {"NORMAL", "TEXCOORD_0", "TEXCOORD_1"}:
            raise ValueError("the strut has attributes that cannot be cut")
        at = [np.asarray(rows(doc, blob, prim["attributes"][k], doc["accessors"][prim["attributes"][k]]["type"], (5126,)), float) for k in rest]
        widths = np.cumsum([0]+[a.shape[1] for a in at])
        places, data, low, high, new = clip(points, np.concatenate(at, 1), faces[mine], HEIGHT)

        def write(chosen):
            used, index = np.unique(chosen, return_inverse=True)
            part = {k: data[used][:, widths[i]:widths[i+1]] for i, k in enumerate(rest)}
            normal = part["NORMAL"]/np.maximum(np.linalg.norm(part["NORMAL"], axis=1)[:, None], 1e-9)
            return primitive(doc, blob, prim["material"], (places[used]-matrix[:3, 3])@back, normal,
                             part.get("TEXCOORD_0", np.zeros((len(used), 2))), index.reshape(-1), part.get("TEXCOORD_1"))
        prims[j] = write(np.concatenate([faces[~mine], low]))
        upper.append(write(high))
        for sign in caps:
            edge = places[new]; edge = edge[edge[:, 0]*sign > 0]
            for up, target in ((True, prims), (False, upper)):
                p, n, f = cap(edge, up)
                target.append(primitive(doc, blob, prim["material"], (p-matrix[:3, 3])@back, n@turn, np.zeros((len(p), 2)), f.reshape(-1), None))
    if sorted(sides) != [-1, 1]:
        raise ValueError(f"expected the wing's two struts on the body, found {len(sides)}")
    body.setdefault("children", []).append(len(doc["nodes"]))
    doc["nodes"].append(dict(name="wing_struts", mesh=len(doc["meshes"])))
    doc["meshes"].append(dict(name="wing_struts", primitives=upper))
