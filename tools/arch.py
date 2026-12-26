"""Names and kinds of the files of an unpacked archive (rtread dumpall into DONORS/arch/NAME): arch.py NAME [TEXT]
Names come from the public word lists; the listing (rtread list) is read from work/NAME.list."""
import re, sys
import mmh3
import meta
from locations import DONORS, WORK
from schema import word_lists


def listing(name):
    words = {mmh3.hash64(w.encode(), signed=False)[0]: w for w in dict.fromkeys(w.lower() for ws in word_lists() for w in ws)}
    for line in open(WORK/f"{name}.list"):
        if m := re.match(r"row (\d+) .*?unpacked (\d+)", line):
            yield m[1], int(m[2]), next((words[int(x, 16)] for x in re.findall(r"c\d+=(\w+)", line) if int(x, 16) in words), "?")


def kind(b):
    q = b[16:] if b[:4] in (b"RSC8", b"8CSR") else b
    if q[:4] == b"PSIN" and q[8:12] == b"pppp":
        return "older table form"
    try:
        t = meta.blocks(q)
    except Exception:
        return repr(b[:4])[1:]
    ks = {"%08x" % k: n for k, n, _ in t}
    return " ".join(f"{meta.nm(meta.N, k)}:{n//max(1, meta.S[k]['size'])}" for k, n in ks.items() if k in meta.S and k != "d25ffb01")


if __name__ == "__main__":
    a = sys.argv[1]
    for row, size, name in sorted(listing(a), key=lambda x: x[2]):
        if not sys.argv[2:] or sys.argv[2] in name:
            p = DONORS/"arch"/a/(row+".bin")
            print(f"{row:>5s} {size:9d} {name:60s} {kind(p.read_bytes())[:160] if p.is_file() else 'not unpacked'}")
