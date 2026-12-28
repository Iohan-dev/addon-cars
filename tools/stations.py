"""Lamp stations: the points of a lamp at which the game makes its glow. Read-only.
  stations.py CAR... | all        stock cars: per lamp the number of stations and how the lens vertices with the same address lie on them
  stations.py -v CAR              every lamp
  stations.py strips              every strip of the thirteen vehicles: how far its vertices lie from the place their address names
  stations.py --model FILE CAR    the lenses of a built model FILE.zft against the catalogue of its donor CAR
The component catalogue keeps coronaPositions (x, y, z, u) and coronaLUT (joint name -> first row, number of rows, flag).
The glowing surface hangs on the lamp's own joint, under the cover (389206d1 on NAME_glass), and is drawn by 03b27476 or 29648098:
  flag 0, bulbs   03b27476, part number 11, stream 15 names the station: x = u, y = 1
  flag 0x40000, strips  03b27476 with part 11: the same address, x runs along the row of points; 29648098 has no stream 15 at all"""
import collections, struct, sys, zlib
import numpy as np
from pathlib import Path
from car import CARS, TYPES
from locations import DONORS
import donorfacts
from meta import Body, N, S, address, joaat

SLOTS = 15      # per bank of the table: 16 control bytes (0x80 = free), 15 rows of 16 bytes, 16 spare
JOINT, COLOUR, UV15 = 20, 24, 31  # vertex channels
TOTAL = [0, 0]
LAMPS = {0x03b27476, 0x29648098}


def lamp_rows(b, bank, banks):
    """{joint hash: (first, count, flag)} of so many tables of 272 bytes"""
    return {h: (first, count, flag) for i in range(banks) for s in range(SLOTS) if b[bank+272*i+s] != 0x80
            for h, _, first, count, flag in [struct.unpack_from("<IIHHI", b, bank+272*i+16+16*s)]}


def entries(b, car):
    """per entry of a component catalogue: is it the car's, its place, number of tables, points"""
    F = {N.get(int(f["name"], 16), f["name"]): f for f in S["35113883"]["fields"]}
    for r in b.rows("35113883"):
        mine = b.value(F["name"], r+F["name"]["at"]) == car; _, n, p = b.u("IIQ", r+F["coronaPositions"]["at"])
        yield mine, r, b.u("I", r+F["coronaLUT"]["at"])[0], np.frombuffer(b.b, "<f4", 4*n, address(p, b.t, 16*n)[1]).reshape(-1, 4) if mine and n else np.empty((0, 4))


def catalogue(car):
    """(points, {joint hash: (first, count, flag)}) of a stock car in the game's catalogue; there the tables of all entries follow each other in one pool"""
    b = Body(donorfacts.catalog(car)[2], [car]); own = None
    bank = next(p-0x50000000 for k, n, p in b.t if k == 0x101); end = bank+next(n for k, n, _ in b.t if k == 0x101)
    for mine, _, banks, xyz in entries(b, car):
        if mine:
            own = xyz, lamp_rows(b.b, bank, banks)
        bank += 272*banks
    if bank != end:
        raise SystemExit(f"{car}: the lookup tables do not fill their pool")
    return own


def lamp_table(b, record):
    """place of the lamp table a component record points to. The compiler puts it right before the record, but addparts.py moves the record"""
    f = next(f for f in S["35113883"]["fields"] if N.get(int(f["name"], 16)) == "coronaLUT"); return address(b.u("Q", record+f["at"]+8)[0], b.t, 1)[1]


def points(folder, car):
    """the same of an add-on in a built startup set"""
    b = Body(zlib.decompressobj().decompress((Path(folder)/"startup.deflate").read_bytes()), [car])
    return next((xyz, lamp_rows(b.b, lamp_table(b, r), banks)) for mine, r, banks, xyz in entries(b, car) if mine)


def surfaces(v, g, levels=range(4)):
    """every surface of a model: (level, shader, vertices, {channel: (place in g, bytes)}, place and size of its vertex buffer)"""
    return (x[1:] for x in walk(v, levels))


def materials(v):
    """every surface: (place of its material number in v, shader, vertices, channels)"""
    return ((x[0], *x[2:5]) for x in walk(v, range(4)))


def walk(v, levels):
    w = lambda o, t="I": struct.unpack_from("<"+t, v, o)[0]; ptr = lambda o: w(o, "Q")-0x50000000
    draw = ptr(0x18); table = ptr(ptr(draw+16)+16)
    for level in levels:
        if not w(draw+80+8*level, "Q"):
            continue
        models = ptr(draw+80+8*level)
        for k in range(w(models+8, "H")):
            m = ptr(ptr(models)+8*k); slots = struct.unpack_from(f"<{w(m+16, 'H')}H", v, ptr(m+32))
            for i, slot in enumerate(slots):
                vb = ptr(ptr(ptr(m+8)+8*i)+8); decl = ptr(vb+64); off = w(vb+24, "Q")-0x60000000
                yield ptr(m+32)+2*i, level, w(ptr(table+8*slot)), w(decl+312, "Q") >> 10, {c: (off+w(decl+4*c), v[decl+208+c]) for c in range(52) if v[decl+208+c]}, (off, 4*w(vb+8))


def take(g, n, channel, kind, width):
    return np.frombuffer(g, kind, n*width, channel[0]).reshape(n, width)


def joint_of(g, n, ch):
    return take(g, n, ch[JOINT], f"<u{ch[JOINT][1]}", 1)[:, 0] if ch.get(JOINT, (0, 0))[1] in (1, 2) else np.zeros(n, int)


def lenses(path):
    """joint name -> list of (positions, u, v, part number, shader) of every glowing surface, first detail level; u, v are nan without stream 15"""
    from anatomy import joints
    from bytemap import Map
    from checkcar import sections
    from position_buffer import decode_positions
    _, v, g = sections(Path(path)); out = collections.defaultdict(list)
    for _, kind, n, ch, buffer in surfaces(v, g, [0]):
        if kind not in LAMPS or JOINT not in ch:
            continue
        xyz = decode_positions(g, *buffer, n); ids = joint_of(g, n, ch); part = take(g, n, ch[COLOUR], "u1", 4)[:, 3]
        uv = take(g, n, ch[UV15], "<i2", 2)/8192 if UV15 in ch else np.full((n, 2), np.nan)
        for j in np.unique(ids):
            s = ids == j; out[int(j)].append((xyz[s], uv[s], part[s], kind))
    names = [n for n, _ in joints(Map(Path(path).stem, v, g))]
    return {names[j]: x for j, x in out.items()}


def main(car, path, every):
    P, L = catalogue(car); got = lenses(path); known = {joaat(n): n for n in got}; bulbs = strips = good = flags = bare = 0
    print(f"{Path(path).name}: {len(P)} stations for {len(L)} lamps in the catalogue of {car}")
    for h, (first, count, flag) in sorted(L.items(), key=lambda x: x[1]):
        name = known.get(h) or N.get(h, "%08x" % h)
        if h not in known:
            bare += 1; print(f"  {name}: {count} stations, no glowing surface") if every else None; continue
        xyz, uv, part = (np.concatenate([a[i] for a in got[name]]) for i in range(3)); kinds = {a[3] for a in got[name]}
        at = P[first:first+count]; strip = flag != 0; flags += strip == (kinds == {0x29648098} or 255 in part)
        if strip:
            strips += 1; far = max(np.linalg.norm(xyz-s[:3], axis=1).min() for s in at); ok = far < .05
        else:
            bulbs += 1; far = 0; ok = len(kinds) == 1 and (abs(uv[:, 1]-1) < 1e-3).all()
            for s in at:  # every station has vertices with its address, and lies on them
                own = xyz[abs(uv[:, 0]-s[3]) < 1e-3]; far = max(far, np.linalg.norm(own-s[:3], axis=1).min(initial=9))
            ok &= far < .05 and all(abs(at[:, 3]-u).min() < 1e-3 for u in np.unique(uv[:, 0]))
        good += bool(ok)
        if every or not ok:
            print(f"  {name}: {count} stations, {'strip' if strip else 'bulb'}, {'as described' if ok else 'NOT as described'}, farthest from its surface {far*1000:.0f} mm, parts {sorted(set(part.tolist()))}")
    TOTAL[0] += good; TOTAL[1] += bulbs+strips
    dark = sorted(n for n in got if joaat(n) not in L)
    print(f"  {good} of {bulbs+strips} lamps as described ({bulbs} bulbs, {strips} strips), flag agrees with the surface on {flags}; {bare} lamps have stations and no surface; surfaces without stations: {' '.join(dark) or 'none'}")


def strips():
    named = far = bare = 0
    for car in [*CARS, *TYPES]:
        P, L = catalogue(car)
        for name, rows in lenses(DONORS/f"{car}_hi.zft").items():
            first, n, flag = L.get(joaat(name), (0, 0, 0))
            for xyz, uv, _, kind in rows if flag else ():
                if np.isnan(uv).all():
                    bare += kind == 0x29648098; continue
                at = P[first:first+n, :3]; t = np.clip(uv[:, 0]*n-.5, 0, n-1); i = np.floor(t).astype(int).clip(0, max(n-2, 0))
                d = np.linalg.norm(xyz-at[i]-(t-i)[:, None]*(at[np.minimum(i+1, n-1)]-at[i]), axis=1).max(); named += 1; far = max(far, d)
                print(f"{car} {name}: {len(xyz)} vertices on {n} points, farthest from its named place {d*1000:.0f} mm")
    print(f"{named} strip surfaces with an address, farthest {far*1000:.0f} mm; {bare} of shader 29648098 without one")


if __name__ == "__main__":
    if sys.argv[1:] == ["strips"]:
        strips(); sys.exit()
    a = [x for x in sys.argv[1:] if x != "-v"]
    a = [*CARS, *TYPES] if a == ["all"] else a
    for car, path in ([(a[2], a[1])] if a[0] == "--model" else [(c, DONORS/f"{c}_hi.zft") for c in a]):
        main(car, path, "-v" in sys.argv)
    print(f"all: {TOTAL[0]} of {TOTAL[1]} lamps as described")
