"""Cuts a trunk lid out of the closed nose of the Furai, with a tub below it.

The donor (Vitello) has its trunk in the nose; the mod's nose is one shell with no lid, so the game's
Open prompt turned a joint that carried nothing. This works on the fitted output only: whatever nose
the Blender file has is cut along OUTLINE, so later edits to it are kept. Oriented source units
(X right, Y up, Z rear).
"""
import numpy as np

# Corners of the lid in plan (x, z), left half mirrored: rear edge just ahead of the windscreen, front
# edge where the nose starts to dive. Clear of the light strips.
CORNERS = ((0.432, -1.471), (0.308, -1.892))
RADIUS = 0.05        # rounding of the corners
ABOVE = -0.2         # only surfaces above this height belong to the skin
ON_PAINT = 0.05      # a surface this near to the paint is part of the skin
GAP = 0.003          # between lid and body
THICK = 0.012        # of the lid
FLOOR = -0.45        # of the tub


def outline(corners=CORNERS, radius=RADIUS, steps=3):
    """Convex outline, counter-clockwise in (x, z), with rounded corners."""
    (bx, bz), (fx, fz) = corners
    ring = np.array([[-fx, fz], [fx, fz], [bx, bz], [-bx, bz]])
    out = []
    for i, p in enumerate(ring):
        a, b = ring[i-1]-p, ring[(i+1) % 4]-p
        a, b = a/np.linalg.norm(a), b/np.linalg.norm(b)
        half = np.arccos(a@b)/2
        centre = p+(a+b)/np.linalg.norm(a+b)*radius/np.sin(half)
        start, stop = p+a*radius/np.tan(half)-centre, p+b*radius/np.tan(half)-centre
        for t in np.linspace(0, 1, steps+1):
            d = start*(1-t)+stop*t
            out.append(centre+d/np.linalg.norm(d)*radius)
    return np.array(out)


def depth(points, ring):
    """Signed distance of plan points to the outline's nearest line, positive inside."""
    a, b = ring, np.roll(ring, -1, 0)
    d = (b-a)/np.linalg.norm(b-a, axis=1)[:, None]
    normal = np.c_[-d[:, 1], d[:, 0]]
    return ((np.asarray(points)[:, None]-a)*normal).sum(2)


def split(points, data, faces, a, b, skin):
    """Cut the skin's triangles along segment a-b (plan). Every triangle edge is cut or not by itself,
    so neighbours stay joined: a triangle with one cut edge is halved, with two it is cut along the line.
    """
    d = (b-a)/np.linalg.norm(b-a)
    plan = points[:, [0, 2]]-a
    side = plan@np.array([-d[1], d[0]])
    side[np.abs(side) < 1e-7] = 0
    along = plan@d
    tri = faces[skin]
    s = side[tri]
    crossing = (s.min(1) < 0) & (s.max(1) > 0) & (along[tri].max(1) > 0) & (along[tri].min(1) < np.linalg.norm(b-a))
    if not crossing.any():
        return points, data, faces, skin
    corner = points[tri[crossing]]
    margin = np.linalg.norm(corner-np.roll(corner, 1, 1), axis=2).max()
    new_points, new_data, seen = [points], [data], {}

    def cut(i, j):
        if side[i]*side[j] >= 0:
            return None
        if tuple(points[i]) > tuple(points[j]):  # same place whichever triangle asks
            i, j = j, i
        t = side[i]/(side[i]-side[j])
        at = along[i]*(1-t)+along[j]*t
        if not -margin < at < np.linalg.norm(b-a)+margin:
            return None
        if (i, j) not in seen:
            seen[i, j] = len(points)+len(seen)
            new_points.append((points[i]*(1-t)+points[j]*t)[None])
            new_data.append((data[i]*(1-t)+data[j]*t)[None])
        return seen[i, j]

    out, flags = [], []
    for f, on in zip(faces.tolist(), skin.tolist()):
        cuts = [cut(f[k], f[(k+1) % 3]) for k in range(3)] if on else [None]*3
        ring = [v for k in range(3) for v in (f[k], cuts[k]) if v is not None]
        if len(ring) == 3:
            pieces = [ring]
        elif len(ring) == 4:  # one cut edge: halve towards the opposite corner
            k = next(i for i, c in enumerate(cuts) if c is not None)
            pieces = [[f[k], cuts[k], f[(k+2) % 3]], [cuts[k], f[(k+1) % 3], f[(k+2) % 3]]]
        else:  # two cut edges: the lone corner, and the quad across the line
            k = next(i for i in range(3) if cuts[i] is None)
            lone, p, q = f[(k+2) % 3], cuts[(k+1) % 3], cuts[(k+2) % 3]
            pieces = [[lone, q, p], [f[k], f[(k+1) % 3], p], [f[k], p, q]]
        out += pieces
        flags += [on]*len(pieces)
    return np.concatenate(new_points), np.concatenate(new_data), np.array(out), np.array(flags)


def upper(points, faces, ring):
    """The outer skin's faces around the outline: facing up, above the hollow."""
    corner = points[faces]
    up = np.cross(corner[:, 1]-corner[:, 0], corner[:, 2]-corner[:, 0])[:, 1] > 0
    lo, hi = ring.min(0)-.15, ring.max(0)+.15
    plan = corner[:, :, [0, 2]]
    return up & (corner[:, :, 1].mean(1) > ABOVE) & (plan.max(1) > lo).all(1) & (plan.min(1) < hi).all(1)


def carve(points, data, faces, ring, skin=None):
    """Cut one surface. Gives points, data, the body's and the lid's faces."""
    skin = upper(points, faces, ring) if skin is None else skin
    for a, b in zip(ring, np.roll(ring, -1, 0)):
        points, data, faces, skin = split(points, data, faces, a, b, skin)
    middle = points[faces].mean(1)[:, [0, 2]]
    lid = skin & (depth(middle, ring).min(1) > 0)
    return points, data, faces[~lid], faces[lid]


def border(points, faces):
    """The one closed loop of open edges, as places in order. Rejects holes and torn cuts."""
    place, index = np.unique(points[faces].reshape(-1, 3).round(6), axis=0, return_inverse=True)
    tri = index.reshape(-1, 3)
    tri = tri[(tri != np.roll(tri, 1, 1)).all(1)]
    edges = {(int(a), int(b)) for t in tri for a, b in zip(t, np.roll(t, -1))}
    open_edges = {a: b for a, b in edges if (b, a) not in edges}
    if len(open_edges) != sum((b, a) not in edges for a, b in edges):
        raise ValueError("The nose cannot be cut cleanly: its cut edge branches")
    start = at = next(iter(open_edges))
    loop = [at]
    while (at := open_edges.get(at)) != start:
        if at is None or len(loop) > len(open_edges):
            raise ValueError("The nose cannot be cut cleanly: its cut edge is not closed")
        loop.append(at)
    if len(loop) != len(open_edges):
        raise ValueError("The nose cannot be cut cleanly: there is a hole inside the lid")
    return place[loop]


def shrink(points, normals, ring, gap=GAP):
    """Move a lid's border in by the gap, along its own surface."""
    points = points.copy()
    a, b = ring, np.roll(ring, -1, 0)
    along = (b-a)/np.linalg.norm(b-a, axis=1)[:, None]
    inward = np.c_[-along[:, 1], along[:, 0]]
    for _ in range(4):  # a point at a corner has two lines to clear
        d = depth(points[:, [0, 2]], ring)
        step = inward[d.argmin(1)]*np.clip(gap-d.min(1), 0, gap)[:, None]
        slope = -(normals[:, 0]*step[:, 0]+normals[:, 2]*step[:, 1])/np.maximum(normals[:, 1], .3)
        points += np.c_[step[:, 0], slope, step[:, 1]]
    return points


def kept(moved, faces):
    """Faces that survive the shrinking: slivers thinner than the gap fold flat or over."""
    t = moved[faces]
    after = np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])
    return faces[after[:, 1] > np.maximum(.1*np.linalg.norm(after, axis=1), 1e-8)]


def wall(top, bottom):
    """A band between two loops of equal length, its faces to the loops' left; flat shaded."""
    n = len(top)
    a, b = top, np.roll(top, -1, 0)
    c, d = np.roll(bottom, -1, 0), bottom
    points = np.stack([a, b, c, d], 1).reshape(-1, 3)
    normals = np.repeat(np.cross(b-a, d-a), 4, 0)
    normals /= np.maximum(np.linalg.norm(normals, axis=1), 1e-12)[:, None]
    faces = np.arange(4*n).reshape(-1, 4)[:, [0, 1, 2, 0, 2, 3]].reshape(-1, 3)
    return points, normals, faces


def join(parts):
    points, normals, faces, base = [], [], [], 0
    for p, n, f in parts:
        points.append(p); normals.append(n); faces.append(f+base)
        base += len(p)
    return np.concatenate(points), np.concatenate(normals), np.concatenate(faces)


def lid_lining(points, normals, faces, loop):
    """Underside and edge of the lid, given its shrunk surface and that surface's border."""
    used, faces = np.unique(faces, return_inverse=True)
    down = np.array([0, THICK, 0])
    under = points[used]-down, -normals[used], faces.reshape(-1, 3)[:, [0, 2, 1]]
    return join([under, wall(loop-down, loop)])


def tub(loop):
    """Walls from the hole's border down to a flat floor, seen from inside."""
    low = loop.copy()
    low[:, 1] = FLOOR
    up = np.tile([0., 1., 0.], (len(loop)+1, 1))
    n = len(loop)
    fan = np.c_[np.full(n, n), np.arange(n), np.roll(np.arange(n), -1)]
    points = np.r_[low, low.mean(0)[None]]
    if np.cross(points[fan[0, 1]]-points[n], points[fan[0, 2]]-points[n])[1] < 0:
        fan = fan[:, [0, 2, 1]]
    walls = wall(low, loop)
    inward = np.r_[low.mean(0)]-walls[0]
    if (walls[1]*inward)[:, [0, 2]].sum() < 0:
        walls = wall(loop, low)
    return join([walls, (points, up, fan)])


def cut(doc, blob, matrix, body, primitive, material):
    """Move the lid out of the `body` node into a node of its own and add the tub. `primitive` appends
    one glTF primitive (furai_fit); blob is the growing binary chunk."""
    from glb_geometry import rows
    from vehicle_lighting import array
    ring = outline()
    prims = doc["meshes"][body["mesh"]]["primitives"]
    turn = matrix[:3, :3]
    to_world = lambda p: p@turn.T+matrix[:3, 3]
    to_local = lambda p: (p-matrix[:3, 3])@np.linalg.inv(turn).T
    lid, skins = [], []
    paint = max(prims, key=lambda p: doc["accessors"][p["indices"]]["count"]*doc["materials"][p["material"]]["name"].startswith("vehicle_paint"))
    paint = to_world(np.asarray(array(doc, blob, paint["attributes"]["POSITION"]), float))
    for j, prim in enumerate(prims):
        keys = list(prim["attributes"])
        if not set(keys) <= {"POSITION", "NORMAL", "TEXCOORD_0", "TEXCOORD_1"} or "NORMAL" not in keys:
            continue
        at = {k: np.asarray(rows(doc, blob, v, doc["accessors"][v]["type"], (5126,)), float) for k, v in prim["attributes"].items()}
        points = to_world(at["POSITION"])
        rest = [k for k in keys if k != "POSITION"]
        widths = np.cumsum([0]+[at[k].shape[1] for k in rest])
        faces = np.asarray(array(doc, blob, prim["indices"])).reshape(-1, 3).astype(int)
        skin = upper(points, faces, ring)
        middle = points[faces[skin]].mean(1)  # decals lie on the paint; what is below it stays
        skin[skin] = [np.linalg.norm(paint-m, axis=1).min() < ON_PAINT for m in middle]
        if not skin.any():
            continue
        points, data, stay, moved = carve(points, np.concatenate([at[k] for k in rest], 1), faces, ring, skin)
        if not len(moved):
            continue
        world_normals = data[:, widths[rest.index("NORMAL")]:][:, :3]@np.linalg.inv(turn)
        def write(places, chosen):
            used, index = np.unique(chosen, return_inverse=True)
            part = {k: data[used][:, widths[i]:widths[i+1]] for i, k in enumerate(rest)}
            length = np.linalg.norm(part["NORMAL"], axis=1)[:, None]
            part["NORMAL"] = part["NORMAL"]/np.maximum(length, 1e-9)
            return primitive(doc, blob, prim["material"], to_local(places[used]), part["NORMAL"],
                             part.get("TEXCOORD_0", np.zeros((len(used), 2))), index.reshape(-1), part.get("TEXCOORD_1"))
        inner = shrink(points, world_normals, ring)
        top = kept(inner, moved)
        if not len(top):  # only touched by the outline: leave the surface alone
            continue
        lid.append(write(inner, top))
        prims[j] = write(points, stay)
        skins.append((points, world_normals, moved))
    if not skins:
        raise ValueError("no surface left inside the trunk lid's outline")
    points, normals, faces = max(skins, key=lambda s: len(s[2]))  # the paint; decals lie on it
    inner = shrink(points, normals, ring)
    top = kept(inner, faces)
    for (p, n, f), target in ((lid_lining(inner, normals, top, border(inner, top)), lid), (tub(border(points, faces)), prims)):
        target.append(primitive(doc, blob, material, to_local(p), n@turn, np.zeros((len(p), 2)), f.reshape(-1), None))
    body.setdefault("children", []).append(len(doc["nodes"]))
    doc["nodes"].append(dict(name="nose_lid", mesh=len(doc["meshes"])))
    doc["meshes"].append(dict(name="nose_lid", primitives=lid))
    return [len(s[2]) for s in skins]
