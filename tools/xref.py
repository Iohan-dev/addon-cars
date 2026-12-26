"""Every startup row that refers to a stock car, next to what its add-on copy received.

Run in the Forge clone with its LOCALAPPDATA: xref.py DONOR COPYDIR"""
import bisect, collections, struct, sys, json
from pathlib import Path
from locations import CLONE, DONORS, GAME
import mmh3, reference_data, project
from late_vehicle_package import directory, hash32, system
from vehicle_runtime.startup import original
donor, copy = sys.argv[1], Path(sys.argv[2])
new = json.loads((copy/"package.json").read_text())["modelId"]
stock = original(reference_data.environment(project.HOME, compile_only=True))[0]
ours = (copy/"startup.body").read_bytes()
h64 = lambda s: mmh3.hash64(s.encode(), signed=False)[0]


def spots(body, needle):
    t = directory(body)
    order = sorted((system(p), size, i+1, kind) for i, (kind, size, p) in enumerate(t) if size)
    starts = [o[0] for o in order]
    at = body.find(needle)
    while at >= 0:
        k = bisect.bisect_right(starts, at)-1
        base, size, pool, kind = order[k] if k >= 0 else (0, 0, 0, 0)
        yield (pool, kind, at-base, at) if k >= 0 and at < base+size else (0, 0, at, at)
        at = body.find(needle, at+1)


t = directory(stock)
base = system(t[74][2])
group = next(stock[k:k+208] for k in range(base, base+t[74][1], 208) if struct.unpack_from("<Q", stock, k+24)[0] == h64(donor))
family = struct.unpack_from("<I", group, 8)[0]
base = system(t[43][2])
visual = next(stock[k:k+48] for k in range(base, base+t[43][1], 48) if struct.unpack_from("<Q", stock, k+32)[0] == h64(donor))
print("family %08x visual %08x" % (family, struct.unpack_from("<I", visual, 8)[0]))
for label, a, b in (("name64", struct.pack("<Q", h64(donor)), struct.pack("<Q", h64(new))),
                    ("name32", struct.pack("<I", hash32(donor)), struct.pack("<I", hash32(new))),
                    ("family", struct.pack("<I", family), None), ("visual", visual[8:12], None)):
    old = collections.Counter((p, k) for p, k, *_ in spots(stock, a))
    got = collections.Counter((p, k) for p, k, *_ in spots(ours, b)) if b else {}
    print("==", label)
    for (pool, kind), n in sorted(old.items()):
        print(f"  pool {pool:3d} type {kind:08x}  stock {n:3d}" + (f"  copy {got.get((pool, kind), 0):3d}" if b else ""),
              " offsets", [hex(o) for p, k, o, _ in spots(stock, a) if (p, k) == (pool, kind)][:4])
