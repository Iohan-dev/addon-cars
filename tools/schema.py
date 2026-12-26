"""Every metadata structure and enumeration the game program describes about itself: fields, types, defaults, links.
Usage: schema.py HASH|NAME...      print structures
       schema.py --find TEXT       structures and fields whose known name contains TEXT
       schema.py --count           totals
The program keeps one fixed record per structure in .data; links to other structures are filled in by start-up code,
so they are read from that code. Nothing is run. Names come from tables/names.txt, OpenRage's public lists (MIT) and, if present, work/names.txt (addnames.py --harvest)."""
import collections, functools, json, os, re, struct, sys
import numpy as np
from locations import EXE, ROOT, WORK, SETTINGS
from pathlib import Path
BASE = 0x140000000
TYPES = dict(enumerate("bool i8 u8 i16 u16 i32 u32 float vec2 vec3 vec4 string struct array enum bitset map matrix34 matrix44 "
             "vec2v vec3v vec4v mat33v mat34v mat44v scalarv boolv vecboolv ptrdiff size float16 i64 u64 double guid vec2f".split()))
CACHE = WORK/"schema.json"


def joaat(s, fold=True):
    h = 0
    for c in (s.lower() if fold else s).encode():
        h = (h+c) & 0xffffffff; h = (h+(h << 10)) & 0xffffffff; h ^= h >> 6
    h = (h+(h << 3)) & 0xffffffff; h ^= h >> 11
    return (h+(h << 15)) & 0xffffffff


def hashes(words):
    """joaat of many words at once (numpy)"""
    enc = [w.encode() for w in words]
    n = np.array([len(e) for e in enc]); m = np.frombuffer(b"".join(e.ljust(64, b"\0") for e in enc), "u1").reshape(-1, 64)
    h = np.zeros(len(enc), "u4")
    for i in range(int(n.max(initial=0))):
        k = i < n; x = h[k]+m[k, i]; x += x << 10; x ^= x >> 6; h[k] = x
    h += h << 3; h ^= h >> 11; h += h << 15
    return h


def word_lists():
    files = [ROOT/"tables/names.txt"]+([] if os.environ.get("PUBLIC_NAMES") else [WORK/"names.txt"])  # PUBLIC_NAMES=1: only names everyone has
    # OpenRage 5f5c0d5: the setting, or the copy cargo made when it built Vehicle Forge's helper (kit setup)
    found = [Path(SETTINGS["openrage"])] if SETTINGS.get("openrage") else [*Path.home().glob(".cargo/git/checkouts/openrage-*/5f5c0d5")]
    if found:
        r = found[0].expanduser()
        files += [r/"crates/io/or-io/data/gta6_parser_names.txt", r/"assets/gta6_names/vocabulary.txt"]
    elif not (WORK/"names.txt").is_file():
        print("CHECK the names list of OpenRage (5f5c0d5) is missing: run kit/vfs-port/tools/lab/setup.sh or set `openrage` in settings.toml; tools may stop with KeyError", file=sys.stderr)
    for f in files:
        if f.is_file():
            yield [w for w in (x.strip() for x in f.read_text(errors="ignore").splitlines()) if w and w[0] != "#" and len(w.encode()) < 64]


def names():
    """hash -> name, for every hash the program's structures use; the first list that knows a hash wins"""
    d = load(); want = set(d["enums"]) | set(d["structures"])
    want |= {f["name"] for s in d["structures"].values() for f in s["fields"]} | {h for e in d["enums"].values() for _, h in e}
    want = np.array(sorted(int(h, 16) for h in want), "u4"); out = {}
    for words in word_lists():
        for form in (words, [w.lower() for w in words]):
            h = hashes(form); hit = np.nonzero(want[np.searchsorted(want, h).clip(max=len(want)-1)] == h)[0]
            for i in hit:
                out.setdefault(int(h[i]), words[i])
    return out


class Program:
    def __init__(self):
        b = self.b = EXE.read_bytes()
        pe, = struct.unpack_from("<I", b, 60)
        n, opt = struct.unpack_from("<H", b, pe+6)[0], struct.unpack_from("<H", b, pe+20)[0]
        s = {b[o:o+8].rstrip(b"\0"): struct.unpack_from("<4I", b, o+8) for o in range(pe+24+opt, pe+24+opt+40*n, 40)}
        self.parts = [(va, min(vs, rs) if k == b".text" else rs, ra) for k, (vs, va, rs, ra) in s.items() if k in (b".text", b".rdata", b".data")]
        self.text, _, self.data = self.parts

    def at(self, rva):
        return next((ra+rva-va for va, n, ra in self.parts if va <= rva < va+n), None)

    def u(self, f, o):
        return struct.unpack_from("<"+f, self.b, o)

    def ptr(self, o):
        q, = self.u("Q", o)
        return q-BASE if BASE <= q < BASE+(1 << 32) else None

    def structures(self):
        """rva of the record -> (hash, size, flags, offsets, member record rvas)"""
        va, n, ra = self.data
        q = np.frombuffer(self.b, "<u8", n//8, ra)
        for i in np.nonzero((q >= BASE+va) & (q < BASE+va+n))[0]:
            x = ra+8*int(i)
            h, size, flags = self.u("IIH", x+8)
            lst = int(q[i])-BASE
            p = self.at(lst)
            count, = self.u("H", p+1)
            if not h or not 0 < count < 1000 or size > 0x40000 or p+3+2*count > ra+n or self.b[p]:
                continue
            rel, offs = self.u(f"{count}H", p+3), self.u(f"{count}I", x+18)
            if not 3+2*count <= rel[0] < 0x200+2*count or list(rel) != sorted(rel) or max(offs) > size:
                continue
            if any(self.b[p+k+0x1c] > 0x24 or any(self.b[p+k:p+k+0x18]) for k in rel):
                continue
            yield va+8*int(i), h, size, flags, offs, [lst+k for k in rel]

    def refs(self, *ops):
        """(address, target) of every RIP-relative instruction with one of these three-byte openings"""
        va, n, ra = self.text
        a = np.frombuffer(self.b, "u1", n, ra)
        for op in ops:
            p = np.nonzero((a[:-7] == op[0]) & (a[1:-6] == op[1]) & (a[2:-5] == op[2]))[0]
            d = sum(a[p+3+k].astype("i8") << 8*k for k in range(4)).astype("<u4").astype("<i4").astype("i8")
            yield from zip((p+va).tolist(), (p+va+7+d).tolist())


def extract():
    g = Program()
    raw = list(g.structures())
    owner = {rva-8: h for rva, h, *_ in raw}
    empty = {}
    @functools.cache
    def getter(to):
        """hash of the structure a function returns: its first instructions read the place where that structure is kept"""
        q = g.at(to)
        for _ in range(4):
            if q and g.b[q] == 0xe9:  # jump to the real function
                to += 5+g.u("i", q+1)[0]; q = g.at(to)
        for m in re.finditer(rb"[\x48\x4c]\x8b[\x05\x0d\x15\x1d\x25\x2d\x35\x3d]", g.b[q:q+48]) if q else ():
            t = to+m.start()+7+g.u("i", q+m.start()+3)[0]
            if t not in owner and g.data[0] <= t < sum(g.data[:2])-24:  # a structure without fields of its own
                h, size = g.u("II", g.at(t)+16)
                if h and 0 < size < 0x40000 and g.ptr(g.at(t)+8):
                    owner[t] = h; empty[h] = size
            return owner.get(t)
    link = {}
    for at, t in g.refs(*[bytes([r, 0x89, m]) for r in (0x48, 0x4c) for m in (5, 13, 21, 29, 37, 45, 53, 61)]):
        if not g.data[0] <= t < sum(g.data[:2]) or t in link:
            continue
        o = g.at(at)
        for k in range(5, 46):  # the nearest call before the store that returns a structure
            if g.b[o-k] == 0xe8 and (h := getter(at-k+5+g.u("i", o-k+1)[0])):
                link[t] = h; break
    # Start-up code hands each structure its base: call <getter of the base>; mov rcx,<this>; mov rdx,rax; call <set base>
    va, n, ra = g.text; sites = []
    for m in re.finditer(rb"\x48\x89[\xc1\xd9\xf1\xf9]\x48\x89\xc2(?:\x45\x31\xc0|\x4d\x31\xc0)?\xe8|\x48\x89\xc2\x48\x89[\xc1\xd9\xf1\xf9]\xe8|\x48\x8b[\xc8\xcb\xce\xcf]\x48\x8b\xd0\xe8", g.b[ra:ra+n]):
        end = m.end()+4; sites.append((va+m.start(), va+end+g.u("i", ra+end-4)[0]))
    setter = collections.Counter(t for _, t in sites).most_common(1)[0][0]
    base = {}
    for at, t in sites:
        o = g.at(at)
        if t == setter and g.b[o-5] == 0xe8 and (h := getter(at+g.u("i", o-4)[0])):
            for k in range(7, 0x4000):  # back to the place where this structure was made
                if g.b[o-k:o-k+3] == b"\x48\x8d\x0d" and (x := at-k+7+g.u("i", o-k+3)[0]) in owner:
                    base["%08x" % owner[x]] = "%08x" % h; break
    enums = {}

    def enum(q):
        o = g.at(q)
        ent, h, n = g.ptr(o), g.u("I", o+0x18)[0], g.u("H", o+0x1c)[0]
        e = g.at(ent) if ent else None
        if e:
            enums["%08x" % h] = [[g.u("q", e+12*i+4)[0], "%08x" % g.u("I", e+12*i)[0]] for i in range(n)]
        return "%08x" % h

    def member(rva, depth=0):
        p = g.at(rva); h, t, s = g.u("IBB", p+0x18)
        f = {"name": "%08x" % h, "type": TYPES.get(t, "?%x" % t), "sub": s}
        if t == 12:
            k = link.get(rva+0x24)
            f["of"] = "%08x" % k if k else None
        elif t in (13, 16) and depth < 4:
            f["n"] = g.u("H", p+0x24)[0]
            if t == 13 and s in (1, 2, 4):  # stored in place, with a fixed number of elements (1: followed by the number in use)
                f["len"] = g.u("I", p+0x2c)[0]
            for key, o in (("item", 0x30),) if t == 13 else (("key", 0x2c), ("item", 0x34)):
                q = g.ptr(p+o)
                f[key] = member(q, depth+1) if q and g.at(q) and g.b[g.at(q)+0x1c] <= 0x24 else None
        elif t in (14, 15):
            q = g.ptr(p+0x2c)
            f["of"] = enum(q) if q and g.at(q) else None
        elif t < 8:
            f["default"] = g.u("d", p+0x24)[0]
        return f
    out = {}
    for rva, h, size, flags, offs, recs in raw:
        out["%08x" % h] = {"size": size, "flags": flags, "at": hex(rva+8), "fields": [dict(at=o, **member(r)) for o, r in zip(offs, recs)]}
    for h, size in empty.items():
        out.setdefault("%08x" % h, {"size": size, "flags": 0, "at": "", "fields": []})

    def full(k, seen=()):
        """own fields after those of the base structure, which lie in front"""
        if k in out and base.get(k) in out and base[k] not in seen and "base" not in out[k]:
            full(base[k], (*seen, k))
            if out[base[k]]["size"] > out[k]["size"] or any(f["at"] < out[base[k]]["size"] for f in out[k]["fields"]):
                return  # about 1 in 40: a base that would lie on top of the own fields; what these are is unknown
            out[k]["base"] = base[k]; out[k]["fields"] = out[base[k]]["fields"]+out[k]["fields"]
    for k in list(out):
        full(k)
    return {"program": EXE.stat().st_size, "structures": out, "enums": enums}


def load():
    if CACHE.is_file():
        d = json.loads(CACHE.read_text())
        if d["program"] == EXE.stat().st_size:
            return d
    d = extract(); CACHE.parent.mkdir(exist_ok=True); CACHE.write_text(json.dumps(d))
    return d


def nm(N, h):
    return N.get(int(h, 16), h) if h else "?"


def label(N, f):
    t = f["type"]
    if t == "struct":
        return ("*" if f["sub"] else "")+nm(N, f.get("of"))
    if t in ("enum", "bitset"):
        return f"{t} {nm(N, f.get('of'))}"
    if t in ("array", "map"):
        return f"{t}.{f['sub']}({f['n']}) of "+(label(N, f["item"]) if f["item"] else "?")
    return t+(f".{f['sub']}" if f["sub"] else "")


def main():
    d, N, a = load(), names(), sys.argv[1:]
    S = d["structures"]
    if a[0] == "--count":
        fs = [f for s in S.values() for f in s["fields"]]
        st = [f for f in fs if f["type"] == "struct"]
        print(len(S), "structures,", len(fs), "fields,", len(d["enums"]), "enumerations")
        print("named:", sum(int(h, 16) in N for h in S), "structures,", sum(int(f["name"], 16) in N for f in fs), "fields; linked:",
              sum(bool(f["of"]) for f in st), "of", len(st), "structure fields")
        return
    if a[0] == "--find":
        for h, s in S.items():
            hit = [nm(N, f["name"]) for f in s["fields"] if a[1].lower() in nm(N, f["name"]).lower()]
            if hit or a[1].lower() in nm(N, h).lower():
                print(h, nm(N, h), hex(s["size"]), *hit[:12])
        return
    back = {n: "%08x" % h for h, n in N.items()}
    for x in a:
        h = back.get(x) if back.get(x) in S else x.lower().removeprefix("0x") if re.fullmatch(r"(0x)?[0-9a-fA-F]{8}", x) else "%08x" % joaat(x)
        s = S.get(h)
        if not s:
            print(x, "not found"); continue
        print(h, nm(N, h), "size", s["size"], "at", s["at"])
        for f in s["fields"]:
            print(f"  {f['at']:4d} {f['name']} {nm(N, f['name']) if int(f['name'],16) in N else '':34s} {label(N, f)}"+(f" = {f['default']:g}" if f.get("default") else ""))


if __name__ == "__main__":
    main()
