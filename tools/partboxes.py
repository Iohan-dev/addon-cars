"""Makes the bounds of an add-on's own workshop part as large as its mesh. Needed after the vertices were moved (ownshape.py); a part built anew has them right.
  partboxes.py --look CAR|FILE...                       how far vertices stand outside the sphere of their group (MES-004)
  partboxes.py FROM TO PART [groups|file|record]...     PART as in sdk_addons (its three files PART.zft, PART_mid.zft, PART_hi.zft); without the last words all three places are changed
groups: the sphere of each group of up to 128 triangles (E065: the game leaves out a group whose sphere isn't in the picture). file: sphere and box of the drawable, the box of each model
and the turned boxes of each geometry (they become one straight box each). record: boundingBox of the model's entry."""
import hashlib, json, shutil, struct, subprocess, sys
from pathlib import Path
import numpy as np
import anatomy, bytemap
from checkcar import sections
from meshlet_buffer import sphere_fields
from position_buffer import decode_positions

ROUNDING = .055  # centres stand on a grid of 1/16 m, and stock radii aren't enlarged for it: half a diagonal of the grid
MARGIN = .04  # by so much a stock part's box in the record is larger than its mesh


def spheres(m, geometry, p):
    """(place, bytes) in the second section: a row {number of vertices-1 | triangles-1 << 7 | radius << 16 as half float, first vertex, first triangle, centre in steps} for each group"""
    ib = m.ptr(m.ptr(geometry+0x40)); a = m.u("Q", ib+0x18)-0x60000000; head, triangles, _ = struct.unpack_from("<III", m.p, a); n = head & 0xffff; ids = a+12+16*n+4*triangles; out = []
    for i in range(n):
        at = a+12+16*i; counts, first = struct.unpack_from("<IH", m.p, at); mine = np.frombuffer(m.p, "<u2", (counts & 127)+1, ids+2*first)
        radius, xy, z = sphere_fields([tuple(map(float, q)) for q in p[mine]]); out.append((at, struct.pack("<I", counts & 0xffff | radius << 16))); out.append((at+8, struct.pack("<II", xy, z)))
    return out


def outside(m):
    """number of groups, and by how many metres the farthest vertex stands outside its group's sphere (below 0: nowhere)"""
    d = m.ptr(0x18); far = []
    for level in range(4):
        at = m.ptr(d+0x50+8*level)
        for i in range(m.u("H", at+8) if at is not None else 0):
            x = m.ptr(m.ptr(at)+8*i)
            for j in range(m.u("H", x+0x36)):
                g = m.ptr(m.ptr(x+8)+8*j); vb = m.ptr(g+8); n = m.u("Q", m.ptr(vb+0x40)+312) >> 10; p = decode_positions(m.p, m.u("Q", vb+0x18)-0x60000000, m.u("I", vb+8)*m.u("H", vb+0xc), n)[:, :3]
                a = m.u("Q", m.ptr(m.ptr(g+0x40))+0x18)-0x60000000; head, triangles, _ = struct.unpack_from("<III", m.p, a); count = head & 0xffff; ids = a+12+16*count+4*triangles
                for k in range(count):
                    counts, first, _, xy, z = struct.unpack_from("<IHHII", m.p, a+12+16*k); step = 2.0**((xy >> 28)-4); middle = (np.array([xy & 4095, xy >> 12 & 4095, z & 4095])-2048)*step
                    mine = p[np.frombuffer(m.p, "<u2", (counts & 127)+1, ids+2*first)]; far.append(np.linalg.norm(mine-middle, axis=1).max()-np.frombuffer(struct.pack("<H", counts >> 16), "<e")[0])
    return len(far), max(far, default=-1.)


def edits(m):
    """(place, bytes) of the spheres in the second section and of the boxes in the first, and the corners of the whole mesh in its own space"""
    d = m.ptr(0x18); out = []; every = []; places = []; fine = []; b = m.ptr(d+0xb0); k = 0
    pair = lambda o, i: struct.unpack_from("<HH", m.v, m.ptr(b+o)+4*i)
    for level in range(4):
        at = m.ptr(d+0x50+8*level)
        for i in range(m.u("H", at+8) if at is not None else 0):
            x = m.ptr(m.ptr(at)+8*i); model = []; places.append(x)
            for j in range(m.u("H", x+0x36)):
                g = m.ptr(m.ptr(x+8)+8*j); vb = m.ptr(g+8); n = m.u("Q", m.ptr(vb+0x40)+312) >> 10
                p = decode_positions(m.p, m.u("Q", vb+0x18)-0x60000000, m.u("I", vb+8)*m.u("H", vb+0xc), n)[:, :3]; model.append(p); lo, hi = p.min(0), p.max(0); fine += spheres(m, g, p)
                if b is not None:
                    for q in range(*pair(0x30, k)):
                        a = m.ptr(b+0x40)+80*q; out += [(a+16*r, struct.pack("<3f", *row)) for r, row in enumerate((lo, hi, *np.eye(3)))]
                k += 1
            p = np.concatenate(model); lo, hi = p.min(0), p.max(0); every.append((lo, hi)); out.append((m.ptr(x+0x18), struct.pack("<8f", *lo, lo[0], *hi, hi[0])))
    # A stock part's own box is shifted against its mesh (Vitello's wing: 8 cm back, 11.5 cm down), its models' boxes aren't. The shift stays.
    f3 = lambda o: np.array(struct.unpack_from("<3f", m.v, o)); was = [m.ptr(at+0x18) for at in places]; shift = f3(d+0x30)-np.min([f3(a) for a in was], 0)
    lo, hi = np.min([e[0] for e in every], 0)+shift, np.max([e[1] for e in every], 0)+shift; mid = (lo+hi)/2
    return fine, out+[(d+0x20, struct.pack("<4f", *mid, float(np.linalg.norm(hi-mid)))), (d+0x30, struct.pack("<3f", *lo)), (d+0x40, struct.pack("<3f", *hi))], lo-shift, hi-shift


def look(names):
    from locations import DONORS
    for name in names:
        for path in ([Path(name)] if "/" in name else [DONORS/f"{name}{t}.zft" for t in ("", "_mid", "_hi")]):
            _, v, g = sections(path); n, far = outside(bytemap.Map(path.stem, v, g)); print(f"{path.stem}: {n} groups, " + (f"every vertex inside its sphere{' but for the rounding of the centres' if far > .001 else ''}" if far < ROUNDING else f"vertices up to {far:.3f} m outside"))


def main():
    if sys.argv[1:2] == ["--look"]:
        return look(sys.argv[2:])
    source, target, part = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]; what = sys.argv[4:] or ["groups", "file", "record"]
    if target.exists():
        raise SystemExit(f"{target} exists")
    corners = []; new = {}
    for tier in ("", "_mid", "_hi"):
        path = source/"sdk_addons"/f"{part}{tier}.zft"; _, v, g = sections(path); m = bytemap.Map(part+tier, v, g); data = bytearray(path.read_bytes())
        if data[16:16+len(v)+len(g)] != v+g:
            raise SystemExit(f"{path.name}: the sections aren't stored as they are")
        fine, out, lo, hi = edits(m); corners.append((lo, hi)); d = m.ptr(0x18)
        print(f"{path.name}: box {np.round(struct.unpack_from('<3f', v, d+0x30), 3).tolist()} {np.round(struct.unpack_from('<3f', v, d+0x40), 3).tolist()} -> as the mesh: {np.round(lo, 3).tolist()} {np.round(hi, 3).tolist()}")
        for at, b in (out if "file" in what else [])+[(len(v)+at, b) for at, b in (fine if "groups" in what else [])]:
            data[16+at:16+at+len(b)] = b
        new[path.name] = bytes(data)
    lo, hi = np.min([c[0] for c in corners], 0)-MARGIN, np.max([c[1] for c in corners], 0)+MARGIN
    if "record" in what:
        text = lambda p: "("+",".join(f"{x:.4f}" for x in (*p, 0))+")"
        subprocess.run([sys.executable, "-B", "-W", "ignore", Path(__file__).with_name("setfield.py"), source, target, f"{part}:object.boundingBox.min={text(lo)}", f"{part}:object.boundingBox.max={text(hi)}"], check=True)
    else:
        shutil.copytree(source, target, copy_function=lambda a, b: subprocess.run(["cp", "--reflink=auto", a, b], check=True))
    if {"file", "groups"} & set(what):
        index = json.loads((target/"index.json").read_text())
        for n, data in new.items():
            (target/"sdk_addons"/n).unlink(); (target/"sdk_addons"/n).write_bytes(data); index["stagedFiles"][f"sdk_addons/{n}"] = hashlib.sha256(data).hexdigest()
        (target/"index.json").write_text(json.dumps(index, indent=2))


if __name__ == "__main__":
    main()
