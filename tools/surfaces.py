"""Read-only: the part table of vehicleinfostr, which names the material of each part number (256 rows).
  surfaces.py                 every copied car: one line per part number with the material of each car, where any car differs from its default
  surfaces.py CAR             one car: part numbers grouped by material
  surfaces.py FILE.zmt        the same for a built add-on
Part numbers are the fourth byte of the vertex colour (partmap.py). A missing name is printed as the hash."""
import collections, struct, sys
import numpy as np
from pathlib import Path
from locations import DONORS
from schema import hashes, word_lists

TABLE = 0x3d9aef8b


def names(want):
    """hash -> name from the word lists of the program, also with two words joined"""
    want = np.array(sorted(want), "u4"); out = {}
    def look(words):
        h = hashes(words); hit = np.nonzero(want[np.searchsorted(want, h).clip(max=len(want)-1)] == h)[0]
        for i in hit:
            out.setdefault(int(h[i]), words[i])
    for words in word_lists():
        look([w.lower() for w in words])
    first = "paint metal plastic leather fabric carbon rubber glass chrome black vehicle veh car interior exterior body trim tyre tire engine brake light lamp dirt default primary secondary".split()
    last = first+"matte gloss glossy satin rough smooth brushed polished dark light grey gray white red silver gold steel aluminium aluminum iron cast painted bare fiber fibre soft hard perforated stitched suede alcantara cloth vinyl carpet dull shiny black chrome 01 02 03 1 2 3 a b c".split()
    look([a+j+b for a in last for b in last for j in ("_", "", " ")])
    return out


def place(b):
    """where the table starts in the file without its 16 byte header, and the number of rows"""
    k = b.find(struct.pack("<I", TABLE))
    while k >= 0:
        size, at = struct.unpack_from("<IQ", b, k+4)
        if k % 16 == 0 and at >> 28 == 5:
            return at-0x50000000, size//12
        k = b.find(struct.pack("<I", TABLE), k+1)
    raise SystemExit("no part table")


def table(path):
    b = Path(path).read_bytes(); b = b[16:] if b[:4] == b"RSC8" else b
    at, n = place(b)
    return [struct.unpack_from("<III", b, at+12*i) for i in range(n)]


if __name__ == "__main__":
    nm = lambda h: N.get(h, "%08x" % h)
    if len(sys.argv) > 1:
        p = Path(sys.argv[1]); t = table(p if p.suffix else DONORS/f"{p}-info.bin"); g = collections.defaultdict(list); N = names({x for r in t for x in r})
        for i, r in enumerate(t):
            g[r].append(i)
        for r, i in sorted(g.items(), key=lambda x: -len(x[1])):
            print(*(nm(x) for x in r), len(i), i)
        sys.exit()
    cars = sorted(p.name[:-9] for p in DONORS.glob("*-info.bin")); T = {c: table(DONORS/f"{c}-info.bin") for c in cars}
    N = names({x for t in T.values() for r in t for x in r}); print("part", *("phoenix" if c == "vehicle" else c for c in cars))
    for i in range(256):
        row = [nm(T[c][i][0]) for c in cars]
        print(i, *row, "| all the same" if len(set(row)) == 1 else "")
    print("other two columns:", {tuple(nm(x) for x in r[1:]) for t in T.values() for r in t})
