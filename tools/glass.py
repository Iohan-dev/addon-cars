"""Breakable windows of a vehicle model (table at 0xf0 of the root, "HWGV"). Read-only.
  glass.py CAR... | --model FILE.zft    per window: joint, size of its crack map, how well the map is explained by the pane's own outline
A record ("CWGV"): 4x4 matrix from the car's axes to (column, row, distance from the pane), key = number of the collision part, 12 bytes on; mesh section
of the pane, columns, rows, length of the map; two distances lo and hi in metres, kind (1 door glass, 2 screens), tiling of the crack texture.
The map holds one byte per cell: the distance inwards from the edge of the pane, lo = 0 and hi = 255. Row offsets (counted from the end of their list), then row by row: first column, last column, bytes;
then either 255 = the rest lies outside, or first, last and bytes of a second run; the columns between the two lie farther inside than hi."""
import struct, sys
from pathlib import Path

import numpy as np

import stations
from anatomy import joints
from bytemap import Map
from checkcar import sections
from locations import DONORS

HEAD = 0x70


def records(v):
    from vehicle_glass import read_windows
    return read_windows(v)


def unpack(r):
    w, h, n = struct.unpack_from("<HHH", r, 0x48); rows = struct.unpack_from(f"<{h}H", r, HEAD); b = r[HEAD+2*h:HEAD+n]; end = [*rows[1:], len(b)]; out = np.full((h, w), -1)
    for y, at in enumerate(rows):
        if at >= end[y] or b[at] == 255:
            continue
        a, z = b[at], b[at+1]; run = b[at+2:at+3+z-a]; out[y, a:z+1] = list(run); at += 3+z-a
        if at < end[y] and b[at] != 255:
            a2, z2 = b[at], b[at+1]; out[y, z+1:a2] = 256; out[y, a2:z2+1] = list(b[at+2:at+3+z2-a2])
    return out


def pack(cells):
    """crack map -> bytes as the game stores them. Whole numbers: -1 outside, 0 to 255, 256 farther inside than hi"""
    rows, body = [], b""
    for line in cells:
        rows.append(len(body)); used = np.flatnonzero(line >= 0); full = np.flatnonzero(line > 255)
        if not len(used):
            body += b"\xff"; continue
        a, z = int(used[0]), int(used[-1])
        if len(full):
            p, q = int(full[0])-1, int(full[-1])+1
            body += bytes((a, p, *map(int, line[a:p+1]), q, z, *map(int, line[q:z+1])))
        else:
            body += bytes((a, z, *map(int, line[a:z+1]), 255))
    return struct.pack(f"<{len(cells)}H", *rows)+body


def inward(points, flat, tri, fine=.004):
    """distance of points to the outline of a flat pane, positive inside. By drawing the pane on a grid of 4 mm: its triangles may lie double or overlap"""
    t = flat[tri][:, :, :2]; low = t.min((0, 1))-3*fine; n = np.ceil((t.max((0, 1))+3*fine-low)/fine).astype(int); mask = np.zeros(n+1, bool)
    for a, b, c in t:
        i0, i1 = (np.floor((np.min((a, b, c), 0)-low)/fine).astype(int), np.ceil((np.max((a, b, c), 0)-low)/fine).astype(int)+1)
        g = low+fine*np.stack(np.meshgrid(np.arange(i0[0], i1[0]), np.arange(i0[1], i1[1]), indexing="ij"), 2)
        s = [(q[0]-p[0])*(g[:, :, 1]-p[1])-(q[1]-p[1])*(g[:, :, 0]-p[0]) for p, q in ((a, b), (b, c), (c, a))]; s = np.array(s)
        mask[i0[0]:i1[0], i0[1]:i1[1]] |= (s >= -1e-12).all(0) | (s <= 1e-12).all(0)
    out = np.zeros_like(mask); out[1:-1, 1:-1] = mask[1:-1, 1:-1] & ~(mask[:-2, 1:-1] & mask[2:, 1:-1] & mask[1:-1, :-2] & mask[1:-1, 2:]); edge = low+fine*np.argwhere(out)
    near = np.array([np.sqrt(((edge-p)**2).sum(1).min()) for p in points]); k = np.round((points-low)/fine).astype(int); ok = ((k >= 0) & (k < mask.shape)).all(1)
    return np.where(ok & mask[tuple(np.where(ok[:, None], k, 0).T)], near, -near)


def frame(M):
    """matrix -> metres per column and row, and flat axes"""
    A = np.linalg.inv(M[:3, :3]); return np.linalg.norm(A[0]), np.linalg.norm(A[1])


def pane(v, g, slot, joint):
    """points and triangles of one mesh section that hang on one joint"""
    from position_buffer import decode_positions
    w = lambda o, t="I": struct.unpack_from("<"+t, v, o)[0]; ptr = lambda o: w(o, "Q")-0x50000000
    x = list(stations.surfaces(v, g, [0]))[slot]; xyz = decode_positions(g, *x[4], x[2]); on = stations.joint_of(g, x[2], x[3]) == joint; m = ptr(ptr(ptr(0x18)+80)); n = slot
    models = ptr(ptr(0x18)+80)
    for k in range(w(models+8, "H")):
        m = ptr(ptr(models)+8*k); count = w(m+16, "H")
        if n < count:
            break
        n -= count
    at = w(ptr(ptr(ptr(ptr(m+8)+8*n)+64))+24, "Q")-0x60000000; groups, count, entries = struct.unpack_from("<III", g, at); groups &= 0xffff
    base = np.frombuffer(g, "<u2", 8*groups, at+12).reshape(-1, 8)[:, 2].astype(int); words = np.frombuffer(g, "<u4", count, at+12+16*groups); ids = np.frombuffer(g, "<u2", entries, at+12+16*groups+4*count)
    tri = np.stack([ids[base[words >> 21]+(words >> s & 127)] for s in (0, 7, 14)], 1).astype(int)
    return xyz, tri[on[tri].all(1)]


def explain(r, xyz, tri):
    """(share of cells whose byte repeats the distance to the outline within 6 % of the range, metres per column, per row)"""
    M = np.frombuffer(r, "<f4", 16).reshape(4, 4); lo, hi = struct.unpack_from("<2f", r, 0x58); cells = unpack(r); flat = xyz@M[:3, :3]+M[3, :3]; dx, dy = frame(M); size = [dx, dy, 1]
    y, x = np.indices(cells.shape); d = inward((np.c_[x.ravel(), y.ravel()]+.5)*size[:2], flat*size, tri).reshape(cells.shape); want = np.clip((d-lo)/(hi-lo), -.004, 1.004)
    return (np.abs(want-cells/255) < .06).mean(), dx, dy


if __name__ == "__main__":
    import car as cars, fit
    args = sys.argv[1:]; files = [Path(args[1])] if args[0] == "--model" else [DONORS/f"{c}_hi.zft" for c in (cars.CARS+cars.TYPES if args == ["all"] else args)]
    good = total = 0; law = []
    for path in files:
        _, v, g = sections(path); m = Map(path.stem, v, g); names = [n for n, _ in joints(m)]; R = records(v); base = path.with_name(path.name.replace("_hi.", ".")); _, bv, bg = sections(base); q = Map(base.stem, bv, bg); q.fragment = _; child = [n for n, *_ in fit.parts(q)]
        print(f"{path.stem}: {len(R)} breakable windows")
        for key, r in R.items():
            w, h, n = struct.unpack_from("<HHH", r, 0x48); lo, hi = struct.unpack_from("<2f", r, 0x58); kind, _, tile = struct.unpack_from("<HHf", r, 0x60); slot = struct.unpack_from("<H", r, 0x46)[0]
            same = pack(unpack(r)) == r[HEAD:HEAD+n]; xyz, tri = pane(v, g, slot, names.index(child[key])) if child[key] in names else (None, [])
            share, dx, dy = explain(r, xyz, tri) if len(tri) else (np.nan,)*3; good += same; total += 1; law.append(share)
            print(f"  part {key} {child[key]}: map {w} x {h} of {100*dx:.1f} x {100*dy:.1f} cm, {n} bytes, lo {lo:.4f} hi {hi:.4f}, kind {kind}, tiling {tile:.2f}, {'exact' if same else 'NOT exact'}, {len(tri)} triangles, outline explains {100*share:.0f} %")
    print(f"{good} of {total} maps packed again to the same bytes; outline explains {100*np.nanmedian(law):.0f} % of the cells (median)")
