"""Adds words from standard input to tables/names.txt when the program uses their hash for something still unnamed. Prints what matched, to be judged by eye.
Usage: printf 'word\n...' | addnames.py [--keep]     (without --keep nothing is written)
       addnames.py --harvest    every word of the clear-text files in DONORS/arch (rtread dumpall); matches go to work/names.txt, which is not published"""
import re, sys
from locations import DONORS
from schema import ROOT, WORK, hashes, load, names, nm


def harvest():
    out = set()
    for p in (DONORS/"arch").glob("*/*.bin"):
        b = p.read_bytes()
        if b[:1] == b"<" or b[:4] == b"\xef\xbb\xbf<" or b[:4] == b"PSIN" and b[8:12] == b"pppp":
            out |= {x.decode() for x in re.findall(rb"[A-Za-z_][A-Za-z0-9_]{2,60}", b)}
    return out | {w for x in out for w in x.split("_") if len(w) > 2}


d, N = load(), names(); S = d["structures"]; where = {}
for h, s in S.items():
    where.setdefault(int(h, 16), []).append("structure %d bytes" % s["size"])
    for f in s["fields"]:
        where.setdefault(int(f["name"], 16), []).append(f"{nm(N, h)}+{f['at']} {f['type']}")
for h, e in d["enums"].items():
    where.setdefault(int(h, 16), []).append("value list")
    for v, x in e:
        where.setdefault(int(x, 16), []).append(f"{nm(N, h)} = {v}")
words = sorted(w for w in (harvest() if "--harvest" in sys.argv else set(sys.stdin.read().split())) if len(w) < 64); hit = {}
for form in (words, [w.lower() for w in words]):
    for w, h in zip(words, hashes(form).tolist()):
        if h in where and h not in N:
            hit.setdefault(h, w)
for h, w in hit.items():
    print("%08x" % h, w, where[h][:3], len(where[h]))
if ("--keep" in sys.argv or "--harvest" in sys.argv) and hit:
    with open(WORK/"names.txt" if "--harvest" in sys.argv else ROOT/"tables/names.txt", "a") as f:
        f.write("\n".join(dict.fromkeys(hit.values()))+"\n")
