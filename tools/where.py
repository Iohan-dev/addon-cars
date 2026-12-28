"""Which packed metadata files contain a structure: where.py STRUCTURE...   (names or hashes)
Searches the listed rows of the nested archive in packs.rpf (DONORS/packlist.txt).
where.py --kinds             every structure found
where.py --names [TEXT]      the files by name, as far as the public word lists know them
where.py --hash HEX...      files that hold these 32- or 64-bit numbers, with the structure around each place
where.py --save NAME OUT     writes one file (private: never into a repository)"""
import functools, collections, re, struct, sys, zlib
from concurrent.futures import ThreadPoolExecutor
from locations import DONORS, GAME
import meta
BASE = 0x8ac6000


def unpack(off, n):
    with open(GAME/"packs.rpf", "rb") as f:
        f.seek(BASE+off); b = f.read(n)
    at, out = 16 if b[:4] in (b"RSC8", b"8CSR") or b[16:17] == b"\x78" else 0, b""
    while at < n and b[at] == 0x78:
        d = zlib.decompressobj(); out += d.decompress(b[at:]); at = (n-len(d.unused_data)+15) & ~15
    return out


def row(line):
    m = re.match(r"row (\d+) off (0x\w+) stored (\d+) unpacked (\d+)", line)
    if not m:
        return None
    try:
        b = unpack(int(m[2], 16), int(m[3])); t = meta.blocks(b)
    except (zlib.error, ValueError, struct.error, IndexError):
        return int(m[1]), None, 0
    return int(m[1]), collections.Counter({"%08x" % k: n for k, n, _ in t}), len(b)


@functools.cache
def files():
    """name -> line of the listing; unknown names as #hash. Kept in work/ until the listing or the word lists change"""
    import json, mmh3
    from schema import WORK, word_lists
    lists = list(word_lists()); keep = WORK/"files.json"; stamp = [(DONORS/"packlist.txt").stat().st_mtime, *map(len, lists)]
    if keep.exists() and (old := json.loads(keep.read_text()))["stamp"] == stamp:
        return old["files"]
    rows = {int(m[1], 16): l for l in open(DONORS/"packlist.txt") if (m := re.match(r"row .*c1=(\w+)", l))}
    name = {}
    words = list(dict.fromkeys(w.lower() for ws in lists for w in ws))
    for w in words+[w.split("/")[0]+"/"+s for w in words if "/" in w for s in ("handlinginfo", "vehicleinfo", "vehicleinfostr", "lights")]:
        h = mmh3.hash64(w.encode(), signed=False)[0]
        if h in rows:
            name[h] = w
    out = {name.get(h, "#%016x" % h): l for h, l in rows.items()}
    keep.write_text(json.dumps(dict(stamp=stamp, files=out)))
    return out


def holders(line, want):
    m = re.match(r"row (\d+) off (0x\w+) stored (\d+)", line)
    try:
        b = unpack(int(m[2], 16), int(m[3]))
    except (TypeError, zlib.error, ValueError, IndexError):
        return None
    c = collections.Counter(); d = None
    for w in want:
        k = b.find(w)
        while k >= 0:
            if k % 4 == 0:
                try:
                    d = d or meta.Body(b); i = next(i for i in range(1, len(d.t)+1) if d.pool(i)[1] <= k < d.pool(i)[1]+d.pool(i)[2]); kind = "%08x" % d.pool(i)[0]
                    size = meta.S[kind]["size"] if kind in meta.S else 1; at = (k-d.pool(i)[1]) % size
                    f = next((f for f in meta.S.get(kind, {}).get("fields", []) if f["at"] == at), None)
                    where = meta.nm(meta.N, kind)+("."+meta.nm(meta.N, f["name"]) if f else f"+{at}")
                except (StopIteration, ValueError, struct.error, IndexError):
                    where = "?"
                c[w[::-1].hex(), where] += 1
            k = b.find(w, k+1)
    return (line, len(b), c) if c else None


def main():
    a = sys.argv[1:]
    if a[0] == "--hash":
        want = [int(x, 16).to_bytes(len(x)//2, "little") for x in a[1:]]; name = {l: n for n, l in files().items()}
        with ThreadPoolExecutor() as ex:
            for r in ex.map(lambda l: holders(l, want), open(DONORS/"packlist.txt")):
                if r:
                    print(f"{name.get(r[0], '?')} {r[1]} "+", ".join(f"{h} {w} x{n}" for (h, w), n in r[2].items()))
        return
    if a[0] in ("--names", "--save"):
        f = files()
        if a[0] == "--save":
            m = re.match(r"row (\d+) off (0x\w+) stored (\d+)", f[a[1]]); open(a[2], "wb").write(unpack(int(m[2], 16), int(m[3]))); return
        print(len(f), "files,", sum(n[0] != "#" for n in f), "with a known name")
        for n in sorted(f):
            if a[1:] and a[1] in n:
                r = row(f[n]); print(f"{n:44s} {r[2]:8d} "+" ".join(f"{meta.nm(meta.N, k)}:{v//meta.S[k]['size']}" for k, v in (r[1] or {}).items() if k in meta.S and k != "d25ffb01")[:170])
        return
    with ThreadPoolExecutor() as ex:
        rows = [r for r in ex.map(row, open(DONORS/"packlist.txt")) if r]
    ok = [r for r in rows if r[1]]
    print(len(rows), "files,", len(ok), "with a block directory")
    if "--kinds" in sys.argv:
        c = collections.Counter(k for r in ok for k in r[1] if k in meta.S)
        for k, n in c.most_common():
            print(f"{n:5d} files {k} {meta.nm(meta.N, k)} e.g. row {next(r[0] for r in ok if k in r[1])}")
        return
    for w in sys.argv[1:]:
        k = meta.kind_of(w); print("==", k, meta.nm(meta.N, k))
        for r in ok:
            if k in r[1]:
                print(f"  row {r[0]} {r[2]} bytes, {r[1][k]//meta.S[k]['size'] if k in meta.S else '?'} records")


if __name__ == "__main__":
    main()
