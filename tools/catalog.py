"""Read-only: the game's item database (pack/story000/story000.rpf), what a shop item needs and where it stands.
Usage: catalog.py                  the tables of the four files, with their numbers of rows
       catalog.py KEY|CAR...       every row that belongs to this item; a car's name takes the item of its family record
       catalog.py --prices CAR...  what the item costs and what it sells for
       catalog.py --print           number and fingerprint of the keys in the list of costs; the test mod says the same of the loaded list (E071)
       catalog.py --unpack         writes the four files to DONORS/arch/story (needs tools/rtread)
Files are blocks as in the vehicle table (meta.py). A map is a pointer and a count; its rows are sorted by key, the first 8 bytes."""
import functools, struct, subprocess, sys
from locations import DONORS, EXE, GAME, ROOT
from meta import N, S, Body, startup
from schema import joaat

FILES = {"catalog_sp": (0x357306000, "756e62e7"), "catalog_price_sp": (0x356cd3000, "42162344"), "catalog_awards_sp": (0x356b51000, "9d64044e"), "catalog_shop_sp": (0x35726f000, "cbaf3e8b")}
SIZES = range(16, 200, 8)


class Items(Body):
    def __init__(self, name):
        super().__init__((DONORS/f"arch/story/{name}.bin").read_bytes()); self.file, self.root = name, FILES[name][1]

    def target(self, r):
        """(pool number, structure, offset) a stored pointer leads to"""
        i = r & 0xfff
        if 0 < i <= len(self.t) and r < 1 << 48:
            k, base, n = self.pool(i)
            if r >> 20 < n:
                return i, "%08x" % k, base+(r >> 20)

    @functools.cached_property
    def maps(self):
        """{field: (offset, row size, {key: row offset})}"""
        o, = self.rows(self.root); out = {}
        for f in S[self.root]["fields"]:
            if f["type"] != "map":
                continue
            _, p, n, _ = struct.unpack_from("<QQHH", self.b, o+f["at"]); q = self.target(p)
            if not q:
                continue
            _, base, size = self.pool(q[0]); at = q[2]
            for z in SIZES:  # the row size is the one at which the keys ascend
                if at+z*n <= base+size:
                    keys = [struct.unpack_from("<Q", self.b, at+i*z)[0] for i in range(n)]
                    if all(x < y for x, y in zip(keys, keys[1:])) and keys[-1] < 1 << 32:
                        out[f["name"]] = at, z, {k: at+i*z for i, k in enumerate(keys)}; break
        return out

    def lists(self, o, size):
        """the lists a row points to: (place in the row, structure, records)"""
        for w in range(8, size-8, 8):
            p, n, cap = struct.unpack_from("<QHH", self.b, o+w); q = self.target(p) if p & 0xfff and p >> 12 else None
            if q and n and n == cap and q[1] in S and S[q[1]]["size"]:
                z = S[q[1]]["size"]; yield w, q[1], [self.record(q[1], q[2]+i*z) for i in range(n)]


def short(v):
    if isinstance(v, dict):
        return "{"+" ".join(f"{N.get(int(k, 16), k)}={short(x)}" for k, x in v.items() if k != "#" and x not in ("", 0, [], None) and short(x) != "{}")+"}"
    return "["+" ".join(map(short, v))+"]" if isinstance(v, list) else str(v)


def key(a):
    if len(a) == 8 and all(c in "0123456789abcdef" for c in a.lower()):
        return int(a, 16)
    import mmh3
    from items import specs
    h = mmh3.hash64(a.encode(), signed=False)[0]
    return next((i for _, i, m, _ in specs(startup()) if m == h), None) or joaat(a)


def main():
    a = sys.argv[1:]
    if a == ["--unpack"]:
        (DONORS/"arch/story").mkdir(parents=True, exist_ok=True)
        for n, (base, _) in FILES.items():
            print(n, subprocess.run([ROOT/"tools/rtread/target/release/rtread", EXE, GAME/"pack/story000/story000.rpf", hex(base), "dump", "0", DONORS/f"arch/story/{n}.bin"], text=True, capture_output=True, check=True).stdout.strip())
        return
    if a == ["--print"]:
        rows = Items("catalog_price_sp").maps["11f28028"][2]
        h = functools.reduce(lambda h, b: (h ^ b)*0x100000001b3 & (1 << 64)-1, b"".join(struct.pack("<I", k) for k in rows), 0xcbf29ce484222325)
        print(f"{len(rows)} rows, print {h:016x}")
        return
    if not a:
        for n in FILES:
            b = Items(n); print(n, len(b.b), "bytes"); [print(f"  {f} {N.get(int(f, 16), ''):20} {len(r):6} rows of {z}") for f, (_, z, r) in b.maps.items()]
        return
    prices = a[0] == "--prices"
    for x in a[prices:]:
        k = key(x); print(f"== {x} {k:08x}")
        for n in FILES:
            b = Items(n); hits = b.b.count(struct.pack("<I", k))
            if not prices:
                print(f"{n}: the key stands in {hits} places")
            for f, (_, z, rows) in b.maps.items():
                if k in rows and (not prices or f in ("11f28028", "6778ed8b")):
                    name = N.get(int(f, 16), f); print(f"  {name}: row at {rows[k]:#x}")
                    for w, kind, r in b.lists(rows[k], z):
                        print(f"    +{w} {len(r)} x {N.get(int(kind, 16), kind)}"); [print("      "+short(v)[:400]) for v in r[:12]]
            if not prices:
                for kind in {"%08x" % t for t, *_ in b.t} & S.keys():
                    f = S[kind]["fields"][0] if S[kind]["fields"] else None
                    if f and f["type"] == "string" and f["sub"] == 11 and f["at"] == 0:
                        for o in b.rows(kind):
                            if b.u("I", o)[0] == k:
                                print(f"  record {kind} at {o:#x}: {short(b.record(kind, o))[:300]}")


if __name__ == "__main__":
    main()
