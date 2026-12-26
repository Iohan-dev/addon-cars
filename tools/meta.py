"""Prints a car's complete metadata records, field by field, using the structures the game program describes.
Usage: meta.py CAR [CAR...]            main record of each car side by side, only fields that differ from the default or between cars
       meta.py --all CAR...            every field
       meta.py --refs CAR              every field in the vehicle table that names the car, or one of its own records (spec, presets, recipes, layout, handling)
       meta.py --rows STRUCT FIELD=NAME...   complete rows of a structure whose field has this value (name or hash)
       meta.py --handling CAR...       the handling profiles side by side, with every part record; parents are named, not merged
       meta.py --catalog CAR...        the car's entry in its component catalogue (needs DONORS/CAR-catalog.pso)
       meta.py --info FILE             everything in a decoded vehicle info or handling file
       meta.py --pools [FILE]          the pools of the vehicle table (or of a decoded file)"""
import functools, struct, sys, zlib
import mmh3
from locations import DONORS, GAME
import startup_package as sp
from late_vehicle_package import address, directory, system
from schema import joaat, load, names, nm
D, N = load(), names()
S = D["structures"]
FMT = {"i8": "b", "u8": "B", "i16": "h", "u16": "H", "i32": "i", "u32": "I", "float": "f", "i64": "q", "u64": "Q", "double": "d", "size": "Q", "ptrdiff": "q", "float16": "e"}
VEC = {"vec2": 2, "vec2f": 2, "vec3": 3, "vec4": 4, "vec2v": 2, "vec3v": 3, "vec4v": 4, "scalarv": 1, "mat33v": 12, "mat34v": 16, "mat44v": 16, "matrix34": 16, "matrix44": 16}


def startup():
    with open(GAME/"packs.rpf", "rb") as f:
        f.seek(sp.ENTRY); return zlib.decompress(f.read(sp.STORED))


def blocks(b):
    """block directory of either form: resource (header with a directory) or PSIN (big-endian size, then block list)"""
    if b[:4] != b"PSIN":
        return directory(b)
    t, n = [], 0
    while struct.unpack_from("<Q", b, 16+16*n)[0] == 0xaaaaaaaaaaaaaaaa:
        n += 1
    at = 8+16*n
    for i in range(n):
        k, size = struct.unpack_from("<II", b, 8+16*i); at = (at+15) & ~15
        t.append((k, size, 0x50000000+at)); at += size
    if (at+15) & ~15 != (struct.unpack_from(">I", b, 4)[0]+15) & ~15:
        raise ValueError("PSIN blocks do not end where the header says")
    return t


class Body:
    def __init__(self, b, extra=()):
        if b[:4] == b"RSC8" or b[:4] == b"8CSR":
            b = b[16:]
        self.b, self.t = b, blocks(b)
        self.h64 = {mmh3.hash64(s.encode(), signed=False)[0]: s for s in extra}
        self.h32 = {joaat(s): s for s in extra}

    def u(self, f, o):
        return struct.unpack_from("<"+f, self.b, o)

    def pool(self, i):
        k, n, p = self.t[i-1]
        return k, system(p), n

    def rows(self, kind):
        for i, (k, n, _) in enumerate(self.t, 1):
            if "%08x" % k == kind:
                _, base, n = self.pool(i)
                yield from range(base, base+n, S[kind]["size"])

    def name(self, h):
        return self.h32.get(h) or N.get(h) or "%08x" % h

    def size(self, f):
        t = f["type"]
        if t == "struct":
            return 8 if f["sub"] else S[f["of"]]["size"] if f.get("of") in S else 0
        if t == "string":
            return 8 if f["sub"] in (2, 3, 14) else 4
        if t in ("enum",):
            return {0: 4, 1: 1, 2: 1, 3: 1}.get(f["sub"], 4)
        if t in VEC:
            return 4*{3: 4}.get(VEC[t], VEC[t]) if t.endswith("v") else 4*VEC[t]
        return struct.calcsize(FMT[t]) if t in FMT else {"bool": 1, "array": 16, "map": 24, "bitset": 4}.get(t, 0)

    def value(self, f, o, depth=0, width=None):
        t, s = f["type"], f["sub"]
        if t == "bool":
            return self.b[o]
        if t in FMT:
            v, = self.u(FMT[t], o); return float("%.6g" % v) if isinstance(v, float) else v
        if t in VEC:
            return tuple(float("%.5g" % x) for x in self.u(f"{VEC[t]}f", o))
        if t == "string":
            if s in (7, 8, 11, 12):
                h, = self.u("I", o); return self.name(h) if h else ""
            if s == 14:
                h, = self.u("Q", o); return self.h64.get(h) or ("#%016x" % h if h else "")
            r, = self.u("Q", o)
            if not r:
                return ""
            try:
                _, at = address(r, self.t, 1); return self.b[at:self.b.index(b"\0", at)].decode("latin1")
            except ValueError:
                return "?%x" % r
        if t == "enum":
            w = width or 4
            v = int.from_bytes(self.b[o:o+w], "little", signed=True)
            e = dict((a, b) for a, b in D["enums"].get(f["of"], []))
            return nm(N, e[v]) if v in e else v
        if t == "bitset":
            v, = self.u("I", o); e = dict((a, b) for a, b in D["enums"].get(f["of"], []))
            return "|".join(nm(N, e[i]) if i in e else str(i) for i in range(32) if v >> i & 1)
        if t == "struct":
            if s:
                r, = self.u("Q", o)
                if not r:
                    return None
                k, at = address(r, self.t, 1); return dict(self.record("%08x" % k, at, depth+1), **{"#": nm(N, "%08x" % k)}) if "%08x" % k in S and depth < 6 else "->%08x" % k
            return self.record(f["of"], o, depth+1) if f.get("of") in S else "?"
        if t == "array":
            if s == 10:
                cap, n, r = self.u("IIQ", o)
            elif s == 0:
                r, n, cap = self.u("QHH", o)
            elif "len" in f and f["item"] and f["n"]*f["len"] < 1 << 16:
                n = min(self.u("I", o+f["n"]*f["len"])[0], f["len"]) if s == 1 else f["len"]
                return [self.value(f["item"], o+i*f["n"], depth+1, f["n"]) for i in range(n)]
            else:
                return f"array.{s}"
            if not n or not r:
                return []
            item = f["item"]; w = f["n"]
            try:
                k, at = address(r, self.t, n*w)
            except ValueError:
                return "?%d" % n
            return [self.value(item, at+i*w, depth+1, w) for i in range(n)]
        return t

    def record(self, kind, o, depth=0):
        fs, out = S[kind]["fields"], {}
        for i, f in enumerate(fs):
            nxt = fs[i+1]["at"] if i+1 < len(fs) else S[kind]["size"]
            gap = nxt-f["at"]
            out[f["name"]] = self.value(f, o+f["at"], depth, 4 if gap >= 4 else 2 if gap >= 2 else 1)
        return out


def cars():
    """names of all stock models we can put to a hash"""
    from schema import word_lists
    return [w for words in word_lists() for w in words if len(w) < 24]


def pools(b):
    for i, (k, n, _) in enumerate(b.t, 1):
        h = "%08x" % k; z = S.get(h)
        print(f"{i:3d} {h} {nm(N, h) if z else '(plain values)':34s} {n:8d} bytes", f"{n//z['size']} rows of {z['size']}" if z else "")


def show(cols, fields, rows, every):
    for f in fields:
        v = [r[f["name"]] for r in rows]
        if every or any(x != v[0] for x in v) or v[0] not in (f.get("default", 0), 0, 0.0, "", [], None):
            print(f"{f['at']:5d} {f['name']} {N.get(int(f['name'], 16), '-'):28s} "+" | ".join(str(x)[:60] for x in v))


def num(x):
    return int(x, 16) if len(x) == 8 and all(c in "0123456789abcdef" for c in x) else joaat(x)


@functools.cache
def kind_of(name):
    return next((k for k in S if N.get(int(k, 16)) == name), name)


def refs(b, words):
    """(structure, field) -> number of places, for each 32- and 64-bit name hash; plain value pools are named by their owner's field"""
    import bisect, collections
    order = sorted((system(p), n, i, "%08x" % k) for i, (k, n, p) in enumerate(b.t, 1) if n)
    owner = {}  # pool of plain values -> fields that point into it
    for _, base, n, k in ((0, o[0], o[1], o[3]) for o in order):
        if k in S:
            for f in S[k]["fields"]:
                if f["type"] == "array" and f["sub"] in (0, 10) and f["item"] and f["item"]["type"] != "struct":
                    for r in range(base, base+n, S[k]["size"]):
                        q, = b.u("Q", r+f["at"]+(8 if f["sub"] == 10 else 0))
                        c, = b.u("I", r+f["at"]+4) if f["sub"] == 10 else b.u("H", r+f["at"]+8)
                        if q and c:
                            owner.setdefault(q & 4095, []).append((q >> 20, (q >> 20)+c*f["n"], k, f["name"], r))
    for v in owner.values():
        v.sort()
    out = {}
    for w in words:
        hits = collections.Counter()
        for needle, step in ((struct.pack("<I", num(w)), 4), (struct.pack("<Q", mmh3.hash64(w.encode(), signed=False)[0]), 8)):
            at = b.b.find(needle)
            while at >= 0:
                j = bisect.bisect_right(order, (at, 1 << 60))-1
                base, n, i, k = order[j]
                if at % step == 0 and base <= at < base+n:
                    if k in S:
                        off = (at-base) % S[k]["size"]
                        f = max((f for f in S[k]["fields"] if f["at"] <= off), key=lambda f: f["at"], default=None)
                        hits[nm(N, k), nm(N, f["name"]) if f else "+%d" % off] += 1
                    else:
                        o = owner.get(i, []); x = bisect.bisect_right(o, (at-base, 1 << 60))-1
                        if x >= 0 and o[x][0] <= at-base < o[x][1]:
                            hits[nm(N, o[x][2]), nm(N, o[x][3])+"[]"] += 1
                        else:
                            hits["pool %d type %s" % (i, k), "?"] += 1
                at = b.b.find(needle, at+1)
        out[w] = hits
    return out


def tree(b, r, ind=2):
    """prints a record with one field per line, leaving out empty ones"""
    for h, v in r.items():
        n = "is a" if h == "#" else N.get(int(h, 16), h)
        if v in (0, "", [], None):
            continue
        if isinstance(v, dict):
            print(" "*ind+n); tree(b, v, ind+2)
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            for i, x in enumerate(v):
                print(" "*ind+f"{n}[{i}]"); tree(b, x, ind+2)
        else:
            print(" "*ind+f"{n:26s} {v}")


def flat(r, pre=""):
    out = {}
    for h, v in r.items():
        if h == "#":
            continue
        n = pre+N.get(int(h, 16), h)
        if isinstance(v, dict):
            out.update(flat(v, n+"."))
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            for i, x in enumerate(v):
                out.update(flat(x, f"{x['#'].removesuffix('HandlingData')}." if "#" in x else f"{n}[{i}]."))
        else:
            out[n] = v
    return out


def side(recs):
    keys = list(dict.fromkeys(k for r in recs for k in r))
    for k in keys:
        v = [r.get(k, "-") for r in recs]
        if any(x not in (0, "", [], None, "-") for x in v):
            print(f"{'  ' if all(x == v[0] for x in v) else '* '}{k:58s} "+" | ".join(str(x)[:60] for x in v))


def handling(cars):
    import handling_catalog as hc
    b = Body(hc.original(GAME/"data.rpf"), cars); k = kind_of("CHandlingEntry"); recs = []
    f = next(f for f in S[k]["fields"] if N.get(int(f["name"], 16)) == "HandlingName")
    at = {b.u("I", o+f["at"])[0]: o for o in b.rows(k)}
    print("handling", *cars); side([flat(b.record(k, at[joaat(c)])) for c in cars])


def main():
    a = sys.argv[1:]
    if a and a[0] == "--handling":
        return handling(a[1:])
    if a and a[0] == "--catalog":
        for c in a[1:]:
            b = Body((DONORS/(c+"-catalog.pso")).read_bytes(), [c, c+"_hi", c+"_mid"]); pools(b)
            key = mmh3.hash64(c.encode(), signed=False)[0]
            for i, (k, n, _) in enumerate(b.t, 1):
                h = "%08x" % k
                for o in b.rows(h) if h in S and S[h]["size"] else ():
                    if any(f["type"] == "string" and f["sub"] == 14 and b.u("Q", o+f["at"])[0] == key for f in S[h]["fields"]):
                        print("==", c, nm(N, h), "row at", o); tree(b, b.record(h, o))
        return
    if a and a[0] == "--info":
        b = Body(open(a[1], "rb").read(), a[2:])
        for i, (k, n, _) in enumerate(b.t, 1):
            h = "%08x" % k
            if h in S and n//S[h]["size"] == 1:
                print("==", nm(N, h)); tree(b, b.record(h, b.pool(i)[1]))
        return
    if a and a[0] == "--refs":
        b = Body(startup(), a[1:])
        for w, hits in refs(b, a[1:]).items():
            print("==", w); [print(f"  {n:4d} {s}.{f}") for (s, f), n in sorted(hits.items())]
        return
    if a and a[0] == "--rows":
        k = kind_of(a[1]); tests = [t.split("=") for t in a[2:] if "=" in t]; b = Body(startup(), [v for _, v in tests])
        fs = {nm(N, f["name"]): f for f in S[k]["fields"]}
        for o in b.rows(k):
            if all(b.u("I", o+fs[f]["at"])[0] == num(v) or (b.value(fs[f], o+fs[f]["at"]) == v) for f, v in tests):
                print("row at", o); [print(f"  {N.get(int(h, 16), h):24s} {v}") for h, v in b.record(k, o).items() if v not in (0, "", [], None)]
        return
    if a and a[0] == "--pools":
        return pools(Body(open(a[1], "rb").read() if a[1:] else startup()))
    every = "--all" in a; want = [x for x in a if x[0] != "-"]
    b = Body(startup(), want); T = next(k for k in S if N.get(int(k, 16)) == "CVehicleTypeData")
    at = {}
    for o in b.rows(T):
        at[b.u("I", o+16)[0]] = o; at.setdefault(b.u("I", o+176)[0], o)
    recs = [b.record(T, at[joaat(c)]) for c in want]
    print("cars", *want); show(want, S[T]["fields"], recs, every)


if __name__ == "__main__":
    main()
