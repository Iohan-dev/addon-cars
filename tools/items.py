"""Read-only: the shop item of every car (CVehicleSpecData.itemId), and who shares one.
  items.py [CAR...]              family record, item key and model of these cars (default: a summary of all)
  items.py --body FILE CAR...    the same in a built startup set (startup.deflate)
  items.py --compare TSV         compares with a list "KEY<tab>MODEL" kept by a shop mod"""
import collections, re, sys, zlib
from pathlib import Path
import mmh3
from meta import N, S, Body, startup

SPEC, TYPE = "CVehicleSpecData", "CVehicleTypeData"


def of(name):
    return next(k for k in S if N.get(int(k, 16)) == name)


def fields(kind):
    return {N.get(int(f["name"], 16), f["name"]): f["at"] for f in S[kind]["fields"]}


def specs(raw):
    """(family, item key, 64-bit model, discoverable) of every family record"""
    b = Body(raw); k = of(SPEC); f = fields(k)
    return [(b.u("I", o+f["name"])[0], b.u("I", o+f["itemId"])[0], b.u("Q", o+f["vehicleType"])[0], b.b[o+f["discoverable"]]) for o in b.rows(k)]


if __name__ == "__main__":
    a = sys.argv[1:]; raw = startup()
    if a[:1] == ["--body"]:
        raw = zlib.decompressobj().decompress(Path(a[1]).read_bytes()); a = a[2:]
    R = specs(raw)
    if a[:1] == ["--compare"]:
        have = {(i, m & 0xffffffff) for _, i, m, _ in R} | {(i, m) for _, i, m, _ in R}; items = {i for _, i, _, _ in R}; n = same = known = 0
        for line in Path(a[1]).read_text(errors="replace").splitlines():
            c = line.split("\t"); key = next((int(x, 16) for x in c if re.fullmatch("(0x)?[0-9A-Fa-f]{8}", x)), None)
            if key is None:
                continue
            n += 1; known += key in items
            same += any((key, mmh3.hash64(x.lower().encode(), signed=False)[0]) in have for x in c)
        print(f"{n} rows; key is an item of a family record: {known}; of the family of the same model: {same}")
    elif a:
        for car in a:
            h = mmh3.hash64(car.encode(), signed=False)[0]
            for fam, item, m, d in R:
                if m == h:
                    print(f"{car}: family {fam:08x} item {item:08x} discoverable {d}; families with this item: {sum(x[1] == item for x in R)}")
    else:
        c = collections.Counter(i for _, i, _, _ in R)
        print(f"{len(R)} families, {sum(i != 0 for _, i, _, _ in R)} with an item, {len([i for i in c if i])} different items, shared: {[(hex(i), n) for i, n in c.items() if n > 1 and i]}")
