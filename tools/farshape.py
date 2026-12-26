"""Makes the coarse far-distance shape of an add-on from its own mesh (experiment E055). Needs Blender for the thinning.
Usage: farshape.py CAR.zft OUT.zdr STOCK [TRIANGLES]
CAR.zft is the add-on's base model file; STOCK the car whose far file serves as the frame, with a name as long as the add-on's
(ownfar.py puts OUT.zdr into a set). TRIANGLES of the finest of the three levels, 600 by default (stock: 360 to 700).
A point's colour is its own (alpha 255), or white with alpha 0, which takes the car's paint. Wheels are drawn as eight-sided discs."""
import math
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import mmh3
import numpy as np

import stations
from anatomy import joints
from brakes import discs
from bytemap import Map
from checkcar import sections
from meshlet_buffer import encode_meshlets
from ownfar import stock_file
from position_buffer import decode_positions, encode_positions
from vertex_attributes import normal_word

PAINTED = {0, 1, 2, 3, 4, 5, 59, 60, 61, 62}  # part numbers that take the paint
MAIN, PHYSICAL, VIRTUAL = 0x476ac73a, 0x60000000, 0x50000000
WHITE, DARK, GLASS = b"\xff\xff\xff\x00", b"\x0f\x0f\x0f\xff", b"\x0a\x0a\x0a\xff"
THIN = """
import bpy, sys
hull, skin, out, *counts = sys.argv[sys.argv.index("--")+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
load = lambda p: (bpy.ops.wm.obj_import(filepath=p, forward_axis="Y", up_axis="Z"), bpy.context.selected_objects[0])[1]
target = load(skin)
for i, n in enumerate(map(int, counts)):
    o = load(hull); bpy.context.view_layer.objects.active = o
    m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = 0.05  # closed, without blocks that meet in one edge only
    m = o.modifiers.new("s", "SMOOTH"); m.factor = 0.5; m.iterations = 4
    m = o.modifiers.new("d", "DECIMATE"); m.use_collapse_triangulate = True
    m = o.modifiers.new("w", "SHRINKWRAP"); m.target = target; m.wrap_method = "NEAREST_SURFACEPOINT"; m.wrap_mode = "ON_SURFACE"
    for m in list(o.modifiers):
        if m.name == "d": m.ratio = min(1, n/sum(len(f.vertices)-2 for f in o.data.polygons))
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    bpy.ops.wm.obj_export(filepath=f"{out}{i}.obj", export_selected_objects=True, forward_axis="Y", up_axis="Z", export_uv=False, export_normals=False, export_materials=False, export_triangulated_mesh=True)
    bpy.data.objects.remove(o)
"""


def triangles(m, vb):
    """the triangles of the surface whose vertex buffer starts at `vb`"""
    d = m.ptr(0x18)
    for level in range(4):
        at = m.ptr(d+0x50+8*level)
        for i in range(m.u("H", at+8) if at is not None else 0):
            x = m.ptr(m.ptr(at)+8*i)
            for j in range(m.u("H", x+0x36)):
                g = m.ptr(m.ptr(x+8)+8*j)
                if m.u("Q", m.ptr(g+8)+0x18)-PHYSICAL != vb:
                    continue
                a = m.u("Q", m.ptr(m.ptr(g+0x40))+0x18)-PHYSICAL; groups, faces, entries = struct.unpack_from("<III", m.p, a); groups &= 0xffff
                word = np.frombuffer(m.p, "<u4", faces, a+12+16*groups); ids = np.frombuffer(m.p, "<u2", entries, a+12+16*groups+4*faces).astype(int)
                first = np.array([struct.unpack_from("<H", m.p, a+12+16*k+4)[0] for k in range(groups)])
                return np.stack([ids[first[word >> 21]+(word >> s & 127)] for s in (0, 7, 14)], 1)
    raise ValueError("no such surface")


def body(path):
    """(points, triangles, kind of each triangle: 0 paint, 1 dark, 2 glass) of the outside of the car"""
    _, v, p = sections(path); m = Map(path.stem, v, p); P, T, K, n = [], [], [], 0
    for _, kind, count, ch, (at, size) in stations.surfaces(v, p, range(4)):
        x = decode_positions(p, at, size, count); t = triangles(m, at)
        if kind == MAIN and struct.unpack_from("<I", p, at+4)[0] & 255 == 0x26:
            part = np.frombuffer(p, "u1", 4*count, at+2*(struct.unpack_from("<I", p, at+4)[0] >> 8)).reshape(-1, 4)[:, 3]
            k = np.where(np.isin(part[t[:, 0]], list(PAINTED)), 0, 1)
        else:
            k = np.full(len(t), 2 if kind == 0xfa9cc069 else 1)
        P.append(x); T.append(t+n); K.append(k); n += count
    return np.concatenate(P), np.concatenate(T), np.concatenate(K)


def grown(full, n):
    """the blocks and their neighbours up to `n` blocks away along every axis"""
    for axis in range(3):
        for _ in range(n):
            full = full | np.roll(full, 1, axis) | np.roll(full, -1, axis)
    return full


def big(solid, share=0.01):
    """without the loose lumps that are smaller than `share` of all blocks"""
    left, keep = set(map(tuple, np.argwhere(solid).tolist())), np.zeros_like(solid); least = share*len(left)
    while left:
        lump = [left.pop()]
        for x, y, z in lump:
            for q in ((x+1, y, z), (x-1, y, z), (x, y+1, z), (x, y-1, z), (x, y, z+1), (x, y, z-1)):
                if q in left:
                    left.remove(q); lump.append(q)
        if len(lump) >= least:
            keep[tuple(np.array(lump).T)] = True
    return keep


def hull(P, T, cell=0.05, gap=3):
    """(points, squares) of the car as a solid of 5 cm blocks: every block that is shut in from all six sides.
    Gaps up to `gap` blocks on both sides are closed: every hole left in the solid costs triangles that no thinning takes away"""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; n = int(max(np.linalg.norm(b-a, axis=1).max(), np.linalg.norm(c-a, axis=1).max())/cell*1.5)+2
    edge = (gap+2)*cell; low = P.min(0)-edge; full = np.zeros(np.ceil((P.max(0)+edge-low)/cell).astype(int)+1, bool)
    for i in range(n+1):  # points spread over every triangle, closer than a block
        for j in range(n+1-i):
            full[tuple(((a+(b-a)*i/n+(c-a)*j/n-low)/cell).astype(int).T)] = True
    solid = np.ones_like(full)
    for axis in range(3):
        solid &= np.maximum.accumulate(full, axis) & np.flip(np.maximum.accumulate(np.flip(full, axis), axis), axis)
    solid = big(~grown(~grown(solid, gap), gap))
    points, squares = {}, []
    for axis in range(3):
        u, w = np.eye(3, dtype=int)[(axis+1) % 3], np.eye(3, dtype=int)[(axis+2) % 3]
        for sign in (1, -1):
            for x in np.argwhere(solid & ~np.roll(solid, -sign, axis)):
                x = x+np.eye(3, dtype=int)[axis]*(sign > 0); q = [x, x+u, x+u+w, x+w][::sign]
                squares.append([points.setdefault(tuple(y), len(points)) for y in q])
    return np.array(list(points))*cell+low, squares


def write_obj(path, P, faces):
    with open(path, "w") as f:
        f.writelines(f"v {x:.5f} {y:.5f} {z:.5f}\n" for x, y, z in P); f.writelines("f "+" ".join(str(i+1) for i in q)+"\n" for q in faces)


def read_obj(path):
    rows = [line.split() for line in open(path)]
    return np.array([list(map(float, r[1:4])) for r in rows if r[:1] == ["v"]]), np.array([[int(x.split("/")[0])-1 for x in r[1:4]] for r in rows if r[:1] == ["f"]])


def made_of(P, T, skin, K):
    """what most of the car's surface near each triangle is made of"""
    middle = skin.mean(1); size = np.linalg.norm(np.cross(skin[:, 1]-skin[:, 0], skin[:, 2]-skin[:, 0]), axis=1); weight = np.array([[2, 1, 2][k] for k in K])*size
    near = (np.argsort(((middle-x)**2).sum(1))[:12] for x in P[T].mean(1))
    return np.array([np.bincount(K[i], weight[i], 3).argmax() for i in near])


def wheel(centre, width, radius, sides=8):
    out = 1 if centre[0] > 0 else -1; x = (centre[0]+out*width/2, centre[0]-out*width/2)
    ring = [(centre[1]+radius*math.cos(a), centre[2]+radius*math.sin(a)) for a in (2*math.pi*(i+0.5)/sides for i in range(sides))]
    P = [(e, y, z) for e in x for y, z in ring]
    T = [(0, i+1, i+2) for i in range(sides-2)]+[t for i in range(sides) for j in [(i+1) % sides] for t in ((i, i+sides, j), (j, i+sides, j+sides))]
    c = np.array([0, *centre[1:]]); mid = np.array([centre[0], *centre[1:]]); P = np.array(P)
    T = [t if np.dot(np.cross(P[t[1]]-P[t[0]], P[t[2]]-P[t[0]]), P[list(t)].mean(0)-mid) > 0 else (t[0], t[2], t[1]) for t in T]
    return P, np.array(T)


def flat(P, T, K):
    """each triangle with its own three points, its normal and its colour"""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]; n = np.cross(b-a, c-a); size = np.linalg.norm(n, axis=1); ok = size > 1e-8
    n = (n[ok].T/size[ok]).T; pts = np.stack([a, b, c], 1)[ok].reshape(-1, 3)
    return pts, np.repeat(n, 3, 0), np.repeat(K[ok], 3), np.arange(len(pts))


def main():
    path, out, stock, count = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], int((sys.argv[4:] or [600])[0])
    P, T, K = body(path)
    with tempfile.TemporaryDirectory() as d:
        write_obj(f"{d}/hull.obj", *hull(P, T)); write_obj(f"{d}/skin.obj", P, T); Path(f"{d}/thin.py").write_text(THIN)
        subprocess.run(["blender", "--factory-startup", "-noaudio", "-b", "--python-exit-code", "1", "-P", f"{d}/thin.py", "--", f"{d}/hull.obj", f"{d}/skin.obj", f"{d}/out", *map(str, (count, count//2, count//4))], check=True, capture_output=True)
        levels = [(p, t, made_of(p, t, P[T], K)) for p, t in (read_obj(f"{d}/out{i}.obj") for i in range(3))]
    f, _, _ = sections(path); rims = sorted((d for d in discs(f) if d[2] > 0.2), key=lambda d: -d[2]); four = {}
    for c, w, r in rims:
        four.setdefault((c[0] > 0, c[1] > 0), (c, w, r))
    frame = bytearray(stock_file(stock)); virtual, physical = (x & ~15 for x in struct.unpack_from("<II", frame, 8)); v, g = bytearray(frame[16:16+virtual]), frame[16+virtual:]
    ptr = lambda a: struct.unpack_from("<Q", v, a)[0]-VIRTUAL
    new = bytearray(); box = []
    for level, (P, T, K) in enumerate(levels):
        for c, w, r in four.values():
            wp, wt = wheel(c, w, r); T = np.concatenate([T, wt+len(P)]); P = np.concatenate([P, wp]); K = np.concatenate([K, np.ones(len(wt), int)])
        pts, normals, kinds, index = flat(P, T, K); n = len(pts)
        model = ptr(ptr(ptr(0x50+8*level))); geometry = ptr(ptr(model+8)); vb, holder = ptr(geometry+8), ptr(geometry+0x40); ib, layout = ptr(holder), ptr(vb+0x40)
        old = struct.unpack_from("<Q", v, vb+0x18)[0]-PHYSICAL; head = bytearray(g[old:old+128]); quant, places = encode_positions(pts); head[96:128] = quant
        colours = b"".join((WHITE, DARK, GLASS)[k] for k in kinds); shades = b"".join(struct.pack("<I", normal_word(tuple(x), 0)) for x in normals)
        at = [128, 128+8*n+4*n, 128+8*n]  # places, colours, normals: the order of the slots in the head
        for slot, (start, form) in enumerate(zip(at, (0x42, 0x26, 0x21))):
            assert struct.unpack_from("<I", head, 4*slot)[0] & 255 == form; struct.pack_into("<I", head, 4*slot, start//2 << 8 | form)
        struct.pack_into("<I", v, layout+4*4, at[2]); struct.pack_into("<I", v, layout+4*24, at[1]); key, = struct.unpack_from("<Q", v, layout+312); struct.pack_into("<Q", v, layout+312, n << 10 | key & 1023)
        vertices, faces = bytes(head)+places+shades+colours, encode_meshlets([tuple(x) for x in pts], index.tolist())
        for buffer, data in ((vb, vertices), (ib, faces)):
            new.extend(bytes(-len(new) % 128)); struct.pack_into("<I", v, buffer+8, len(data)//4); struct.pack_into("<Q", v, buffer+0x18, PHYSICAL+len(new)); new.extend(data)
        groups, tris, entries = struct.unpack_from("<III", faces); struct.pack_into("<HHI", v, holder+8, groups & 65535, tris, entries << 8 | v[holder+12])
        struct.pack_into("<Q", v, geometry+48, mmh3.hash64(vertices+faces, signed=False)[0])
        lo, hi = pts.min(0), pts.max(0); box.append((lo, hi)); struct.pack_into("<8f", v, ptr(model+0x18), *lo, lo[0], *hi, hi[0])
        print(f"level {level}: {tris} triangles, {n} points, {int((kinds == 0).sum()//3)} painted")
    lo, hi = np.min([b[0] for b in box], 0), np.max([b[1] for b in box], 0); mid = (lo+hi)/2
    struct.pack_into("<4f", v, 0x20, *mid, float(np.linalg.norm(hi-mid))); struct.pack_into("<3f", v, 0x30, *lo); struct.pack_into("<3f", v, 0x40, *hi)
    new.extend(bytes(-len(new) % 16)); assert len(new) < 1 << 28
    out.write_bytes(bytes(frame[:8])+struct.pack("<II", virtual | frame[8] & 15, len(new) | frame[12] & 15)+bytes(v)+bytes(new))
    print(f"{out.name}: {out.stat().st_size} bytes, box", np.round(hi-lo, 2).tolist(), "wheels", len(four))


if __name__ == "__main__":
    main()
