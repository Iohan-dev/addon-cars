"""Working dials for a dashboard of your own: the donor's two dial surfaces as a model, and the step that ties them to the game's picture.
  dials.py DONOR OUT.glb [X,Y,Z]   writes the objects dial_print (the printed face) and dial_film (needles, gear, speed; 1 mm nearer to the driver).
                                   Import them into Blender and place them together: move, scale and tilt both alike, leave them flat and their UV map as it is. X,Y,Z: move them by so much (right, ahead, up)
  dials.py --look DONOR...         size and place of the stock car's two surfaces
After the build:  patchset.py SET NEWSET CAR dials DONOR
The compiler gives both the shader of the stock dials (5a693bbe) but pictures of their own. The step gives them the donor's two materials instead, which are still in the file:
the printed face, and the film the game draws into (INS-001). dialscreens.py must name the car, and textures.tsv the two pictures; run.py and the build do both."""
import json, struct, sys, zlib
from pathlib import Path

import numpy as np

import stations
from bytemap import Map
from locations import DONORS

SHADER, FILM = 0x5a693bbe, 0xa800afccf01aa36b
UV, COLOURS = 28, (24, 25)       # vertex channels; the colours are full white on every stock dial, anything else dims and tints the picture


class Shaded:
    """the surfaces of one model file that are drawn like dials"""
    def __init__(self, m):
        self.m, self.P = m, lambda o: m.u("Q", o)-0x50000000
        d = self.P(0x18); table = self.P(self.P(d+16)+16); self.all = []
        self.materials = [self.P(table+8*i) for i in range(m.u("H", self.P(d+16)+24))]
        for place, level, kind, n, ch, buffer in stations.walk(m.v, range(4)):
            if kind == SHADER:
                self.all.append((level, self.materials[m.u("H", place)], n, ch, buffer, place))

    def record(self, material):
        """place of its first texture record: 80 bytes, at 0x28 its pixels if they are in the file, at 0x30 its name"""
        return self.P(self.P(material+16))

    def name(self, material):
        r = self.record(material); return 0 if self.m.u("Q", r+0x28) else self.m.u("Q", self.P(r+0x30)+8)

    def uv(self, n, ch):
        return stations.take(self.m.p, n, ch[UV], "<i2", 2)

    def points(self, n, buffer):
        from position_buffer import decode_positions
        return decode_positions(self.m.p, *buffer, n)


def donor_dials(donor):
    """{"film" and "print": (material, points, uv, triangles)} of the stock car and its file; of the printed surface only what lies behind the film"""
    from checkcar import sections
    from farshape import triangles
    _, v, g = sections(DONORS/f"{donor}_hi.zft"); m = Map(donor+"_hi", v, g); s = Shaded(m); out = {}
    rows = [(x[1], s.points(x[2], x[4]), s.uv(x[2], x[3]), triangles(m, x[4][0]).astype(int)) for x in s.all if x[0] == 0 and UV in x[3]]
    film = next((r for r in rows if s.name(r[0]) == FILM), None)
    if film is None:
        raise SystemExit(f"{donor} has no film surface")
    box = film[1].min(0)-[.01, .02, .01], film[1].max(0)+[.01, .02, .01]; near = lambda r: ((r[1] >= box[0]) & (r[1] <= box[1])).all(1); best = max((r for r in rows if r is not film), key=lambda r: near(r).sum())
    ok = near(best); tri = best[3][ok[best[3]].all(1)]; used, tri = np.unique(tri, return_inverse=True)
    return s, dict(film=film, print=(best[0], best[1][used], best[2][used], tri.reshape(-1, 3)), name=s.name(best[0]))


def connect(m, donor):
    """(place, bytes) of the changes to one file of a built car: both surfaces get the donor's own materials, which the compiler leaves in the file unused.
    A second material with the film's picture stays dark: the game draws into one per file (E066)."""
    _, stock = donor_dials(donor); new = Shaded(m); want = np.unique(stock["film"][2], axis=0); out = []; left = {}; done = 0
    for i, k in enumerate(new.materials):
        if m.u("I", k) == SHADER and m.u("Q", k+16) and m.u("Q", new.P(k+16)) >> 28 == 5:
            left.setdefault(new.name(k), i)
    middle = np.append(want.mean(0), 1)

    def ahead(x):
        """how far ahead the surface lies at the middle of the picture; the mean of its vertices won't do, they differ in number and the dials may be tilted"""
        uv = new.uv(x[2], x[3]); return middle@np.linalg.lstsq(np.c_[uv, np.ones(len(uv))], new.points(x[2], x[4])[:, 1], rcond=None)[0]

    for level in range(4):
        # Both surfaces carry the UV map of the donor's: found by that, whatever their place. The film is the one nearer to the driver.
        hit = [x for x in new.all if x[0] == level and UV in x[3] and (np.abs(new.uv(x[2], x[3])[:, None].astype(int)-want[None]).max(2).min(1) <= 4).mean() > .9]
        if not hit:
            continue
        if len(hit) != 2:
            raise SystemExit(f"{m.name}, level {level}: {len(hit)} dial surfaces found, two with a material each are needed")
        for x, name in zip(sorted(hit, key=ahead), (FILM, stock["name"])):
            if name not in left:
                raise SystemExit(f"{m.name}: the donor's material with the picture {name:016x} isn't in the file")
            out.append((x[5], struct.pack("<H", left[name]))); done += 1
            out += [(f"g{x[3][c][0]:#x}", b"\xff"*4*x[2]) for c in COLOURS]
    print(f"{m.name}: {done} dial surfaces have the materials of {donor}", file=sys.stderr)
    return out


def directory(s):
    """the file's list of its own pictures: (place, hashes, places of the records), or None as in stock cars. {.., +0x20 hashes, count, room, +0x30 records, count, room}"""
    m = s.m; at = m.u("Q", s.P(0x18)+16)-0x50000000; d = m.u("Q", at+8)
    if not d:
        return None
    d -= 0x50000000; n = m.u("H", d+0x28)
    if n != m.u("H", d+0x38):
        raise SystemExit(f"{m.name}: the list of pictures has {n} names for {m.u('H', d+0x38)} records")
    return d, [m.u("I", s.P(d+0x20)+4*i) for i in range(n)], [s.P(s.P(d+0x30)+8*i) for i in range(n)]


def picture(across):
    """a small PNG with stripes: both materials need one of their own to stay apart (a white emission would count as a headlight); the last step puts the donor's in their place"""
    rows = b"".join(b"\0"+b"".join(bytes([255*((x if across else y)//4 % 2)])*3 for x in range(16)) for y in range(16)); part = lambda k, b: struct.pack(">I", len(b))+k+b+struct.pack(">I", zlib.crc32(k+b))
    return b"\x89PNG\r\n\x1a\n"+part(b"IHDR", struct.pack(">IIBBBBB", 16, 16, 8, 2, 0, 0, 0))+part(b"IDAT", zlib.compress(rows))+part(b"IEND", b"")


def onto(donor, at, width, tilt):
    """places the donor's dials on a foreign screen: middle of the screen, width in metres, tilt in degrees (top leaning ahead); they float 4 mm before it"""
    p = donor_dials(donor)[1]["film"][1]; lo, hi = p.min(0), p.max(0); a = np.radians(tilt); R = np.array([[1, 0, 0], [0, np.cos(a), np.sin(a)], [0, -np.sin(a), np.cos(a)]]); k = np.array([1, 0, 1])*width/(hi-lo)[0]+[0, 1, 0]
    return lambda q: ((q-(lo+hi)/2)*k-[0, .004, 0])@R.T+at


def add(glb, donor, by=(0, 0, 0), to=None):
    """puts both surfaces into a Glb of testbody.py, moved by `by` or by the function `to`"""
    from testbody import gltf
    doc = glb.doc
    for kind, across in (("print", 0), ("film", 1)):
        _, xyz, uv, tri = donor_dials(donor)[1][kind]; p = gltf(to(xyz) if to else xyz+np.array(by)).astype("<f4"); a, b, c = (p[tri[:, k]] for k in range(3)); flat = np.cross(b-a, c-a); normal = np.zeros_like(p)
        for k in range(3):
            np.add.at(normal, tri[:, k], flat)
        normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-9)[:, None]; image = picture(across); glb.blob += bytes(-len(glb.blob) % 4)
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(glb.blob), byteLength=len(image))); glb.blob += image; k = len(doc.setdefault("images", []))
        doc["images"].append(dict(bufferView=len(doc["bufferViews"])-1, mimeType="image/png", name=f"dial_{kind}")); doc.setdefault("textures", []).append(dict(source=k))
        doc["materials"].append(dict(name=f"lamp dial {kind}", emissiveFactor=[.2, .6, 1], emissiveTexture=dict(index=k), pbrMetallicRoughness=dict(baseColorFactor=[0, 0, 0, 1], metallicFactor=0, roughnessFactor=.5)))
        prim = dict(material=len(doc["materials"])-1, indices=glb.data(tri.reshape(-1).astype("<u4"), "SCALAR", 5125, 34963), attributes=dict(POSITION=glb.data(p, "VEC3", 5126, 34962, min=p.min(0).tolist(), max=p.max(0).tolist()),
                    NORMAL=glb.data(normal.astype("<f4"), "VEC3", 5126, 34962), TEXCOORD_0=glb.data((uv/8192).astype("<f4"), "VEC2", 5126, 34962)))
        doc.setdefault("meshes", []).append(dict(name=f"dial_{kind}", primitives=[prim])); doc.setdefault("nodes", []).append(dict(name=f"dial_{kind}", mesh=len(doc["meshes"])-1)); doc["scenes"][0]["nodes"].append(len(doc["nodes"])-1)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    if sys.argv[1] == "--look":
        for car in sys.argv[2:]:
            s, d = donor_dials(car)
            print(car, *(f"{k}: {len(d[k][1])} vertices, {len(d[k][3])} triangles, middle {np.round((d[k][1].min(0)+d[k][1].max(0))/2, 3).tolist()}, size {np.round(np.ptp(d[k][1], axis=0), 3).tolist()}, picture {s.name(d[k][0]):016x};" for k in ("print", "film")))
        sys.exit()
    from testbody import Glb
    g = Glb(); add(g, sys.argv[1], [float(x) for x in sys.argv[3].split(",")] if len(sys.argv) > 3 else (0, 0, 0)); g.save(Path(sys.argv[2])); print("wrote", sys.argv[2])
