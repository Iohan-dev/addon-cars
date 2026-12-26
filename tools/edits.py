"""Works out the --write options of copycar.py for one-variable experiments on a car's model files. Prints one option.
  edits.py CAR hide JOINT...            the game no longer finds these joints by name; mesh, collision and children stay
  edits.py CAR swap JOINT JOINT         exchanges the names of two joints
  edits.py CAR kind PATTERN             lists records whose kind matches, with place and size, for --write by hand
  edits.py CAR fill PATTERN HEX [N]     overwrites record N (default: all) of that kind with repeated bytes
  edits.py CAR u32 PLACE HEX            overwrites one 32-bit number per file, or every STRIDE bytes to the end of the record
  edits.py CAR f32 PLACE FACTOR|=VALUE  scales or sets one float per file; PLACE as KIND+OFFSET[/STRIDE], see bytemap.py --list
  edits.py CAR lamp JOINT part=N|u=X|v=X...   changes the glowing surface of a lamp (stations.py): part number, station address;
                                        cN=HEX writes all bytes of vertex channel N; of=SHADER takes the surfaces of that shader instead
  edits.py CAR rebind FROM TO [of=SHADER] [in=X0,X1,Y0,Y1,Z0,Z1]   hangs all rigid mesh of joint FROM on joint TO; it stays where it is
                                        until TO moves. of, in: only surfaces of that shader, only vertices in that box (metres right, ahead, up)
  edits.py CAR lenses FILE.json [near=0.003]   hangs lens surfaces on their lamps the stock way: joint, part 11, shader 03b27476, and for every
                                        vertex the address of its place on the lamp's row of points, plain picture coordinates and tint. FILE: {lamp: [[x, y, z, u], ...]}, the lens
                                        vertices in the car's axes; only surfaces of the lamp shaders are looked at
  edits.py CAR shader FROM TO [JOINT...]  draws the surfaces of shader FROM (hash) with the car's first material of shader TO;
                                        with JOINTs only surfaces that hang on nothing else
  edits.py CAR wideflag                 sets the flag for two-byte joint numbers on the sections that have them (MES-003), as every stock file does
  edits.py CAR move JOINT[+JOINT...] X,Y,Z [alone] [stale]   moves joints by so many metres (right, ahead, up) with everything on them;
                                        mesh stays where it is. alone: the joints below stay. stale: the damage cage and the
                                        collision parts keep the old place, the fault DAM-002 describes
  edits.py CAR lift X0,X1,Y0,Y1,Z0,Z1 X,Y,Z   shifts the vertices of the collision meshes inside that box (metres right, ahead, up); drawn mesh stays
  edits.py CAR dials DONOR              ties the two dial surfaces of a new dashboard (dials.py) to the pictures of the donor's
  edits.py CAR glass own                gives every breakable pane a record made by the compiler's own_record (own-glass.patch) in place of the donor's
  edits.py --lookup CAR...              fills the joint lookup table of each car's files anew and compares it with the stored one
  edits.py CAR tyre FACTOR              scales the radius of the four tyre discs in the collision data; the brake discs stay
  edits.py CAR unflag BITS JOINT...     clears these bits (hex) in the flags of the joints
  edits.py CAR unlist0                  takes joint 0 off the joint lists of the mesh sections that name it nowhere
Several edits can be joined: edits.py CAR hide engine -- hide exhaust"""
import re, struct, sys
import stations
from bytemap import TIERS, Map
from schema import joaat


def spots(m, word):
    return [k for k in range(0, len(m.v)-3, 4) if m.v[k:k+4] == word]


def rows(m, pattern):
    return [(at, end, kind) for (sec, at), (end, kind, _) in sorted(m.claims.items()) if sec == "v" and re.search(pattern, kind)]


def refill(m, new):
    """Edits that rename joints, with the lookup table filled again: slot = hash modulo size, else the next free one, joints in order.
    An entry in another slot is never found, and the game then hangs while it loads the car (E008)."""
    at, end = next((at, end) for at, end, k in rows(m, "joint by name hash")); n = (end-at)//8
    v = bytearray(m.v)
    for k, b in new:
        v[k:k+len(b)] = b
    full = [e for i in range(n) if (e := struct.unpack_from("<II", v, at+8*i))[0] != 0xffffffff]
    table = [(0xffffffff, 0)]*n
    for h, j in sorted(full, key=lambda e: e[1]):
        i = h % n
        while table[i][0] != 0xffffffff:
            i = (i+1) % n
        table[i] = (h, j)
    out = [(k, b) for k, b in new if not at <= k < end]
    return out+[(at+8*i, struct.pack("<II", *e)) for i, e in enumerate(table)]


def unfindable(m):
    """Joints the game would not find: from hash modulo size on, the search meets a free slot before the joint. The order in which
    joints with the same slot were filed does not matter (the Corsa of a public mod has another order and works)."""
    at, end = next((at, end) for at, end, k in rows(m, "joint by name hash")); n = (end-at)//8
    T = [struct.unpack_from("<II", m.v, at+8*i) for i in range(n)]; lost = []
    for h, j in T:
        if h == 0xffffffff:
            continue
        i = h % n
        for _ in range(n):
            if T[i][0] in (h, 0xffffffff):
                break
            i = (i+1) % n
        if T[i] != (h, j):
            lost.append(j)
    return lost


def edit(m, op, args):
    if op == "hide":
        out = []
        for j in args:
            h = joaat(j); at = spots(m, struct.pack("<I", h))
            if len(at) < 2:
                raise SystemExit(f"{m.name}: {j} found {len(at)} times")
            out += [(k, struct.pack("<I", joaat(j+"_hidden"))) for k in at]
        return refill(m, out)
    if op == "swap":
        a, b = (struct.pack("<I", joaat(j)) for j in args)
        return refill(m, [(k, b) for k in spots(m, a)]+[(k, a) for k in spots(m, b)])
    if op == "fill":
        r = rows(m, args[0]); byte = bytes.fromhex(args[1])
        r = [r[int(args[2])]] if len(args) > 2 else r
        return [(at, (byte*((end-at)//len(byte)+1))[:end-at]) for at, end, _ in r]
    if op in ("f32", "u32"):
        kind, off, stride = re.fullmatch(r"(.*)\+(0x[0-9a-f]+|\d+)(?:/(\d+))?", args[0]).groups(); out = []
        for at, end, _ in rows(m, kind):
            for k in range(at+int(off, 0), end, int(stride) if stride else end-at):
                if k+4 > end:
                    continue
                if op == "u32":
                    out.append((k, struct.pack("<I", int(args[1], 16)))); continue
                old, = struct.unpack_from("<f", m.v, k)
                out.append((k, struct.pack("<f", float(args[1][1:]) if args[1][0] == "=" else old*float(args[1]))))
        return out
    if op == "lamp":
        from anatomy import joints
        names = [n for n, _ in joints(m)]
        if args[0] not in names:
            print(f"{m.name}: no joint {args[0]}, left as it is", file=sys.stderr); return []
        j = names.index(args[0]); want = dict(a.split("=") for a in args[1:]); out = []
        kinds = {int(want.pop("of"), 16)} if "of" in want else stations.LAMPS
        for _, kind, n, ch, _ in stations.surfaces(m.v, m.p):
            if kind in kinds and stations.UV15 in ch and stations.JOINT in ch:
                for i in (stations.joint_of(m.p, n, ch) == j).nonzero()[0]:
                    for k, x in want.items():
                        if k[0] == "c":
                            if int(k[1:]) in ch and ch[int(k[1:])][1] == len(bytes.fromhex(x)):
                                out.append((f"g{ch[int(k[1:])][0]+len(bytes.fromhex(x))*i:#x}", bytes.fromhex(x)))
                            continue
                        at, data = (ch[stations.COLOUR][0]+4*i+3, bytes([int(x)])) if k == "part" else \
                                   (ch[stations.UV15][0]+4*i+2*"uv".index(k), struct.pack("<h", round(float(x)*8192)))
                        out.append((f"g{at:#x}", data))
        return out
    if op == "rebind":
        from anatomy import joints
        names = [n for n, _ in joints(m)]; want = dict(x.split("=") for x in args[2:]); out = []
        if args[1] not in names:
            print(f"{m.name}: no joint {args[1]}, left as it is", file=sys.stderr); return []
        a, b = (names.index(j) for j in args[:2])
        for _, kind, n, ch, buffer in stations.surfaces(m.v, m.p):
            at, width = ch.get(stations.JOINT, (0, 0))
            if width in (1, 2) and int(want.get("of", "0"), 16) in (0, kind):
                hit = stations.joint_of(m.p, n, ch) == a
                if "in" in want and hit.any():
                    import numpy as np
                    from position_buffer import decode_positions
                    box = np.array(want["in"].split(","), float).reshape(3, 2); xyz = decode_positions(m.p, *buffer, n)
                    hit = hit & (xyz >= box[:, 0]).all(1) & (xyz <= box[:, 1]).all(1)
                hit = hit.nonzero()[0]
                if len(hit) and b >= 256**width:
                    print(f"{m.name}: {len(hit)} vertices can't name joint {b}, left as they are", file=sys.stderr); continue
                out += [(f"g{at+width*i:#x}", int(b).to_bytes(width, "little")) for i in hit]
        d = m.ptr(0x18)  # each mesh section lists the joints it may use (144 bytes, one bit per joint): a joint not listed is not drawn
        for level in range(4):
            top = m.ptr(d+0x50+8*level)
            for i in range(m.u("H", top+8) if top is not None else 0):
                x = m.ptr(m.ptr(top)+8*i); lists = m.ptr(x+0x28)
                for k in range(m.u("H", x+0x36)):
                    row = lists+144*k
                    if m.v[row+a//8] >> a % 8 & 1:
                        out.append((row+b//8, bytes([m.v[row+b//8] | 1 << b % 8])))
        return out
    if op == "lenses":
        return lenses(m, *args)
    if op == "shader":
        from anatomy import joints
        names = [n for n, _ in joints(m)]; old, new = (int(x, 16) for x in args[:2]); out = []
        want = {names.index(j) for j in args[2:] if j in names}
        q = lambda o: m.u("Q", o)-0x50000000
        shaders = q(q(0x18)+16); table, n = q(shaders+16), m.u("H", shaders+24)
        slot = next((i for i in range(n) if m.u("I", q(table+8*i)) == new), None)
        if slot is None:
            print(f"{m.name}: no material of shader {new:08x}, left as it is", file=sys.stderr); return []
        for place, kind, k, ch in stations.materials(m.v):
            if kind == old and (not want or stations.JOINT in ch and set(stations.joint_of(m.p, k, ch).tolist()) <= want):
                out.append((place, struct.pack("<H", slot)))
        return out
    if op == "wideflag":
        out = []
        for place, w in wide(m.v):
            at = m.u("Q", place)-0x60000000+2; flag = m.p[at]
            if w == 2 and not flag & 2:
                out.append((f"g{at:#x}", bytes([flag | 2])))
        return out
    if op == "tyre":
        discs = [at for at, _, k in rows(m, "^collision disc$")]; f = lambda at: struct.unpack_from("<f", m.v, at)[0]
        big = [at for at in discs if f(at+0x20) > .05]  # half a brake disc's width is 1.5 cm
        print(f"{m.name}: {len(big)} of {len(discs)} discs are tyres", file=sys.stderr)
        return [(at+o, struct.pack("<f", f(at+o)*float(args[0]))) for at in big for o in (0x14, 0x24, 0x28, 0x34, 0x38)]
    if op == "unflag":
        from anatomy import joints
        from jointtable import bones
        names = [n for n, _ in joints(m)]; b = bones(m); at = [b+80*names.index(j)+64 for j in args[1:]]
        return [(k, struct.pack("<I", m.u("I", k) & ~int(args[0], 16))) for k in at]
    if op == "unlist0":
        from jointlists import sections
        d = m.ptr(0x18); out = []; kept = 0
        for level, i, k, n, _, listed, named in sections(m):
            if not n or listed is None:
                continue
            x = m.ptr(m.ptr(m.ptr(d+0x50+8*level))+8*i); at = m.ptr(x+0x28)+144*min(k, n-1)
            if named is None or 0 in named or 0 not in listed:
                kept += 1; continue
            out.append((at, bytes([m.v[at] & 0xfe])))
        print(f"{m.name}: joint 0 off {len(out)} lists, {kept} left", file=sys.stderr)
        return out
    if op == "glass":
        return own_glass(m)
    if op == "dials":
        from dials import connect
        return connect(m, args[0])
    if op == "move":
        return move(m, args[0].split("+"), [float(x) for x in args[1].split(",")], "alone" in args, "stale" in args)
    if op == "lift":
        return lift(m, [float(x) for x in args[0].split(",")], [float(x) for x in args[1].split(",")])
    raise SystemExit(f"unknown edit {op}")


# What stock lenses of shader 03b27476 have at every vertex besides the address: both picture coordinates on one spot (the Emerus's day light),
# the third (0, 1), second colour 0, 128, 128, 63. With a body's own coordinates the lamp picture repeats along the lens, light and dark (E068).
PLAIN = {28: struct.pack("<hh", round(.32*8192), round(.43*8192)), 29: struct.pack("<hh", round(.01*8192), round(.99*8192)), 30: struct.pack("<hh", 0, 8192), 25: bytes((0, 128, 128, 63))}


def lenses(m, file, near="near=0.003"):
    import json
    from pathlib import Path
    import numpy as np
    from anatomy import joints
    from position_buffer import decode_positions
    names = [n for n, _ in joints(m)]; near = float(near.split("=")[1]); out = []; found = {}
    want = [(names.index(lamp), *row) for lamp, rows in json.loads(Path(file).read_text()).items() if lamp in names for row in rows]
    if not want:
        print(f"{m.name}: none of these lamps", file=sys.stderr); return []
    J, P, U = (a:=np.array(want))[:, 0].astype(int), a[:, 1:4], a[:, 4]; moved = set()
    q = lambda o: m.u("Q", o)-0x50000000; shaders = q(q(0x18)+16); table = q(shaders+16)
    slot = next((i for i in range(m.u("H", shaders+24)) if m.u("I", q(table+8*i)) == 0x03b27476), None)
    for (place, *_), (_, kind, n, ch, buffer) in zip(stations.materials(m.v), stations.surfaces(m.v, m.p)):
        if kind not in (0x5a693bbe, 0x03b27476) or not {stations.JOINT, stations.COLOUR, stations.UV15} <= set(ch):
            continue
        xyz = decode_positions(m.p, *buffer, n); d = np.array([((P-x)**2).sum(1).min() for x in xyz])**.5; hit = d < near
        if not hit.any():
            continue
        k = np.array([((P-x)**2).sum(1).argmin() for x in xyz])
        if not hit.all() or slot is None or ch[stations.JOINT][1] == 1 and J[k].max() > 255:
            print(f"{m.name}: a surface with {hit.sum()} of {n} vertices on the lenses is left as it is, joints {sorted({names[j] for j in J[k]})}", file=sys.stderr); continue
        old = stations.joint_of(m.p, n, ch); at, width = ch[stations.JOINT]
        moved |= {(int(a), int(b)) for a, b in zip(old, J[k])}; out.append((place, struct.pack("<H", slot)))
        for i, (j, u) in enumerate(zip(J[k], U[k])):
            out += [(f"g{at+width*i:#x}", int(j).to_bytes(width, "little")), (f"g{ch[stations.COLOUR][0]+4*i+3:#x}", b"\x0b"),
                    (f"g{ch[stations.UV15][0]+4*i:#x}", struct.pack("<hh", round(u*8192), 8192))]
            for c, value in PLAIN.items():
                if c in ch:
                    out.append((f"g{ch[c][0]+4*i:#x}", value))
            found[names[j]] = found.get(names[j], 0)+1
    print(f"{m.name}: lens vertices {found}", file=sys.stderr)
    return out+listed(m, moved)


def listed(m, moved):
    """Each mesh section lists the joints it may use (144 bytes, one bit per joint); a joint not listed is not drawn. (old, new) joints."""
    d = m.ptr(0x18); new = {}
    for level in range(4):
        top = m.ptr(d+0x50+8*level)
        for i in range(m.u("H", top+8) if top is not None else 0):
            x = m.ptr(m.ptr(top)+8*i); lists = m.ptr(x+0x28)
            for k in range(m.u("H", x+0x36)):
                row = lists+144*k
                for a, b in moved:
                    if m.v[row+a//8] >> a % 8 & 1:
                        new[row+b//8] = new.get(row+b//8, m.v[row+b//8]) | 1 << b % 8
    return [(at, bytes([x])) for at, x in new.items()]


def lift(m, box, by):
    """Vertices of a collision mesh are 16-bit steps between the two corners of its box, which stays: what would leave it is held at its edge."""
    import numpy as np
    head = m.ptr(0x10); c = m.ptr(head+0x20) if head is not None else None; out = []; n = held = 0
    if c is None:
        return out
    box = np.array(box).reshape(3, 2)
    for i in range(m.u("H", c+0x98)):
        b = m.ptr(m.ptr(c+0x70)+8*i)
        if m.v[b+0x10] != 4:
            continue
        top, low = (np.frombuffer(m.v, "<f4", 3, b+o) for o in (0x20, 0x30)); count = m.u("I", b+0xd0); half = np.maximum((top-low)/2, 1e-6)/32750
        q = np.frombuffer(m.v, "<i2", 3*count, m.ptr(b+0xb0)).reshape(-1, 3); at = q*half+(top+low)/2
        for k in ((at >= box[:, 0]) & (at <= box[:, 1])).all(1).nonzero()[0]:
            n += 1
            for table in (m.ptr(b+0xb0), m.ptr(b+0x78)):
                old = np.frombuffer(m.v, "<i2", 3, table+6*k); new = np.round(old+np.array(by)/half); fit = np.clip(new, -32767, 32767)
                held += int((new != fit).any()); out.append((table+6*k, fit.astype("<i2").tobytes()))
    print(f"{m.name}: {n} collision vertices shifted, {held} held at the edge of their mesh", file=sys.stderr)
    return out


def wide(v):
    """(place of the pointer to the meshlets, bytes per joint number) of each section; bit 17 of the first meshlet word says two bytes"""
    u = lambda o, t: struct.unpack_from("<"+t, v, o)[0]; q = lambda o: u(o, "Q")-0x50000000; draw = q(0x18)
    for lod in range(4):
        if u(draw+80+8*lod, "Q"):
            models = q(draw+80+8*lod)
            for k in range(u(models+8, "H")):
                m = q(q(models)+8*k)
                for i in range(u(m+16, "H")):
                    g = q(q(m+8)+8*i); yield q(q(g+64))+24, v[q(q(g+8)+64)+208+20]


def own_glass(m):
    """the table of breakable panes again, each record made from the pane's own mesh, in the cell size that fits the room of the old table"""
    import vehicle_glass as V, fit
    from anatomy import joints
    from checkcar import sections
    from glass import pane
    from locations import DONORS
    path, v, g = sections(DONORS/f"{re.sub('_(hi|mid)$', '', m.name)}.zft"); base = Map("base", v, g); base.fragment = path; child = [n for n, *_ in fit.parts(base)]  # the base file has the names of the collision parts
    names = [n for n, _ in joints(m)]; start = m.ptr(0xf0); size = m.u("I", start+8); records = V.read_windows(m.v); slots = {k: V.geometry_slot(r) for k, r in records.items()}
    for cell in (.025, .03, .035, .04, .05, .06):
        new = {k: V.own_record(r, *pane(m.v, m.p, slots[k], names.index(child[k])), cell) for k, r in records.items()}
        v = bytearray(m.v)+bytes(1 << 16)
        V.write_windows(v, new, slots)
        if int.from_bytes(v[start+8:start+12], "little") <= size:
            print(f"{m.name}: {len(new)} panes, cells of {100*cell:.1f} cm", file=sys.stderr)
            return [(start, bytes(v[start:start+size]))]
    raise SystemExit(f"{m.name}: no room for own glass records")


def move(m, names, by, alone, stale):
    """Uses the compiler's own code for moved joints (Vehicle Forge, GPL-3.0) and gives the 32-bit words that change."""
    import numpy as np
    from anatomy import joints
    from damage_lattice import settle
    from joint_pose import settle_collision, translate
    from reference_fragment import FragmentView
    f = FragmentView(bytearray(m.v), b""); q = f.ptr; sk = q(f.draw+24); desc, inv = q(sk+40), q(sk+48); B = []
    for i, (name, parent) in enumerate(joints(m)):
        a = np.eye(4); a[:, :3] = np.frombuffer(m.v, "<f4", 16, inv+64*i).reshape(4, 4)[:, :3]; a = np.linalg.inv(a)
        B.append(dict(index=i, name=name, parent=parent if parent >= 0 else None, translation=struct.unpack_from("<3f", m.v, desc+80*i+16),
                      bind_matrix=a.ravel().tolist(), pivot=a[3, :3]))
    if set(names)-{b["name"] for b in B}:
        print(f"{m.name}: no joint {names}, left as it is", file=sys.stderr); return []
    goal = {b["name"]: b["pivot"]+by for b in B if b["name"] in names}
    if alone:
        goal |= {b["name"]: b["pivot"] for b in B if b["parent"] is not None and B[b["parent"]]["name"] in names and b["name"] not in names}
    moved = translate(f, B, goal, nested=True, allow_child=lambda a, b: True)
    if not stale and struct.unpack_from("<Q", f.v, 160)[0]:
        settle(f, B, moved, children=settle_collision(f, B))
    return [(k, bytes(f.v[k:k+4])) for k in range(0, len(m.v)-3, 4) if f.v[k:k+4] != m.v[k:k+4]]


if __name__ == "__main__":
    if sys.argv[1] == "--lookup":
        for car in sys.argv[2:]:
            for t in TIERS:
                m = Map(car+t); new = refill(m, []); print(f"{car+t}: {len(new)} slots, filled anew the same: {all(m.v[k:k+len(b)] == b for k, b in new)}")
        sys.exit()
    car, rest = sys.argv[1], sys.argv[2:]
    if rest[0] == "kind":
        for t in TIERS:
            for at, end, kind in rows(Map(car+t), rest[1]):
                print(f"{t or 'base':5} {at:#8x} {end-at:#7x} {kind}")
        sys.exit()
    out = []
    for t in TIERS:
        m = Map(car+t); at = 0
        for part in " ".join(rest).split(" -- "):
            op, *args = part.split()
            out += [f"{t}:{k if isinstance(k, str) else hex(k)}:{new.hex()}" for k, new in edit(m, op, args) if isinstance(k, str) or m.v[k:k+len(new)] != new]
    print("--write="+",".join(out))
