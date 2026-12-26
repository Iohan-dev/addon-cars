"""References to each of a stock car's own records (body part, presets, appearances), and field differences
between those records and an add-on copy's. rows.py DONOR COPYDIR, in the Forge clone."""
import collections, json, struct, sys
from pathlib import Path
from locations import CLONE, DONORS, GAME
import mmh3, reference_data, project
from late_vehicle_package import address, directory, hash32, system
from vehicle_runtime.startup import original
donor, copy = sys.argv[1], Path(sys.argv[2])
new = json.loads((copy/"package.json").read_text())["modelId"]
stock = original(reference_data.environment(project.HOME, compile_only=True))[0]
ours = (copy/"startup.body").read_bytes()
h64 = lambda s: mmh3.hash64(s.encode(), signed=False)[0]
U = lambda b, a: struct.unpack_from("<I", b, a)[0]


def load(b, name):
    t = directory(b)
    def pool(i, stride):
        base = system(t[i-1][2])
        return [(i, k) for k in range(base, base+t[i-1][1], stride)]
    group, = [k for _, k in pool(75, 208) if b[k+24:k+32] == struct.pack("<Q", h64(name))]
    fam = U(b, group+8)
    kids = [r for i in (56, 57) for r in pool(i, 240) if U(b, r[1]+12) == fam]
    looks = [r for r in pool(41, 144) if U(b, r[1]+16) == fam]
    return t, group, fam, kids, looks


def refs(b, t, key):
    c, at = collections.Counter(), b.find(key)
    while at >= 0:
        for i, (_, n, p) in enumerate(t, 1):
            if n and system(p) <= at < system(p)+n:
                c[i] += 1
        at = b.find(key, at+1)
    return dict(c)


for b, name in ((stock, donor), (ours, new)):
    t, group, fam, kids, looks = load(b, name)
    print(f"== {name}: {len(kids)} presets, {len(looks)} appearances; group refs {refs(b, t, b[group+8:group+12])}")
    print("  group", b[group:group+208].hex(" ", 4))
    for i, k in kids:
        cap, n, p = struct.unpack_from("<IIQ", b, k+48)
        _, at = address(p, t, 64*cap) if n else (0, 0)
        tags = [f"{x:08x}" for x in struct.unpack_from(f"<{U(b,k+68)}I", b, address(struct.unpack_from('<Q', b, k+72)[0], t, 4)[1])] if U(b, k+68) else []
        print(f"  preset {U(b,k+8):08x} parent {U(b,k+124):08x} groups {n} tags {tags} refs {refs(b, t, b[k+8:k+12])}")
        for j in range(n):
            g = at+64*j
            c2, m, q = struct.unpack_from("<IIQ", b, g+8)
            w = [] if not m else [struct.unpack_from("<If", b, address(q, t, 8)[1]+8*x) for x in range(m)]
            if "-g" in sys.argv: print(f"      {U(b,g):08x} rest {b[g+24:g+64].hex(' ',4)}", " ".join(f"{a:08x}:{f:g}" for a, f in w[:6]), "…" if m > 6 else "")
    for i, k in looks:
        cap, n, p = struct.unpack_from("<IIQ", b, k+32)
        print(f"  appearance {U(b,k+8):08x} parts {n} flags {b[k+128:k+136].hex()} refs {refs(b, t, b[k+8:k+12])}")
