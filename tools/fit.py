"""Does everything that stores a place agree with the skeleton? Read-only.
  fit.py CAR...|all         stock cars from the donor folder
  fit.py --file BASE.zft    a built add-on; _mid and _hi are taken from beside it
  cells     every mesh vertex with a damage cell lies where the cell says (DAM-003)
  parts     every collision part sits where its joint is (COL-001)
  latches   the latch of a lid lies on the other side of the lid than its hinge (DOO-002)
  bonnet    the lid named bonnet covers the engine, the lid named boot does not (DOO-001)"""
import struct, sys
from pathlib import Path
import numpy as np
import stations
from anatomy import joints
from bytemap import CARS, TIERS, TYPES, Map
from checkcar import sections, world
from locations import DONORS

CELL = 33  # vertex channel: cell and three fractions of 16 bits, or 0x8000 | joint


def panel_miss(m, joint, points):
    """How far, in metres, a door's or lid's vertices (middle value) stay outside the donor's cage of that part after the compiler has grown it, as the compiler
    counts it; it refuses more than 0.05. None: the part has no cage. The cage of a saloon's boot is bent like an L, so a flat, low lid lies in its hollow (E030)."""
    from damage_lattice import Lattice
    if m.ptr(0xa0) is None:
        return None
    lat = Lattice(m.fragment); names = [n for n, _ in joints(m)]
    for n in (joint+"_mesh", joint):
        body = [i for i, b in enumerate(lat.owners) if names[b[6]] == n]
        if body:
            lat.cover(names.index(n), points); return float(np.median(lat.locate_many(body[-1], points)[1]))


def load(path):
    out = {}
    for t in TIERS:
        p = path.with_name(path.stem+t+".zft")
        if p.is_file():
            f, v, g = sections(p); out[t] = Map(path.stem+t, v, g); out[t].fragment = f
    return out


def cells(maps):
    """{file: (vertices with a cell, distances in m)}; none for a vehicle without a cage"""
    from damage_lattice import Lattice
    from position_buffer import decode_positions
    if maps[""].ptr(0xa0) is None:
        return {}
    lat, out = Lattice(maps[""].fragment), {}
    corners = lat.nodes[lat.cells].astype(float)
    for t, m in maps.items():
        far, n = [], 0
        for _, kind, count, ch, buffer in stations.surfaces(m.v, m.p):
            if ch.get(CELL, (0, 0))[1] != 8:
                continue
            r = stations.take(m.p, count, ch[CELL], "<u2", 4); n += count; ok = r[:, 0] < len(corners); r = r[ok]
            if not len(r):
                continue
            f = r[:, 1:]/65535; w = np.stack([Lattice.blend(x) for x in np.unique(f, axis=0)])[np.unique(f, axis=0, return_inverse=True)[1].ravel()]
            far.append(np.linalg.norm((w[:, :, None]*corners[r[:, 0]]).sum(1)-decode_positions(m.p, *buffer, count)[ok], axis=1))
        out[t] = n, np.concatenate(far) if far else np.zeros(0)
    return out


def parts(m):
    """[(joint, distance in m, turn)] between the place of each collision part and joint times part pose"""
    from vehicle_scene import affine
    v = m.v; names = [n for n, _ in joints(m)]; s = m.ptr(m.ptr(0x18)+0x18); inverse = m.ptr(s+0x30)
    comp = m.ptr(m.ptr(0x10)+0x20); places = m.ptr(comp+120); out = []
    def matrix(at):
        a = np.eye(4); a[:, :3] = np.frombuffer(v, "<f4", 16, at).reshape(4, 4)[:, :3]; return a
    for i in range(m.groups):
        at = m.ptr(0x20)+112*i; joint = m.u("H", at+16); start, end = m.u("H", at+26), m.u("H", at+28)
        for child in range(start, end):
            k = m.ptr(0x28)+80*child
            pose = np.asarray(affine({"rotation": struct.unpack_from("<4f", v, k)}), dtype=float).T; pose[3, :3] = struct.unpack_from("<3f", v, k+16)
            want, have = pose@np.linalg.inv(matrix(inverse+64*joint)), matrix(places+64*child)
            out.append((names[joint], float(np.linalg.norm(want[3, :3]-have[3, :3])), float(np.abs(want[:3, :3]-have[:3, :3]).max())))
    return out


def latches(maps):
    """[(lid, hinge, latch, ends of its mesh)] along the car, for the lids that have all three"""
    from position_buffer import decode_positions
    m = maps.get("_hi", maps[""]); J = joints(m); names = [n for n, _ in J]; W = world(maps[""]); out = []
    below = {}
    for i, (n, p) in enumerate(J):
        below[i] = n if n in ("boot", "bonnet") else below.get(p)
    y = {"boot": [], "bonnet": []}
    for _, _, n, ch, buffer in stations.surfaces(m.v, m.p, [0]):
        if stations.JOINT in ch:
            j = stations.joint_of(m.p, n, ch); xyz = decode_positions(m.p, *buffer, n)
            for lid in y:
                hit = np.isin(j, [i for i, b in below.items() if b == lid])
                y[lid].append(xyz[hit, 1])
    for lid in y:
        a = np.concatenate(y[lid]) if y[lid] else np.zeros(0)
        if len(a) and lid+"_lock" in names:
            out.append((lid, W[names.index(lid)][1], W[names.index(lid+"_lock")][1], (a.min(), a.max())))
    return out


def main(args):
    if args[0] == "--file":
        jobs = [Path(a) for a in args[1:]]
    else:
        jobs = [DONORS/f"{c}.zft" for c in (CARS+TYPES if args == ["all"] else args)]
    C, P, L, E = [], [], [], []
    for p in jobs:
        maps = load(p); print(p.stem)
        for t, (n, d) in cells(maps).items():
            C.append(((d <= .01).sum(), len(d)))
            if len(d):
                print(f"  cells {t or 'base':5} {n} vertices, {len(d)} with a cell; within 1 mm {100*(d <= .001).mean():.2f} %, within 1 cm {100*(d <= .01).mean():.2f} %, farthest {100*d.max():.1f} cm")
        J = [n for n, _ in joints(maps[""])]; motor = world(maps[""])[J.index("engine")][1] if "engine" in J else None
        for lid, _, _, (a, b) in latches(maps):
            if motor is not None:
                over = a-.3 <= motor <= b+.3; E.append(over == (lid == "bonnet"))
                print(f"  {lid}: {a:.2f} to {b:.2f}, engine at {motor:.2f}{'' if E[-1] else '  NOT AS NAMED'}")
        q = parts(maps[""]); bad = [x for x in q if x[1] > .001 or x[2] > .001]; P.append((len(q)-len(bad), len(q)))
        print(f"  parts {len(q)}, off their joint {len(bad)}", *(f"{n} {100*d:.1f} cm" for n, d, _ in bad[:6]))
        for lid, hinge, latch, (a, b) in latches(maps):
            ok = (hinge-(a+b)/2)*(latch-(a+b)/2) < 0; L.append(ok)
            print(f"  latch {lid}: hinge {hinge:.2f}, latch {latch:.2f}, mesh {a:.2f} to {b:.2f}: {'opposite' if ok else 'SAME SIDE'}")
    c, p = np.array(C).reshape(-1, 2).sum(0), np.array(P).sum(0)
    print(f"{c[0]} of {c[1]} vertices within 1 cm of their cell's place; {p[0]} of {p[1]} parts on their joint; {sum(L)} of {len(L)} latches opposite the hinge; {sum(E)} of {len(E)} lids named after what they cover")


if __name__ == "__main__":
    main(sys.argv[1:])
