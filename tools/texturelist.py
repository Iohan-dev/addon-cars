"""The textures a model file names, and the game's own list of what to load for it.
  texturelist.py STARTUP          writes STARTUP/textures.tsv (model, 64-bit name) for the add-ons of a startup set; the
                                  registration mod asks the game for them, which it does itself only for files in its archives
  texturelist.py --check CAR...   compares the names in the copied stock files with the archive's lists
Needs nothing but Python; --check also the archive reader."""
import struct, sys
from array import array
from pathlib import Path


def names(path):
    """A picture by name: a record of 80 bytes with 0x980 at 0x10, no pixels at 0x28 and at 0x30 the address of its name record {address of a text, name}."""
    b = path.read_bytes(); w = array("Q", b[16:16+(struct.unpack_from("<I", b, 8)[0] & ~15)])
    at = lambda i: (w[i+4]-0x50000000)//8+1
    return {w[at(i)] for i in range(2, len(w)-4) if w[i] == 0x980 and w[i+3] == 0 and w[i+4] >> 28 == 5 and at(i) < len(w) and w[at(i)] >> 32}


def lists(archive, base):
    """Sets of names from the table of contents: section 4 holds the names, a list is numbers of one, two or four bytes into it."""
    import subprocess, tempfile
    from locations import EXE, GAME, ROOT
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([ROOT/"tools/rtread/target/release/rtread", EXE, GAME/archive, base, "toc", t+"/toc"], check=True, capture_output=True)
        b = Path(t, "toc").read_bytes()
    up = lambda x: (x+15) & ~15; u = lambda f, o: struct.unpack_from("<"+f, b, o)
    sections, size, columns, rows = (u(f, o)[0] for f, o in (("H", 0x1a), ("I", 0x1c), ("H", 0x20), ("I", 0x24)))
    start = 0x40+up(sections*8); at = {u("H", 0x40+8*i)[0]: start+u("I", 0x44+8*i)[0] for i in range(sections)}
    count, width = u("IB", at[4]); pool = u(f"{count}Q", at[4]+8)
    table = up(start+size); col = {h: (n, o, s, f) for h, n, o, s, f in (u("QIIHH", table+24*i) for i in range(columns))}
    data = (table+24*columns+rows*b[0x2c]*sum(1 for c in col.values() if not c[3])+7) & ~7
    n, o, s, _ = col[0x97c27d974803ffec]; out = []
    for i in range(n):
        place, length = u("II", data+o+8*i); p = data+o+8*i+place
        out.append({pool[x] for x in u(f"{length & 0x1fffffff}{'_BH_I'[width]}", p)})
    return out


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        import re, subprocess
        import mmh3
        from locations import DONORS, EXE, GAME, ROOT
        for car in sys.argv[2:]:
            h = "%016x" % mmh3.hash64(car.encode(), signed=False)[0]
            base = re.search(r"base (\S+)", subprocess.run([ROOT/"tools/rtread/target/release/rtread", EXE, GAME/"levels.rpf", "0", "find", h],
                                                          check=True, capture_output=True, text=True).stdout)[1]
            own = lists("levels.rpf", base)
            for tier in ("", "_mid", "_hi"):
                n = names(DONORS/f"{car}{tier}.zft"); best = min(own, key=lambda r: len(r ^ n))
                print(car+tier, len(n), "names,", len(best), "in the list,", len(best & n), "the same" + "".join(f", only {w} {x:016x}" for w, r in (("in the model", n-best), ("in the list", best-n)) for x in r))
        sys.exit()
    d = Path(sys.argv[1]); cars = {f.name[:-len("_vehicleinfostr.zmt")]: set() for f in (d/"sdk_addons").glob("*_vehicleinfostr.zmt")}
    for f in sorted((d/"sdk_addons").glob("*_hi.zft")):
        stem = f.name[:-7]; car = max((c for c in cars if stem == c or stem.startswith(c+"_")), key=len, default=None)      # a workshop part's names (addparts.py) go with its car's
        if car:                                                 # a part for a stock car: its pictures are the stock parts', which the game asks for
            cars[car] |= set().union(*(names(f.with_name(stem+t+".zft")) for t in ("", "_mid", "_hi")))
    rows = [f"{c}\t{n:016x}\n" for c, v in sorted(cars.items()) for n in sorted(v)]
    (d/"textures.tsv").write_text("".join(rows)); print(len(rows), "texture names for", sum(map(bool, cars.values())), "models")
