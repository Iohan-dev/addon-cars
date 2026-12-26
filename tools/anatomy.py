"""Questions about the records of the seven cars (bytemap.py), answered in one line per file. Read-only.

  anatomy.py names      is skeleton +0x48 a search tree of the joint names?
  anatomy.py lamps      which joints does the list at skeleton +0x50 name, and in which files is it?
  anatomy.py children   does the table at composite +0x90 find each collision part by the hash in its shape (+0x18)?
  anatomy.py collnames  the collision parts' names: joaat of the joint's name + "_coll"
  anatomy.py boxes      do the turned boxes (drawable +0xb0) hold the vertices of their geometry?
  anatomy.py cage       bodies of the damage cage, their second versions, soft bodies and tearing
  anatomy.py shapes     kinds of collision shapes, in the whole-car collision and in the list by joint
  anatomy.py cuts       are the collision pieces a tree of cuts?
  anatomy.py models     models, geometries and triangles of each detail level
  anatomy.py rt         what the ray-tracing files (rtcopy.py) hold
With --types behind it: the same for the six vehicles of other types."""
import collections
import struct
import sys

import numpy as np

from bytemap import CARS, TYPES, TIERS, Map
from locations import DONORS
from position_buffer import decode_positions

HULLS = {0: "sphere", 1: "capsule", 2: "tapered capsule", 3: "box", 4: "mesh", 6: "whole car", 8: "disc", 9: "cylinder", 13: "hull", 14: "cone"}


def joints(m):
    """[(name, parent)], from the file itself."""
    s = m.ptr(m.ptr(0x18)+0x18)
    b, p, out = m.ptr(s+0x28), m.ptr(s+0x40), []
    for i in range(m.joints):
        a = m.ptr(b+0x50*i+0x30)
        out.append((m.v[a:m.v.index(b"\0", a)].decode(), m.u("h", p+2*i)))
    return out


def models(m):
    """[(level, [(vertices, triangles, material, (place, size) of the vertex buffer)])] in file order."""
    d, out = m.ptr(0x18), []
    for level in range(4):
        at = m.ptr(d+0x50+8*level)
        for i in range(m.u("H", at+8) if at is not None else 0):
            x = m.ptr(m.ptr(at)+8*i)
            rows = []
            for j in range(m.u("H", x+0x36)):
                g = m.ptr(m.ptr(x+8)+8*j)
                vb, ib = m.ptr(g+8), m.ptr(m.ptr(g+0x40))
                n = m.u("Q", m.ptr(vb+0x40)+312) >> 10
                at_p = m.u("Q", vb+0x18)-0x60000000
                rows.append((n, m.u("I", ib+8)*m.u("H", ib+0xc)//6, m.u("H", m.ptr(x+0x20)+2*j), (at_p, m.u("I", vb+8)*m.u("H", vb+0xc))))
            out.append((level, rows))
    return out


def names():
    for car in CARS:
        m = Map(car)
        s = m.ptr(m.ptr(0x18)+0x18)
        at, n = m.ptr(s+0x48), m.joints
        size = m.u("H", at+2)
        order = struct.unpack_from(f"<{n}H", m.v, at+size)
        text, name = m.v[at:at+size], [x for x, _ in joints(m)]
        ends = sum(any(x[k:].encode()+b"\0" in text for k in range(len(x))) for x in name)
        print(f"{car}: {n} joints, tree of {size} bytes, {len(set(order))} different joints after it, {ends} names end in its text")


def lamps():
    for car in CARS:
        for tier in TIERS:
            m = Map(car+tier)
            at = m.ptr(m.ptr(m.ptr(0x18)+0x18)+0x50)
            if at is None:
                print(f"{m.name}: no list")
                continue
            k, name = m.u("I", at+0x88), joints(m)
            ids, size = struct.unpack_from(f"<{k}I", m.v, at+0xb8), struct.unpack_from(f"<{k}f", m.v, at+0xb8+4*k)
            other = [name[i][0] for i in ids if "light" not in name[i][0] and "indicator" not in name[i][0]]
            missing = [x for i, (x, _) in enumerate(name) if ("light" in x or "indicator" in x) and i not in ids]
            print(f"{m.name}: {k} joints, sizes {min(size):.4f} to {max(size):.4f}, not lamps: {other}, lamp names left out: {len(missing)} {missing[:9]}")


def children():
    seen = collections.defaultdict(set)
    for car in CARS:
        m = Map(car)
        c = m.ptr(m.ptr(0x10)+0x20)
        head = m.ptr(c+0x90)
        table, pairs = m.ptr(head+8), {}
        for g in range(m.u("I", head)):
            for k in range(16):
                if m.v[table+144*g+k] < 0x80:
                    key, child = struct.unpack_from("<II", m.v, table+144*g+16+8*k)
                    pairs[child] = (key, m.v[table+144*g+k] == key & 0x7f)
        fit = 0
        for i in range(m.children):
            shape = m.ptr(m.ptr(c+0x70)+8*i)
            fit += pairs.get(i) == (m.u("I", shape+0x18), True)
            seen[m.u("I", shape+0x18)].add(car)
        print(f"{car}: {fit} of {m.children} parts found by the hash of their shape; {m.u('I', head+4)} entries")
    print("hashes in all cars:", sum(len(x) == len(CARS) for x in seen.values()), "in any:", len(seen))


# collision parts not called after a joint of their own; found by trying words, so each is a name that fits, not one read in a file
MORE = ("cover", "exhaust_midsec", "engine_fan", "engine_fan_coll_02", "chassis_coll_1", "chassis_coll_2", "chassis_coll_3", "chassis_coll_01", "window_quarter", "door_dside", "windscreen_col", "windscreen_r_col")


def collnames():
    from meta import joaat
    cars = {car: Map(car) for car in CARS}
    known = {joaat(j.lower()+"_coll"): j for m in cars.values() for j, _ in joints(m)}
    more = {joaat(x if "_col" in x else x+"_coll"): x for x in MORE}
    seen = collections.defaultdict(set)
    for car, m in cars.items():
        shapes = m.ptr(m.ptr(m.ptr(0x10)+0x20)+0x70)
        for i in range(m.children):
            seen[m.u("I", m.ptr(shapes+8*i)+0x18)].add(car)
    for h, who in sorted(seen.items(), key=lambda x: (-len(x[1]), known.get(x[0], more.get(x[0], "~")))):
        print(f"{h:08x} in {len(who)}  {known.get(h) or more.get(h, '?')}{'' if h in known else '  (not a joint)'}")
    print(f"{len(seen)} hashes: {sum(h in known for h in seen)} are a joint's name + _coll, {sum(h in more and h not in known for h in seen)} other names, {sum(h not in known and h not in more for h in seen)} unknown")


def boxes():
    for car in CARS:
        for tier in TIERS:
            m = Map(car+tier)
            b = m.ptr(m.ptr(0x18)+0xb0)
            pair = lambda o: [struct.unpack_from("<HH", m.v, m.ptr(b+o)+4*i) for i in range(m.u("H", b+o+8))]
            geos = [g for _, rows in models(m) for g in rows]
            per_level = collections.Counter(level for level, _ in models(m))
            ok = [b_-a for a, b_ in pair(0x10)] == list(per_level.values()) and [b_-a for a, b_ in pair(0x20)] == [len(r) for _, r in models(m)] and len(pair(0x30)) == len(geos)
            far = []
            for (first, end), (n, _, _, (at, size)) in zip(pair(0x30), geos):
                p, out = decode_positions(m.p, at, size, n), np.full(n, np.inf)
                for i in range(first, end):
                    q = np.frombuffer(m.v, "<f4", 20, m.ptr(b+0x40)+80*i).reshape(5, 4)[:, :3]
                    r = p@q[2:].T
                    out = np.minimum(out, np.maximum(q[0]-r, r-q[1]).max(1))
                far.append(out.max())
            print(f"{m.name}: ranges fit the models: {ok}; {len(pair(0x30))} geometries, {m.u('H', b+0x48)} boxes; vertices at most {1000*max(far):.2f} mm outside them")


NONE = 0xffff


def bodies(m):
    """Bodies of the damage cage: flags, kind, nodes, first node, cells, first cell, joint, parent body, soft body, ?, other version."""
    r = m.ptr(0xa0)
    if r is None:
        return []  # a motorcycle has no damage cage
    return [struct.unpack_from("<11H", m.v, m.ptr(r+0x30)+22*i) for i in range(m.u("H", r+0x38))]


def cage():
    for car in CARS:
        m = Map(car)
        if m.ptr(0xa0) is None:
            print(f"{car}: no damage cage, no glass data")
            continue
        r, name, row = m.ptr(0xa0), [x for x, _ in joints(m)], bodies(m)
        nodes = cells = 0
        packed = True
        for x in row:
            packed &= (x[3], x[5]) == (nodes, cells)
            nodes, cells = nodes+x[2], cells+x[4]
        packed &= nodes == m.u("H", r+0x48) and cells == m.u("H", r+0x68)
        two = {i: x[10] for i, x in enumerate(row) if x[10] != NONE}
        same = all(two.get(o) == i and row[o][6] == row[i][6] and row[o][4] == row[i][4] for i, o in two.items())
        second = [i for i, x in enumerate(row) if x[0] & 16]
        soft = {x[8]: name[x[6]] for x in row if x[8] != NONE}
        tear = [i for i in range(m.u("H", r+0x130)) if m.u("Q", m.ptr(r+0x128)+120*i+8)]
        print(f"{car}: {len(row)} bodies, nodes and cells add up: {packed}; {len(second)} are second versions, paired both ways: {same and set(second) == {max(a, b) for a, b in two.items()}}; "
              f"soft bodies {[soft.get(i) for i in range(m.u('H', r+0xf8))]}; tearing: {[name[row[i][6]] for i in tear]}")
        print("   first versions:", [name[row[i][6]] for i in sorted(two) if i < two[i]])


def shape_kinds(m):
    c = m.ptr(m.ptr(0x10)+0x20)
    table = m.ptr(c+0x70)
    return collections.Counter(HULLS[m.v[m.ptr(table+8*i)+0x10]] for i in range(m.u("H", c+0x98)))


def shapes():
    for car in CARS:
        m = Map(car)
        whole = shape_kinds(m)
        s, by = m.ptr(0x38), collections.Counter()
        if s is not None:
            t = m.ptr(s)
            by.update(HULLS[m.v[m.ptr(t+0x40*i+0x20)+0x10]] for i in range(m.u("I", s+0x10)))
        print(f"{car}: whole car {dict(whole.most_common())}; by joint {dict(by.most_common())}")


def cuts():
    for car in CARS:
        m = Map(car)
        n = collections.Counter(k for (_, _), (_, k, _) in m.claims.items() if k.startswith("collision pieces"))
        print(f"{car}: {n['collision pieces: head']} meshes with pieces, {n['collision pieces: cut into two halves']} cuts")


def levels():
    for car in CARS:
        for tier in TIERS:
            m = Map(car+tier)
            far = [m.u("f", m.ptr(0x18)+0x70+4*i) for i in range(4)]
            print(f"{m.name}: distances {far}; " + "; ".join(f"level {level}: {len(r)} geometries, {sum(x[1] for x in r)} triangles" for level, r in models(m)))


def rt():
    for car in CARS:
        for tier in TIERS:
            b = (DONORS/(car+tier+".zbft")).read_bytes()
            size = int.from_bytes(b[8:12], "little") & ~15
            h, g = b[16:16+size], b[16+size:]
            q = lambda at: int.from_bytes(h[at:at+4], "little") & 0xfffffff
            n, rows, found = q(0x10), q(0x18), models(Map(car+tier))
            sizes = [struct.unpack_from("<II", h, rows+8*i) for i in range(n)]
            turn = np.frombuffer(h, "<f4", 12*n, 0x50).reshape(n, 3, 4)
            plain = not turn[:, :, 3].any() and all(np.allclose(x[:, :3]@x[:, :3].T, np.eye(3), atol=1e-4) for x in turn)
            turned = sum(not np.allclose(x[:, :3], np.eye(3), atol=1e-4) for x in turn)
            tag, count = [w >> 16 & 255 for _, w in sizes], collections.Counter()
            want = []
            for level, _ in found:
                want.append(level << 6 | count[level] << 2)
                count[level] += 1
            if tier == "":
                want = tag
            total = sum(s for s, _ in sizes)
            per = [round(s/sum(x[1] for x in r)) for (s, _), (_, r) in zip(sizes, found)]
            print(f"{car+tier}: {n} structures for {len(found)} models; matrices are pure rotations: {plain}, {turned} turned; level and model numbers fit: {tag == want}; "
                  f"sizes add up to {total}, only zeros after: {not any(g[total:])}; bytes per triangle {per}")


if __name__ == "__main__":
    if "--types" in sys.argv:
        CARS = TYPES
    dict(names=names, collnames=collnames, lamps=lamps, children=children, boxes=boxes, cage=cage, shapes=shapes, cuts=cuts, models=levels, rt=rt)[sys.argv[1]]()
