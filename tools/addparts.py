"""Gives a car workshop parts of its own: own shape, own records, no spare car (E077). CAR is an add-on of the set, or a stock car (E080).
  addparts.py FROM TO CAR PARTS.toml [PROJECT.vehicle]     FROM, TO: startup sets; PARTS.toml may be the car's own car.toml
  addparts.py --wheels SPACING_FRONT SPACING_REAR WIDTH_FRONT WIDTH_REAR     which shared parts give these metres
  addparts.py --cells CAR PART...                          which cells of the car's damage cage the corners of a stock part name, and how its tear map lies (DAM-011, DAM-012)
PROJECT.vehicle is the project the car was built from: the parts then lie in the same scene as its body, and get the same fit. Without it they already have the game's size and place.

  [wheels]                     optional, add-ons only: metres each wheel moves out (-0.08 to 0.2), and metres of tyre width more or less, by the game's own shared parts (E079)
  spacing_front = -0.08  spacing_rear = -0.08  width_front = -0.04  width_rear = -0.09
  [parts]                      optional
  drop = "shaped"              add-ons only: takes the donor's parts with a shape of their own out of the car's list; paint, liveries, wheels and engine parts stay
  [[part]]
  id = "wing_tall"             name of its files and records: CAR_wing_tall. Final once a save has it
  file = "parts.glb"           beside PARTS.toml, axes as for the body (WORKFLOW.md): Blender's glTF export, nose along +Y
  mesh = ["wing", "feet"]      objects in it; default: the object called like the id
  like = "vitello_spoiler_01"  stock part it follows: slot, joint, what it hides, shops, features, collision, damage cage
  base = "vitello_spoiler_01"  stock part whose joint, damage cage and files it takes, if other than like's. A splitter like the donor's hangs on its front bumper, which
                               tears in a crash (E082); on a car whose nose belongs to the chassis it takes a base that hangs on the chassis
  material = "badges"          only the surfaces with this material, and its picture goes into the part's files (partpicture.py): stickers, a livery (E085)
  pieces = [{mesh = "wing", base = "...", joint = "..."}, ...]     a part of several pieces, each on a joint of its own; what a piece doesn't name comes from the part.
  like = "2cd5a6dd"            the number of a stock part instead of its model's name, also of one without a shape, such as a livery: slot, shops and shop item come from it,
                               a livery's look doesn't. Then each piece needs a base
  shops = [2, 7, 10, 11]       kinds of shop that sell it, if other than the stock part's. Euroform Automotive sells 2, 11 and 16, most stock parts have 2, 7 and 10 or 11;
                               a stock livery may have a kind Euroform doesn't have, and then its page stays shut (E085)
  slot = "..."  joint = "..."  hides = ["..."]      only if other than the stock part's (hides = [] hides nothing)
  category = "..."             the same; the workshop sorts parts of one slot into pages by it, "" stands for none
  name = "Tall Wing"  price = 1500      what the shops show. The part then gets a shop item of its own, CAR_wing_tall_item, that follows the stock part's item
  item = "..."                 stock shop item it follows; default: the stock part's. Without name and price the part is sold as that item

Materials: pNN = the donor's part number NN (findings/MAT-004). p0 becomes the number the stock part itself uses for paint, so that the shop's page for its material works. Other names count as p9.
The shape goes into the files three times: full, for the middle distance and for far away. All records and files of others stay as they are; that is checked at the end."""
import hashlib, json, os, re, shutil, struct, subprocess, sys, tomllib, zlib
from collections import Counter
from pathlib import Path

import mmh3
import numpy as np

import anatomy, donorfacts, locations, partboxes, partpicture
from bytemap import Map
from checkcar import language_labels, mod_rows, own_items, part_key_conflicts, sections, shop_keys, stock_item_keys
from fastpack import pack
from late_vehicle_package import address, directory, system, u
from meta import N, S, Body, joaat, kind_of, startup
from ownpart import model_file, rows

PART, ELEMENT, MODEL, FAMILY = kind_of("CVehicleModData"), kind_of("CVehicleModElementData"), "35113883", kind_of("CVehicleSpecData")
ELEMENTS, JOINT = "7e5d1612", "079baba7"
TIERS = "", "_mid", "_hi"
TRIANGLES = {"_hi": (30_000,), "_mid": (6_000, 1_500), "": (600,)}      # the most for each level; the stock parts of the Vitello have up to 3,900, 1,500, 450 and 150
OTHER = 9                                                              # black, for materials without a number
h64 = lambda s: mmh3.hash64(s.encode(), signed=False)[0]
key = lambda s: int(s, 16) if re.fullmatch("[0-9a-f]{8}", s) else joaat(s.lower())


def fail(text):
    raise SystemExit("FAIL "+text)


# ---- records ----

def field(kind, name):
    return next(f for f in S[kind]["fields"] if N.get(int(f["name"], 16), f["name"]) == name or f["name"] == name)


def array(f, o):
    """places of count, second count and address of a list"""
    return (o+4, o, o+8) if f["sub"] == 10 else (o+8, o+10, o)


ONE_JOINT, PACKED = 1 << 29, 1 << 30      # flags in the head of a triangle list


class Table:
    """The vehicle table of a set, to which records can be added. A reference is a pool's number and a place in it, so pools may be moved as a whole and get longer at their end."""

    def __init__(self, body):
        self.old, self.t, self.more = body, directory(body), {}
        self.body = Body(body)

    def add(self, tag, data, pool=None):
        if pool is None:
            fits = [i for i, (k, n, _) in enumerate(self.t, 1) if k == tag and n and n+len(self.more.get(i, b""))+len(data) <= 1 << 20]
            if not fits:
                fail(f"the table has no pool of kind {tag:08x} with room")
            pool = max(fits, key=lambda i: (i in self.more, self.t[i-1][1]))
        extra = self.more.setdefault(pool, bytearray()); at = self.t[pool-1][1]+len(extra)
        if at+len(data) > 1 << 20:
            fail(f"pool {pool} is full")
        extra += data
        return at << 20 | pool

    def graft(self, source, kind, o):
        """a record of another table with everything it points to: its bytes, with references into this table"""
        out = bytearray(source.b[o:o+S[kind]["size"]])
        for f in S[kind]["fields"]:
            a, t, s = f["at"], f["type"], f["sub"]
            if t == "struct" and not s and f.get("of") in S:
                out[a:a+S[f["of"]]["size"]] = self.graft(source, f["of"], o+a)
            elif t == "struct" and s and source.u("Q", o+a)[0]:
                ref, = source.u("Q", o+a); k, at = address(ref, source.t, 1)
                struct.pack_into("<Q", out, a, self.add(k, self.graft(source, "%08x" % k, at)))
            elif t == "array" and s in (0, 10):
                n, cap, r = array(f, a); ref, = source.u("Q", o+r); count, = source.u("I" if s else "H", o+n)
                if not ref or not count:
                    out[a:a+16] = bytes(16); continue
                k, at = address(ref, source.t, count*f["n"]); item = f["item"]; data = source.b[at:at+count*f["n"]]
                if item["type"] == "array":
                    data = b"".join(self.graft_list(source, item, at+i*f["n"], f["n"]) for i in range(count))
                elif item["type"] == "struct":
                    if item["sub"] or item.get("of") not in S:
                        fail(f"record {kind}: list {f['name']} can't be copied")
                    data = b"".join(self.graft(source, item["of"], at+i*f["n"]) for i in range(count))
                struct.pack_into("<Q", out, r, self.add(k, data)); struct.pack_into("<I" if s else "<H", out, cap, count)
            elif t == "map" and any(out[a:a+S[kind]["size"]-a]):
                fail(f"record {kind}: map {f['name']} isn't empty")
        return bytes(out)

    def graft_list(self, source, f, o, width):
        n, cap, r = array(f, 0); out = bytearray(source.b[o:o+width]); ref, = source.u("Q", o+r); count, = source.u("I" if f["sub"] else "H", o+n)
        if not ref or not count:
            return bytes(width)
        if f["item"]["type"] in ("array", "struct", "string") and f["item"]["type"] != "string":
            fail("a list of lists of records can't be copied")
        k, at = address(ref, source.t, count*f["n"]); struct.pack_into("<Q", out, r, self.add(k, source.b[at:at+count*f["n"]])); struct.pack_into("<I" if f["sub"] else "<H", out, cap, count)
        return bytes(out)

    def register(self, refs):
        """names records in the root's list, which is what makes the game read them"""
        self.new = refs

    def build(self, patches):
        """the table with everything added; patches: [(place in the old table, bytes)]"""
        old = bytearray(self.old)
        for at, b in patches:
            old[at:at+len(b)] = b
        t = self.t; _, root = address(u("I", old, 32), t, 56); count, cap, vec = struct.unpack_from("<IIQ", old, root+40)
        if count != cap or t[(vec & 4095)-1][1] != 8*count or vec >> 20:
            fail("the root's list isn't alone in its pool")
        self.add(7, struct.pack(f"<{len(self.new)}Q", *self.new), vec & 4095); struct.pack_into("<II", old, root+40, count+len(self.new), count+len(self.new))
        # The pools lie one behind the other up to the directory, with room before it. Those that grow and lie elsewhere move there as well. In that room stands one more
        # table that is no pool (the header points to it): it stays where it is, and pools go before and behind it.
        end = system(u("Q", old, 56)); order = sorted((system(p), i, n) for i, (_, n, p) in enumerate(t, 1) if n and system(p) < end); keep = spare(old, t)
        first = next(k for k, (_, i, _) in enumerate(order) if i in self.more) if any(i in self.more for _, i, _ in order) else len(order)-1
        move = [(i, a, n) for a, i, n in order[first:]]+[(i, system(t[i-1][2]), t[i-1][1]) for i in self.more if system(t[i-1][2]) > end]
        out = bytearray(old); pos = order[first][0]; space = [[a, b] for a, b in ([pos, keep[0]], [max(pos, keep[1]), end]) if a < b]
        for a, b in space:
            out[a:b] = bytes(b-a)
        zero = [i for i, (_, n, p) in enumerate(t, 1) if not n and pos <= system(p) < end]; room = space
        for i, a, n in sorted(move, key=lambda m: -m[2]-len(self.more.get(m[0], b""))):
            blob = old[a:a+n]+self.more.get(i, b"")
            if a > end:
                out[a:a+n] = bytes(n)
            space = next((r for r in room if r[0]+len(blob) <= r[1]), None)
            if space is None:
                fail(f"the table is full: no room for {len(blob)} bytes")
            pos = space[0]; out[pos:pos+len(blob)] = blob; struct.pack_into("<IIQ", out, end+16*(i-1), t[i-1][0], len(blob), 0x50000000+pos); space[0] = pos+len(blob)+15 & ~15
        for i in zero:                                                   # the game resolves the address of an empty pool too
            struct.pack_into("<Q", out, end+16*(i-1)+8, 0x50000000+min(room[-1][0], end-16))
        self.left = sum(max(0, b-a) for a, b in room)
        return bytes(out)


def spare(b, t):
    """from where to where a table lies before the directory that is no pool: the header names its start (+0x28), and it goes on to the next pool. In the game's own file it lies behind the directory; the
    compiler puts a longer copy before it, behind the last pool or, with several cars in a set, between two (written over there, it stops the game while loading: E085)"""
    end = system(u("Q", b, 56)); a = system(u("Q", b, 40)); last = max(system(p)+n for _, n, p in t if n and system(p) < end)
    if a >= end:
        if any(b[last:end]):
            fail("something unknown lies before the directory")
        return last, last
    if any(system(p) <= a < system(p)+n for _, n, p in t if n):
        fail("the header's table lies inside a pool: the file is already damaged")
    z = min((system(p) for _, n, p in t if n and a < system(p) < end), default=min(end, a+len(b[a:end].rstrip(b"\0"))+31 & ~15))
    small = [x-0x50000000 for x in struct.unpack_from(f"<{(z-a)//8}Q", b, a) if 0x50000000 < x < 0x50000000+end]     # what the compiler added to it lies just before it, 32 bytes each
    a = min(small+[a])
    if any(system(p) < z and system(p)+n > a for _, n, p in t if n):
        fail("the header's table points into a pool: the file is already damaged")
    return a, z


def unchanged(old, new, patches):
    """every pool of the old table stands at the start of the same pool of the new one, apart from the patched places; what is no pool stands where it was"""
    a, b = spare(old, directory(old)); end = system(u("Q", old, 56)); rest = end+16*len(directory(old)); lent = [(system(p), n) for _, n, p in directory(old) if n and system(p) > end]; one, two = bytearray(old), bytearray(new)
    for x in (one, two):
        for at, n in lent:
            x[at:at+n] = bytes(n)
    if old[a:b] != new[a:b] or old[:80] != new[:80] or one[rest:] != two[rest:]:
        fail("something that is no pool changed")
    was = bytearray(old)
    for at, b in patches:
        was[at:at+len(b)] = b
    a, b = directory(old), directory(new); root = address(u("I", old, 32), a, 56)[1]; was[root+40:root+48] = new[address(u("I", new, 32), b, 56)[1]+40:][:8]
    if len(a) != len(b):
        fail("number of pools")
    for i, ((k, n, p), (k2, n2, p2)) in enumerate(zip(a, b), 1):
        if k != k2 or n2 < n or was[system(p):system(p)+n] != new[system(p2):system(p2)+n]:
            fail(f"pool {i} changed")


# ---- shape ----

def shape(path, names, project, only=None):
    """(points, normals, material names, triangles, places on the picture) of these objects in the game's axes (right, ahead, up); only: just the surfaces with this material"""
    import glb_geometry
    from complex_drawable import scene_instances
    from reference_data import reference
    from vehicle_lighting import array as read
    from vehicle_scene import affine, compose
    doc, blob = glb_geometry.read_geometry_source(path); M = {}
    def visit(i, m):
        M[i] = np.asarray(compose(m, affine(doc["nodes"][i])))
        for c in doc["nodes"][i].get("children", []):
            visit(c, M[i])
    fit = affine({})
    if project:
        p = json.loads(project.read_text()); own, _ = glb_geometry.read_geometry_source(project.with_name(p["source"])); fit = scene_instances(own, p["config"], reference(p["template"]+"_hi.zft")[1], placement_only=True)
    for i in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(i, fit)
    P, Q, W, F, T, first = [], [], [], [], [], 0
    for n in names:
        nodes = [i for i in M if doc["nodes"][i].get("name") == n and "mesh" in doc["nodes"][i]]
        if len(nodes) != 1:
            fail(f"{path.name}: {len(nodes)} objects called {n}")
        m = M[nodes[0]]; turn = np.linalg.inv(m[:3, :3])
        for q in doc["meshes"][doc["nodes"][nodes[0]]["mesh"]]["primitives"]:
            called = doc["materials"][q["material"]].get("name", "") if "material" in q else ""
            if only and called != only:
                continue
            v = np.asarray(read(doc, blob, q["attributes"]["POSITION"])).reshape(-1, 3)@m[:3, :3].T+m[:3, 3]
            f = (np.asarray(read(doc, blob, q["indices"])).reshape(-1, 3) if "indices" in q else np.arange(len(v)).reshape(-1, 3)).astype(int)
            f = f[:, [0, 2, 1]] if np.linalg.det(m[:3, :3]) < 0 else f
            if "NORMAL" not in q["attributes"]:
                fail(f"{n}: export it with normals")
            w = np.asarray(read(doc, blob, q["attributes"]["NORMAL"])).reshape(-1, 3)@turn; w /= np.maximum(np.linalg.norm(w, axis=1), 1e-9)[:, None]
            P.append(v); Q.append(w); W += [called]*len(v); F.append(f+first); first += len(v)
            T.append(np.asarray(glb_geometry.rows(doc, blob, q["attributes"]["TEXCOORD_0"], "VEC2", (5126,)), float).reshape(-1, 2) if "TEXCOORD_0" in q["attributes"] else np.zeros((len(v), 2)))
    if not P:
        fail(f"{path.name}: nothing with the material {only} in {', '.join(names)}")
    turn = lambda a: np.concatenate(a)[:, [0, 2, 1]]*[1, -1, 1]
    return turn(P), turn(Q), W, np.concatenate(F), np.concatenate(T)


def thinned(p, q, w, f, most):
    """the shape with at most so many triangles: corners in one cell, on the same side of the surface and of the same material, become one"""
    size = 0.
    while True:
        if size:
            side = np.where(abs(q) == abs(q).max(1)[:, None], np.sign(q), 0).astype(int); _, first, cell = np.unique(np.c_[np.round(p/size).astype(int), side, w], axis=0, return_index=True, return_inverse=True); cell = cell.ravel()
            t = cell[f]
        else:
            first, t = np.arange(len(p)), f
        flat = (t[:, 0] == t[:, 1]) | (t[:, 1] == t[:, 2]) | (t[:, 0] == t[:, 2]); t = t[~flat]
        x = p[first]; t = t[np.linalg.norm(np.cross(x[t[:, 1]]-x[t[:, 0]], x[t[:, 2]]-x[t[:, 0]]), axis=1) > 1e-10]
        if len(t) <= most:
            break
        size = size*1.25 or .002
    if not len(t):
        fail("nothing of the shape is left in the distance")
    used, t = np.unique(t, return_inverse=True); first = first[used]
    return p[first], q[first], w[first], t.reshape(-1, 3), size


def cage(frag):
    """the damage cage of a part: one body, without the joints, collision and second cages a car's has"""
    from damage_lattice import Lattice
    c, r = Lattice.__new__(Lattice), frag.ptr(160); count = lambda o: struct.unpack_from("<H", frag.v, r+o+8)[0]
    c.owners = [struct.unpack_from("<11H", frag.v, frag.ptr(r+0x30)+22*i) for i in range(count(0x30))]; c.nodes_at = frag.ptr(r+0x40)
    c.nodes = np.frombuffer(frag.v, "<f4", 3*count(0x48-8), c.nodes_at).reshape(-1, 3).copy(); c.cells = np.frombuffer(frag.v, "<u2", 16*count(0x68-8), frag.ptr(r+0x60)).reshape(-1, 16)[:, :8].copy()
    if len(c.owners) != 1:
        fail("a part's damage cage has more than one body")
    return c


def cut(p, q, w, f, cage):
    """cuts a shape along the borders between the cells of a bumper's cage, with corners of its own on each side: there the bumper tears, and a triangle that hangs on two cells
    would be drawn out (DAM-012). Returns the shape and the cell of each corner."""
    P, Q, W, F = p[f], q[f], w[f], []                                  # three corners of its own per triangle
    faces = [sorted(set(a) & set(b)) for i, a in enumerate(map(tuple, cage.cells)) for b in map(tuple, cage.cells[i+1:])]
    for border in (x for x in faces if len(x) == 4):
        n = cage.nodes[border].astype(float); mid = n.mean(0); axis = np.linalg.svd(n-mid)[2][2]; side = (P-mid)@axis; side[np.abs(side) < 1e-5] = 0
        both = (side.min(1) < 0) & (side.max(1) > 0); out = [(P[~both], Q[~both], W[~both])]
        for t in np.flatnonzero(both):
            for sign in (1, -1):
                ring, s = [], sign*side[t]
                for a, z in ((0, 1), (1, 2), (2, 0)):
                    if s[a] >= 0:
                        ring.append((P[t, a], Q[t, a]))
                    if s[a]*s[z] < 0:
                        k = s[a]/(s[a]-s[z]); m = Q[t, a]+k*(Q[t, z]-Q[t, a]); ring.append((P[t, a]+k*(P[t, z]-P[t, a]), m/max(np.linalg.norm(m), 1e-9)))
                fan = [(ring[0], ring[i], ring[i+1]) for i in range(1, len(ring)-1)]
                if fan:
                    out.append((np.array([[c[0] for c in x] for x in fan]), np.array([[c[1] for c in x] for x in fan]), np.repeat(W[t][None], len(fan), 0)))
        P, Q, W = (np.concatenate([o[i] for o in out]) for i in range(3))
    flat = np.linalg.norm(np.cross(P[:, 1]-P[:, 0], P[:, 2]-P[:, 0]), axis=1) > 1e-10; P, Q, W = P[flat], Q[flat], W[flat]
    miss = np.stack([one_cell(cage, k).locate_many(0, P.mean(1))[1]+1e-3*np.linalg.norm(P.mean(1)-cage.nodes[c].mean(0), axis=1) for k, c in enumerate(cage.cells)]); cell = np.repeat(miss.argmin(0), 3)
    P, Q, W = P.reshape(-1, 3), Q.reshape(-1, 3), W.reshape(-1); _, first, f = np.unique(np.c_[P.round(6), Q.round(3), W, cell], axis=0, return_index=True, return_inverse=True)
    return P[first], Q[first], W[first], f.reshape(-1, 3), cell[first]


def one_cell(cage, k):
    """the cage as if it had this cell alone"""
    from damage_lattice import Lattice
    c = Lattice.__new__(Lattice); c.nodes, c.cells, own = cage.nodes, cage.cells, list(cage.owners[0]); own[4:6] = 1, k; c.owners = [tuple(own)]
    return c


class Part:
    """the three files of a stock part, whose shape is replaced"""

    def __init__(self, stem):
        from reference_fragment import ReferenceFragment
        self.stem, self.files, self.first, self.lent = stem, {}, 0, None
        for tier in TIERS:
            data = model_file(f"{h64(stem+tier):016x}")[3]; at = locations.WORK/f"{stem}{tier}.{os.getpid()}.stock"
            at.write_bytes(data); self.files[tier] = ReferenceFragment(at); at.unlink()
        if struct.unpack_from("<Q", self.files[""].v, 160)[0]:
            self.cage = cage(self.files[""])
        else:
            self.cage = None

    def follow(self, car, joint):
        """gives the part's damage cage the nodes of the car's body that carries it, if the car's differ from the donor's; returns how far they moved.
        Notes the number of that body's first cell: the corners of a part name the car's cells, not its own (DAM-011)"""
        from damage_lattice import Lattice
        if not struct.unpack_from("<Q", car.v, 160)[0]:
            return 0.
        whole = Lattice(car)
        if not self.cage:                      # a stock part that dents with nothing: its corners may still name the cells of the car's body it hangs on
            self.lent = next(((whole, i, joint[1]) for i, row in enumerate(whole.owners) if row[6] == joint[0]), None)
            return 0.
        mine, best = self.cage.nodes, None
        for row in whole.owners:
            n = whole.nodes[row[3]:row[3]+row[2]]
            if row[6] == joint[0] and len(n) == len(mine):
                n = n-joint[1]; far = np.linalg.norm(n-mine, axis=1).max(); best = min(best or (far, n, row[5]), (far, n, row[5]), key=lambda x: x[0])
        if best is None:
            fail(f"{self.stem}: the car has no damage cage of this kind on the part's joint")
        self.first = best[2]
        if best[0] > 1e-3:
            self.cage.nodes = best[1].astype("<f4"); f = self.files[""]; f.v[self.cage.nodes_at:self.cage.nodes_at+12*len(mine)] = self.cage.nodes.tobytes()
        return best[0]

    def replace(self, p, q, w, f, name, picture=None):
        """{file name: bytes}; w: part number of each corner; picture: (donor, look of partpicture.source, places on it, folder for work), or None"""
        from complex_drawable import DrawableWriter
        from types import SimpleNamespace
        out = {}; self.miss = 0.
        for tier, frag in self.files.items():
            bounds, corner = [], struct.unpack_from("<3f", frag.v, frag.draw+48); was = []; shader = partpicture.put(frag, tier, picture[0], picture[1], picture[3]) if picture else None
            for lod in range(4):
                if not struct.unpack_from("<Q", frag.v, frag.draw+80+8*lod)[0]:
                    continue
                level = frag.ptr(frag.draw+80+8*lod); model = frag.ptr(frag.ptr(level))
                if struct.unpack_from("<H", frag.v, level+8)[0] != 1:
                    fail(f"{self.stem}{tier}: more than one model at a level")
                was.append(struct.unpack_from("<3f", frag.v, frag.ptr(model+24))); shape = thinned(p, q, np.arange(len(p)) if picture else w, f, len(f) if picture else TRIANGLES[tier][len(bounds)])
                bounds.append([self.geometry(frag, model, *shape[:4], (shader, picture[2], partpicture.CORNER[tier]) if picture else None)])
                print(f"  {name}{tier} level {lod}: {len(shape[3])} triangles, {len(shape[0])} corners"+(f", cells of {1000*shape[4]:.0f} mm" if shape[4] else ""))
            DrawableWriter.streaming_rows(SimpleNamespace(f=frag), bounds)
            # a stock part's own box is shifted against its mesh; the shift stays (partboxes.py)
            shift = np.array(corner)-np.min(was, 0); lo = np.min([b[0][0] for b in bounds], 0)+shift; hi = np.max([b[0][1] for b in bounds], 0)+shift; mid = (lo+hi)/2
            struct.pack_into("<4f", frag.v, frag.draw+32, *mid, float(np.linalg.norm(hi-mid))); struct.pack_into("<3f", frag.v, frag.draw+48, *lo); struct.pack_into("<3f", frag.v, frag.draw+64, *hi)
            self.rename(frag, *((self.stem+tier, name+tier) if self.named(frag) == self.stem+tier else (self.stem, name)))
            out[name+tier] = bytes(frag.finish())
        return out

    @staticmethod
    def named(frag):
        at = frag.ptr(0xa8); return bytes(frag.v[at:frag.v.index(0, at)]).decode()

    @staticmethod
    def rename(frag, old, new):
        if struct.unpack_from("<Q", frag.v, 16)[0]:
            return frag.rename_vehicle(old, new)
        from fragment_names import write_drawable_name    # the parts of the front lid have no body for physics, and so no second place with the name
        from reference_fragment import append
        frag.link(0xa8, append(frag.v, new.encode()+b"\0")); at = append(frag.v, bytes(len(new)+5)); frag.v[:] = write_drawable_name(frag.v, old, new, string_offset=at, reserved_size=len(new)+5)

    def maps(self, frag, model, p):
        """the stock part's two map positions of each corner (channels 30 and 31), carried over to other corners: the nearest stock corner's, and for the second one its slope
        as well. The second is a straight projection of the bumper that tells the game along which line it tears; the same number for all corners pulls the loose part into strips (E082)"""
        from position_buffer import decode_positions
        x, a = [], {14: [], 15: []}
        for i in range(struct.unpack_from("<H", frag.v, model+16)[0]):
            vb = frag.ptr(frag.ptr(frag.ptr(model+8)+8*i)+8); start = struct.unpack_from("<Q", frag.v, vb+24)[0]-0x60000000; words = struct.unpack_from("<20I", frag.p, start); n = struct.unpack_from("<Q", frag.v, frag.ptr(vb+64)+312)[0] >> 10
            if not (words[14] and words[15]):
                continue
            x.append(decode_positions(frag.p, start, 4*struct.unpack_from("<I", frag.v, vb+8)[0], n).astype(float))
            for s in a:
                a[s].append(np.frombuffer(frag.p, "<i2", 2*n, start+(words[s] >> 8)*2).reshape(-1, 2)/8192)
        if not x:
            return {s: bytes(4*len(p)) for s in a}
        x = np.concatenate(x); one, two = (np.concatenate(a[s]) for s in (14, 15)); used = np.abs(two-[0, 1]).max(1) > .01   # (0, 1): bolts and brackets, outside the map
        if used.sum() < 4:
            used[:] = True
        x, one, two = x[used], one[used], two[used]; row = np.c_[x, np.ones(len(x))]; dice, best = np.random.default_rng(0), np.zeros(len(x), bool)
        def straight(s, hold=.03):   # a thin part says little about the slope across its thickness: held near 0 unless the corners are clear about it
            return np.linalg.lstsq(np.r_[row[s], np.c_[hold*max(s.sum(), 1)**.5*np.eye(3), np.zeros(3)]], np.r_[two[s], np.zeros((3, 2))], rcond=None)[0]
        slope = straight(np.ones(len(x), bool)); miss = np.abs(row@slope-two).max(1); best = miss < .03
        if miss.mean() > .012:
            # upper and lower side can lie in two places of the map: all corners take the one that holds more of the stock corners, so that no triangle runs across
            best[:] = False
            for _ in range(600):
                pick = dice.choice(len(x), 4, replace=False); fits = np.abs(row@np.linalg.lstsq(row[pick], two[pick], rcond=None)[0]-two).max(1) < .006
                best = fits if fits.sum() > best.sum() else best
            slope = straight(best); best = np.abs(row@slope-two).max(1) < .012
        self.sheet, self.slope = float(best.mean()), slope
        x, one, two = x[best], one[best], two[best]; near = np.concatenate([np.linalg.norm(x[None]-p[i:i+500, None], axis=2).argmin(1) for i in range(0, len(p), 500)])
        two = two[near]+(p-x[near])@slope[:3]
        return {s: np.rint(np.clip(v*8192, -32768, 32767)).astype("<i2").tobytes() for s, v in ((14, one[near]), (15, two))}

    def geometry(self, frag, model, p, q, w, f, picture=None):
        """puts the shape into the first geometry of a level, which becomes its only one; returns its box. picture: (number of the shader, places on the picture of all corners,
        values per corner); w then names each corner's row in those places"""
        from meshlet_buffer import encode_meshlets
        from position_buffer import encode_positions
        from reference_fragment import PHYSICAL, append
        from surface_frame import tangents
        from vertex_attributes import encode_uv, normal_word, tangent_word
        cell = None
        if picture:
            at = picture[1][w]; w = np.full(len(p), picture[2][0])
        if not picture and self.cage and len(self.cage.cells) == 3:                    # the cages of the two bumpers, the only ones that tear under a part
            p, q, w, f, cell = cut(p, q, w, f, self.cage)
        old = frag.ptr(frag.ptr(model+8)); vb = frag.ptr(old+8); holder = frag.ptr(old+64); ib = frag.ptr(holder); decl = frag.ptr(vb+64); v, n = frag.v, len(p)
        if n > 65535:
            fail("more than 65,535 corners")
        start = struct.unpack_from("<Q", v, vb+24)[0]-PHYSICAL; header = bytes(frag.p[start:start+128]); words = struct.unpack_from("<20I", header); had = struct.unpack_from("<Q", v, decl+312)[0] >> 10
        uv = np.median(np.frombuffer(frag.p, "<i2", 2*had, start+(words[3] >> 8)*2).reshape(-1, 2)/8192, 0) if words[3] & 255 == 0x28 else (0, 0)
        corners = [tuple(map(float, x)) for x in p]; faces = f.ravel().tolist(); data = {0: None, 1: b"".join(bytes((0, 0, 0, int(x))) for x in w), 12: b"\x40\x80\xff\x3f"*n, 13: b"\xff"*4*n, 3: encode_uv([uv]*n, 0x28), 4: encode_uv([uv]*n, 0x28), **({} if picture else self.maps(frag, model, p)),
                 2: b"".join(struct.pack("<I", normal_word(tuple(x), 0)) for x in q), 11: b"".join(struct.pack("<I", tangent_word(x)) for x in tangents(corners, [tuple(x) for x in q], at.tolist() if picture else None, faces))}
        if picture:
            data |= {3: encode_uv(at.tolist(), 0x28), 4: bytes(4*n), 12: bytes.fromhex(picture[2][1])*n, 14: bytes(4*n), 15: bytes(4*n)}
        if self.lent:                          # a part that stands far out of that body stays stiff on its joint, as the stock one does; a sticker moves with the surface below it, which the compiler treats this way
            record, miss = self.lent[0].locate_many(self.lent[1], p+self.lent[2]); far = float(miss.max()); self.miss = max(self.miss, far)
            data[17] = record.astype("<u2").tobytes() if picture or far < .05 else struct.pack("<Q", 0x8000)*n
        elif self.cage:
            record, miss = self.cage.locate_many(0, p)
            if cell is not None:
                for k in range(3):
                    if (cell == k).any():
                        record[cell == k], miss[cell == k] = one_cell(self.cage, k).locate_many(0, p[cell == k])
            record[:, 0] += self.first; data[17] = record.astype("<u2").tobytes(); self.miss = max(self.miss, float(miss.max())); self.out = float((miss > .01).mean())
        else:
            data[17] = struct.pack("<Q", 0x8000)*n
        quant, data[0] = encode_positions(corners); out = bytearray(header); out[96:128] = quant; new = frag.clone(decl, 320)
        for channel in range(52):
            width = v[decl+208+channel]
            if not width:
                continue
            place, = struct.unpack_from("<I", v, decl+4*channel); slot, = [i for i, x in enumerate(words) if x and (x >> 8)*2 == place]
            if slot not in data or len(data[slot]) != width*n:
                fail(f"{self.stem}: unknown vertex data in slot {slot}")
            at = append(out, data[slot], 4); struct.pack_into("<I", out, 4*slot, at//2 << 8 | words[slot] & 255); struct.pack_into("<I", v, new+4*channel, at)
        append(out, b"", 4); struct.pack_into("<Q", v, new+312, n << 10 | struct.unpack_from("<Q", v, decl+312)[0] & 1023)
        def buffer(like, b):
            d = frag.clone(like, 80); frag.link(d+40, frag.clone(frag.ptr(like+40), 32)); struct.pack_into("<I", v, d+8, len(b)//4); struct.pack_into("<Q", v, d+24, PHYSICAL+append(frag.p, b, 16)); return d
        # A part has no list of joints per corner. ONE_JOINT says so, with the joint's number (0) in the bits below; without it the game reads joints out of foreign memory
        # and the corners fly about (E077). All stock parts have both flags, and the last one in the holder as well.
        index = bytearray(encode_meshlets(corners, faces)); struct.pack_into("<I", index, 0, struct.unpack_from("<I", index)[0] | ONE_JOINT | PACKED); index = bytes(index); a = buffer(vb, out); frag.link(a+64, new); h = frag.clone(holder, 16); frag.link(h, buffer(ib, index))
        groups, count, entries = struct.unpack_from("<III", index); struct.pack_into("<HHI", v, h+8, groups & 65535, count, 1 << 31 | entries << 8 | v[h+12])
        g = frag.clone(old, 80); frag.link(g+8, a); frag.link(g+64, h); struct.pack_into("<Q", v, g+48, mmh3.hash64(bytes(out)+index, signed=False)[0])
        # one geometry: the first entries of the lists of geometries, materials and joint masks are the ones that count
        frag.link(frag.ptr(model+8), g); struct.pack_into("<HH", v, model+16, 1, 1); struct.pack_into("<H", v, model+54, 1)
        if picture:
            struct.pack_into("<H", v, frag.ptr(model+32), picture[0])
        lo, hi = p.min(0), p.max(0); box = struct.pack("<8f", *lo, 0, *hi, 0); at = frag.ptr(model+24); v[at:at+64] = box*2
        return tuple(map(float, lo)), tuple(map(float, hi))


def numbers(stem, names):
    """part number for each material name; p0 is the number the stock part uses most"""
    v = Part.stock[stem].files["_hi"]; g = v.ptr(v.ptr(v.ptr(v.ptr(v.ptr(v.draw+80)))+8)); vb = v.ptr(g+8); start = struct.unpack_from("<Q", v.v, vb+24)[0]-0x60000000
    n = struct.unpack_from("<Q", v.v, v.ptr(vb+64)+312)[0] >> 10; at = start+(struct.unpack_from("<I", v.p, start+4)[0] >> 8)*2; paint = Counter(np.frombuffer(v.p, "u1", 4*n, at)[3::4].tolist()).most_common(1)[0][0]
    out = {}
    for name in set(names):
        m = re.match(r"p(\d+)\b", name); out[name] = (int(m[1]) or paint) if m else OTHER
    return out, paint


def wheel_steps(what, axle, every=False):
    """{millimetres: (slot, part)} of the shared parts for the wheels: the part with the fewest other features; every: {part: millimetres} of all of them"""
    import where
    from schema import nm
    kind, label = kind_of("CVehicleModData"), dict(spacing="Spacing", width="width"); file = f"_common/wheel_{what}{axle and '_'+axle}s"
    m = re.match(r"row (\d+) off (0x\w+) stored (\d+)", where.files()[file]); c = Body(where.unpack(int(m[2], 16), int(m[3]))); value, best, all_ = {}, {}, {}
    for k in S:
        fields = {nm(N, x["name"]) for x in S[k]["fields"]} if S[k].get("fields") else ()
        if label[what] in fields and "axle" in fields:
            for o in c.rows(k):
                r = {nm(N, x): v for x, v in c.record(k, o).items()}; value[r["name"]] = r[label[what]]
    for o in c.rows(kind):
        r = {nm(N, x): v for x, v in c.record(kind, o).items()}; hit = {round(1000*value[x]) for x in r["Features"] if x in value}
        if len(hit) == 1:
            mm = hit.pop(); all_[r["name"]] = mm
            if (len(r["Features"]), r["name"]) < best.get(mm, ((99, ""),))[0]:
                best[mm] = (len(r["Features"]), r["name"]), r["slot"], r["name"]
    return all_ if every else {mm: v[1:] for mm, v in best.items()}


def wheel_parts(want):
    """shared parts of the game that give this spacing and width: one for each axle, and one for both only if those don't reach; their steps add up. {slot: part}
    The slots of one axle first, because upgrades bought later go into the common one and would throw ours out."""
    unknown = set(want)-{f"{a}_{b}" for a in ("spacing", "width") for b in ("front", "rear")}
    if unknown: fail(f"[wheels]: {', '.join(sorted(unknown))} unknown")
    out = {}; steps = wheel_steps
    for what in ("spacing", "width"):
        need = [round(1000*want.get(f"{what}_{a}", 0)) for a in ("front", "rear")]
        if any(need):
            both, front, rear = steps(what, ""), steps(what, "front"), steps(what, "rear"); both[0] = front[0] = rear[0] = None
            ways = [(g != 0, abs(g), g) for g in both if need[0]-g in front and need[1]-g in rear]
            if not ways: fail(f"[wheels]: no shared parts give {what} {need} mm")
            g = min(ways)[2]; out |= dict(x for x in (both[g], front[need[0]-g], rear[need[1]-g]) if x)
    return out


def stem_of(b, models, parts, name):
    """(record of the stock part, its element, element's name) for the name of its model"""
    want = f"#{h64(name):016x}"; e = [k for k, (_, r) in models.items() if r["Asset"] == want]
    p = [k for k, (_, r) in parts.items() if e and e[0] in r[ELEMENTS]]
    if len(e) != 1 or not p:
        fail(f"no stock part with the model {name}")
    return p[0], e[0]


def check_part_keys(src, body, prefix, wanted):
    if not wanted:
        return
    claims = []
    for part in wanted:
        slug = part["id"]
        if not re.fullmatch("[a-z][a-z0-9_]{1,40}", slug):
            fail(f"part {slug}: small letters and digits")
        name = f"{prefix}_{slug}"
        claims.append(("name", joaat(name), name))
        if ("name" in part) != ("price" in part) or "name" in part and not (0 < len(part["name"].encode()) <= 64 and part["name"].isprintable() and type(part["price"]) is int and 0 < part["price"] <= 100_000_000):
            fail(f"part {slug}: a name of at most 64 letters and a price in whole dollars, or neither")
        if "name" in part:
            item, label = shop_keys(name)
            claims.extend((("item", item, name), ("label", label, name)))

    reserved = stock_item_keys() or set()
    reserved.update(key for row in mod_rows(body, "CVehicleModData", ("name", "I"), ("itemId", "I")) for key in row)
    reserved.update(name for name, in mod_rows(body, "CVehicleModElementData", ("name", "I")))
    reserved.update(key for row in mod_rows(body, "CVehicleSpecData", ("itemId", "I"), ("gameName", "I")) for key in row)
    reserved.update(key for row in own_items(src) for key in row)
    reserved.update(map(joaat, language_labels(src)))
    clashes = part_key_conflicts(claims, reserved-{0})
    if clashes:
        fail("; ".join(clashes))


def main():
    src, dst, car = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]; recipe = Path(sys.argv[4]); project = Path(sys.argv[5]) if len(sys.argv) > 5 else None
    toml = tomllib.loads(recipe.read_text()); wanted = toml.get("part", []); drop = toml.get("parts", {}).get("drop", "")
    if dst.exists():
        fail(f"{dst} exists")
    from damage_lattice import bind_matrices
    from reference_fragment import ReferenceFragment
    model = src/"sdk_addons"/f"{car}.zft"; prefix = car
    if not model.exists():                      # a stock car: only its list of parts gets longer
        model = donorfacts.DONORS/f"{car}.zft"; prefix = "own_"+car
        if drop or project or not model.exists():
            fail(f"{car} is not in the set. For a stock car: no [parts] drop, no project, and its file from donors.py")
    body = zlib.decompressobj().decompress((src/"startup.deflate").read_bytes()); t = Table(body); b = t.body
    check_part_keys(src, b, prefix, wanted)
    whole = ReferenceFragment(model); bind = bind_matrices(whole); joints = [n for n, _ in anatomy.joints(Map(car, *sections(model)[1:]))]; place = {joaat(n.lower()): i for i, n in reversed([*enumerate(joints)])}
    parts, models = rows(b, "CVehicleModData"), rows(b, "CVehicleModElementData")
    family, = [o for o in b.rows(FAMILY) if b.u("Q", o+field(FAMILY, "vehicleType")["at"])[0] == h64(car)]; ids = {k for k in (*parts, *models)}
    files, refs, added, patches, Part.stock, sold, spots = {}, [], [], [], {}, [], {}; made = {}; donor = car if prefix != car else toml.get("donor", "vitello")
    at = lambda kind, name: field(kind, name)["at"]
    for w in wanted:
        name = f"{prefix}_{w['id']}"; stem = w["like"]; bare = re.fullmatch("[0-9a-f]{8}", stem) is not None
        if bare and (stem not in parts or not all("base" in w | x for x in w.get("pieces", [{}]))):
            fail(f"part {w['id']}: like = {stem} must be the number of a stock part, and each piece then needs a base")
        part, like = (stem, next(iter(parts[stem][1][ELEMENTS]), None)) if bare else stem_of(b, models, parts, stem); po, pr = parts[part]; made[name] = []
        for i, piece in enumerate(w.get("pieces", [{}])):
            own = w | piece; called = f"{name}_{i+1}" if i else name; base = own.get("base", stem); made[name].append(called)
            if "%08x" % joaat(called) in ids or struct.pack("<Q", h64(called)) in body:
                fail(f"part {w['id']}: somebody else has the name {called}")
            ids.add("%08x" % joaat(called)); origin = stem_of(b, models, parts, base)[1]; hung = models[origin][1][JOINT]; eo, er = models[like or origin]
            one = Part(base); Part.stock[base] = one; joint = own.get("joint", hung or "Chassis"); j = place.get(key(joint) if joint != "Chassis" else joaat("chassis"))
            if j is None:
                fail(f"part {w['id']}: the car has no joint {joint}")
            moved = one.follow(whole, (j, bind[j][3, :3])); mesh = own.get("mesh", w["id"]); source = recipe.parent/own["file"]
            p, q, mats, f, spot = shape(source, [mesh] if isinstance(mesh, str) else mesh, project, own.get("material"))
            far = p.min(0), p.max(0); back = np.linalg.inv(bind[j]); p = p@back[:3, :3]+back[3, :3]; q = q@back[:3, :3]
            table = {own["material"]: 0} if "material" in own else numbers(base, mats)[0]
            print(f"{called}: like {stem}{f' on the base of {base}' if base != stem else ''}, on {joints[j]}, {len(f)} triangles, from {np.round(far[0], 2).tolist()} to {np.round(far[1], 2).tolist()}; "+(f"with the picture of {own['material']}" if "material" in own else ", ".join(f"{k or '(none)'} -> {v}" for k, v in sorted(table.items())))+(f"; cage follows the car's, {100*moved:.0f} cm" if moved > 1e-3 else ""))
            picture = (donor, partpicture.source(source, own["material"]), spot, locations.WORK/"pictures"/called) if "material" in own else None
            files |= one.replace(p, q, np.array([table[m] for m in mats]), f, called, picture); spots[called] = bind[j][3, :3]
            if one.cage or one.lent:
                print(f"  damage cage: corners up to {100*one.miss:.0f} cm outside"+(", so it stays stiff" if one.lent and not picture and one.miss >= .05 else ""))
            # element, part and model record: copies of the stock part's, with our names
            row = bytearray(b.b[eo:eo+S[ELEMENT]["size"]]); struct.pack_into("<I", row, at(ELEMENT, "name"), joaat(called)); struct.pack_into("<Q", row, at(ELEMENT, "Asset"), h64(called))
            if "joint" in own or base != stem:        # a stock part on the chassis names no joint
                struct.pack_into("<I", row, at(ELEMENT, JOINT), key(own["joint"]) if "joint" in own else key(hung) if hung else 0)
            if "hides" in own or not like:
                hide = [key(x) for x in own.get("hides", ())]; struct.pack_into("<IIQ", row, at(ELEMENT, "hideBones"), len(hide), len(hide), t.add(0x4a, struct.pack(f"<{len(hide)}I", *hide)) if hide else 0)
            refs.append(t.add(int(ELEMENT, 16), row))
            c = Body(donorfacts.catalog(base)[2]); o, = [o for o in c.rows(MODEL) if c.u("Q", o+8)[0] == h64(base)]; row = bytearray(t.graft(c, MODEL, o)); struct.pack_into("<Q", row, at(MODEL, "name"), h64(called))
            ref, = struct.unpack_from("<Q", row, at(MODEL, "Renderable")); names = next(x for x in S["a73568b2"]["fields"] if x["type"] == "array"); _, _, r = array(names, names["at"])
            record = t.more[ref & 4095]; inside = (ref >> 20)-t.t[(ref & 4095)-1][1]; to, = struct.unpack_from("<Q", record, inside+r); struct.pack_into("<3Q", t.more[to & 4095], (to >> 20)-t.t[(to & 4095)-1][1], *(h64(called+x) for x in ("_hi", "_mid", "")))
            lo, hi = p.min(0)-partboxes.MARGIN, p.max(0)+partboxes.MARGIN; struct.pack_into("<8f", row, at(MODEL, "boundingBox"), *lo, 0, *hi, 0); refs.append(t.add(int(MODEL, 16), row))
        row = bytearray(b.b[po:po+S[PART]["size"]]); struct.pack_into("<I", row, at(PART, "name"), joaat(name))
        follows = key(w["item"]) if "item" in w else struct.unpack_from("<I", row, at(PART, "itemId"))[0]; item = follows
        if "name" in w:
            item, label = shop_keys(name); sold.append((f"{item:08x}\t{follows:08x}\t{joaat(name):08x}\t{h64(name):016x}\t{w['price']}\t{label:08x}\n", f"vsdk_part_{name}\t{w['name']}\n"))
            print(f"  shop item {item:08x} \"{w['name']}\", ${w['price']:,}, follows {follows:08x}")
        struct.pack_into("<I", row, at(PART, "itemId"), item)
        if "slot" in w:
            struct.pack_into("<I", row, at(PART, "slot"), key(w["slot"]))
        if "category" in w:
            struct.pack_into("<I", row, at(PART, "category"), key(w["category"]) if w["category"] else 0)
        if "shops" in w:
            if not w["shops"] or not all(type(x) is int and 0 <= x < 21 for x in w["shops"]):
                fail(f"part {w['id']}: shops takes numbers from 0 to 20")
            struct.pack_into("<I", row, at(PART, "modShopAvailability"), sum(1 << x for x in set(w["shops"])))
        if not like:                            # the look a livery without a shape stands for
            row[at(PART, "Features"):at(PART, "Features")+16] = bytes(16)
        own = made[name]; struct.pack_into("<IIQ", row, at(PART, ELEMENTS), len(own), len(own), t.add(0x4a, struct.pack(f"<{len(own)}I", *map(joaat, own)))); refs.append(t.add(int(PART, 16), row)); added.append(joaat(name))
    # the car's list of parts
    f = field(FAMILY, "usableMods"); n, cap, r = array(f, family+f["at"]); count, = b.u("I", n); ref, = b.u("Q", r); _, o = address(ref, b.t, 4*count); have = list(b.u(f"{count}I", o)); gone = set()
    if drop == "shaped":
        stock = Body(startup()); theirs = Counter(x for o in stock.rows(FAMILY) for x in set(stock.record(FAMILY, o)[f["name"]])); k = {int(x, 16): v for x, (_, v) in parts.items()}
        gone = {x for x in have if x in k and theirs["%08x" % x] == 1 and any(e in models for e in k[x][ELEMENTS])}
    elif drop:
        fail(f"drop = {drop!r}: only \"shaped\" is known")
    new = [x for x in have if x not in gone]+added; lent = []
    if prefix != car:       # the game reads a stock car's record again from the car's own file, so the mod makes the list longer in the running game (parts.rs, E080)
        mark = 0xcbf29ce484222325
        for x in struct.pack(f"<{count}I", *have): mark = (mark ^ x)*0x100000001b3 & (1 << 64)-1
        lent = [f"{b.u('I', family+field(FAMILY, 'name')['at'])[0]:08x}\t{count}\t{mark:016x}\t{x:08x}\n" for x in added]
    else: patches.append((family+f["at"], struct.pack("<IIQ", len(new), len(new), t.add(0x4a, struct.pack(f"<{len(new)}I", *new)))))
    if toml.get("wheels"):
        import slots
        if prefix != car: fail("[wheels] is for add-ons: a stock car's looks stay as they are")
        worn = wheel_parts(toml["wheels"]); known = slots.shared(); look, n = kind_of("CVehiclePresetData"), 0; f = field(look, "defaultMods")
        for o in b.rows(look):
            if b.record(look, o)[field(look, "Handling")["name"]] in (car, f"#{h64(car):016x}", "%08x" % joaat(car)):
                c, cap, r = array(f, o+f["at"]); count, = b.u("I", c); ref, = b.u("Q", r); _, w = address(ref, b.t, 4*count); keep = [x for x in b.u(f"{count}I", w) if known.get("%08x" % x, ("",))[0] not in worn]
                keep += [int(x, 16) for x in worn.values()]; patches.append((o+f["at"], struct.pack("<IIQ", len(keep), len(keep), t.add(0x4a, struct.pack(f"<{len(keep)}I", *keep))))); n += 1
        if not n: fail(f"no look of {car} found")
        print(f"wheels: {' '.join(worn.values())} in {n} look(s)")
    t.register(refs); out = t.build(patches); unchanged(body, out, patches); packed = pack(out)
    shutil.copytree(src, dst, copy_function=lambda a, b: subprocess.run(["cp", "--reflink=auto", a, b], check=True)); (dst/"startup.deflate").write_bytes(packed)
    with open(dst/"resources.tsv", "a") as x:
        for name, data in files.items():
            (dst/"sdk_addons"/f"{name}.zft").write_bytes(data); x.write(f"{name}.zft\t{h64(name):016x}\n")
    for file, lines in ("own-items.tsv", [x for x, _ in sold]), ("own-lists.tsv", lent), ("vehicles.lang", [x for _, x in sold]):      # read by parts.rs and by labels.rs of the mods
        if lines:
            old = (dst/file).read_text() if (dst/file).exists() else ""; (dst/file).write_text(old+("\n" if old and not old.endswith("\n") else "")+"".join(lines))
    meta = dst/"changesets/ccs_core_vehicle_nonrpf.meta"; x = meta.read_bytes(); meta.write_bytes(x.replace(b"</fileList>", "".join(f"<Item><filename>common:/sdk_addons/{n}.zft</filename><fileType>STREAMING_FILE</fileType></Item>" for n in files).encode()+b"</fileList>"))
    index = json.loads((dst/"index.json").read_text()); index["body"] = hashlib.sha256(out).hexdigest(); index["stagedFiles"] = {p: hashlib.sha256((dst/p).read_bytes()).hexdigest() for p in [*index["stagedFiles"], *(f"sdk_addons/{n}.zft" for n in files)]}
    (dst/"index.json").write_text(json.dumps(index, indent=2)); check(dst, car, files, out, new, spots, made)
    print(f"{len(added)} parts added, {len(gone)} of the donor's taken out of the list, {len(new)} in it; all other records unchanged; {t.left} bytes left in the table")


def cells(car, stem):
    """{joint of the car: [first and last cell of its body, first and last cell named by the part's corners]}, or {joint: None} for corners that hang on the joint alone"""
    from stations import surfaces, take
    m = Map(car); names, bodies, out = [n for n, _ in anatomy.joints(m)], anatomy.bodies(m), {}
    f = Part(stem).files["_hi"]
    for _, _, n, ch, _ in surfaces(f.v, f.p):
        for c in np.unique(take(f.p, n, ch[33], "<u2", 4)[:, 0]).tolist():
            body = next((x for x in bodies if x[5] <= c < x[5]+x[4]), None); a = out.setdefault(names[body[6]] if body else "joint", [body[5], body[5]+body[4]-1, c, c] if body else None)
            if a:
                a[2:] = min(a[2], c), max(a[3], c)
    return out


def borders(path):
    """[(triangles, how many of them hang on two cells)] of each surface of a part that has such triangles; for parts on a bumper"""
    from farshape import triangles
    from stations import surfaces, take
    _, v, g = sections(path); m = Map(path.stem, v, g)
    for level in range(4):
        for _, _, n, ch, buffer in surfaces(v, g, [level]) if struct.unpack_from("<Q", v, m.ptr(0x18)+80+8*level)[0] else ():
            r = take(g, n, ch[33], "<u2", 4)[:, 0].astype(int)
            if r.max() < 0x8000:
                t = r[triangles(m, buffer[0])]; two = int((t.min(1) != t.max(1)).sum())
                if two:
                    yield len(t), two


def off_cage(folder, car, name, joint):
    """how far, in metres (middle value), the corners of a built part lie from the place their damage records name in the car's cage; None: they hang on the joint alone.
    joint: place of the part's joint in the car"""
    from damage_lattice import RIGID, Lattice
    from position_buffer import decode_positions
    from reference_fragment import ReferenceFragment
    from stations import surfaces, take
    model = folder/"sdk_addons"/f"{car}.zft"; whole = ReferenceFragment(model if model.exists() else donorfacts.DONORS/model.name)     # a stock car isn't in the set
    if not struct.unpack_from("<Q", whole.v, 160)[0]:
        return None
    lat, far = Lattice(whole), []
    for tier in TIERS:
        f = ReferenceFragment(folder/"sdk_addons"/f"{name}{tier}.zft")
        for _, _, n, ch, buffer in surfaces(f.v, f.p):
            r = take(f.p, n, ch[33], "<u2", 4); p = decode_positions(f.p, *buffer, n)+joint
            if (r[:, 0] & RIGID).any():
                return None
            t = r[:, 1:]/65535; w = np.stack([lat.blend(x) for x in t]); far.append(np.linalg.norm((w[:, :, None]*lat.nodes[lat.cells[r[:, 0]]]).sum(1)-p, axis=1))
    return float(np.median(np.concatenate(far)))


def check(folder, car, files, body, listed, spots, made):
    """reads the result back as the game's own files are read"""
    b = Body(body, [car, *files]); parts, models = rows(b, "CVehicleModData"), rows(b, "CVehicleModElementData"); have = {r["name"]: r for _, r in rows(b, "CVehicleModResourceData").values()}
    from reference_fragment import ReferenceFragment
    for name, own in made.items():
        if parts[name][1][ELEMENTS] != own or joaat(name) not in listed:
            fail(f"{name}: records don't fit together")
    for name in files:
        f = ReferenceFragment(folder/"sdk_addons"/f"{name}.zft")
        for lod in range(4):
            if struct.unpack_from("<Q", f.v, f.draw+80+8*lod)[0]:
                g = f.ptr(f.ptr(f.ptr(f.ptr(f.ptr(f.draw+80+8*lod)))+8)); at = struct.unpack_from("<Q", f.v, f.ptr(f.ptr(g+64))+24)[0]-0x60000000
                if struct.unpack_from("<I", f.p, at)[0] >> 29 != 7:
                    fail(f"{name}: level {lod} doesn't say that all its corners hang on one joint (E077)")
        m = Map(name, *sections(folder/"sdk_addons"/f"{name}.zft")[1:]); groups, far = partboxes.outside(m)
        if far > partboxes.ROUNDING:
            fail(f"{name}: corners {far:.3f} m outside their group's sphere")
        if not name.endswith(("_hi", "_mid")):
            if models[name][1]["Asset"] != name or [*have[name]["Renderable"].values()][0] != [name+"_hi", name+"_mid", name]:
                fail(f"{name}: records don't fit together")
            base = ReferenceFragment(folder/"sdk_addons"/f"{name}.zft").v; own = struct.unpack_from("<Q", base, 160)[0]
            for tier in TIERS if own and struct.unpack_from("<H", base, own-0x50000000+0x68)[0] == 3 else ():      # three cells: on a bumper
                for of, corners in borders(folder/"sdk_addons"/f"{name}{tier}.zft"):
                    fail(f"{name}{tier}: {corners} of {of} triangles hang on two cells of a bumper's cage: strips when it tears (DAM-012)")
            off = off_cage(folder, car, name, spots[name])
            if off is not None and off > .15:   # a part may stand out of its cage a little
                fail(f"{name}: its corners lie {off:.2f} m from the place their damage records name in the car's cage: the part would bend with the wrong place (DAM-011)")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--wheels"] and len(sys.argv) == 6:
        print(*wheel_parts(dict(zip(("spacing_front", "spacing_rear", "width_front", "width_rear"), map(float, sys.argv[2:])))).values()); sys.exit()
    if sys.argv[1:2] == ["--cells"] and len(sys.argv) > 3:
        for stem in sys.argv[3:]:
            print(stem, ", ".join(f"{j}: cells {a[2]} to {a[3]} of {a[0]} to {a[1]}" if a else "on its joint alone" for j, a in cells(sys.argv[2], stem).items()))
            one = Part(stem); f = one.files["_hi"]; one.maps(f, f.ptr(f.ptr(f.ptr(f.draw+80))), np.zeros((1, 3))); s = one.slope
            print(f"  tear map: {100*one.sheet:.0f} % of the corners on one straight projection, per metre across {s[0, 0]:.3f} {s[0, 1]:.3f}, along {s[1, 0]:.3f} {s[1, 1]:.3f}, up {s[2, 0]:.3f} {s[2, 1]:.3f}")
        sys.exit()
    if len(sys.argv) < 5:
        raise SystemExit(__doc__)
    main()
