"""What the model files of a car's workshop parts hold: collision shapes, damage cage. Read-only. Reads the coarse file of each part; the parts
of the Vitello also have a middle and a fine one (`_mid`, `_hi`).
Usage: partfiles.py CAR [--each] [--cage]     one line for the car, with --each also a line per part
--cage: is a part's cage the piece of the car's cage around the joint the part is fixed to? (nodes compared; needs stock.py CAR)"""
import collections, os, re, struct, sys
import mmh3
import numpy as np
from copymodels import fragment, rtread
from locations import WORK
from meta import N, Body, kind_of, startup
from mods import places
from schema import nm

V = 0x50000000


def rows(b, kind):
    k = kind_of(kind)
    return {r["name"]: r for o in b.rows(k) for r in [{nm(N, f): v for f, v in b.record(k, o).items()}]}


def nodes(v, cage):
    """[(joint, places of the nodes)] of each body of a damage cage"""
    word = lambda o: struct.unpack_from("<Q", v, o)[0]-V
    rows = [struct.unpack_from("<11H", v, word(cage+0x30)+22*i) for i in range(struct.unpack_from("<H", v, cage+0x38)[0])]
    return [(x[6], np.frombuffer(v, "<f4", 3*x[2], word(cage+0x40)+12*x[3]).reshape(-1, 3)) for x in rows]


def carrier(v, cage, car):
    """names of the car's bodies whose nodes are those of the part, apart from a shift; and the shift"""
    (_, mine), = nodes(v, cage)
    names, m = car
    found = [(names[j], (n-mine).mean(0)) for j, n in nodes(m.v, m.ptr(0xa0)) if len(n) == len(mine) and np.ptp(n-mine, axis=0).max() < 1e-3]
    return found


def main(car, each, cages):
    if cages:
        from anatomy import joints
        from bytemap import Map
        m = Map(car); whole = [n for n, _ in joints(m)], m
    b = Body(startup()); parts, models, at = rows(b, "CVehicleModData"), rows(b, "CVehicleModElementData"), places(b)
    names = (car, f"{mmh3.hash64(car.encode(), signed=False)[0]:016x}")
    family = next(r for r in rows(b, "CVehicleSpecData").values() if str(r["vehicleType"]).lstrip("#") in names)
    assets = {models[m]["Asset"].lstrip("#"): m for p in family["usableMods"] if p in parts for m in parts[p]["7e5d1612"] if m in models}
    assets.pop(names[1], None); assets.pop(car, None)  # the body of the car is a part too
    count, lines, cut = collections.Counter(), [], collections.Counter()
    for base, row, name, _ in re.findall(r"base (\S+) row (\d+) name (\S+) off \S+ stored (\d+)", rtread("0", "find", *assets)):
        raw = WORK/f"{name}.{os.getpid()}.part"
        try:
            rtread(base, "raw", row, raw); d = raw.read_bytes()
        finally:
            raw.unlink(missing_ok=True)
        f = fragment(d, len(d)); v = f[16:16+(struct.unpack_from("<I", f, 8)[0] & ~15)]
        slot = lambda o: struct.unpack_from("<Q", v, o)[0]
        groups, shapes = struct.unpack_from("<HH", v, 0x34); text = slot(0xa8)-V
        has = ("collision" if slot(0x28) else "no collision") + (", cage" if slot(0xa0) else ", no cage")
        cells = struct.unpack_from("<H", v, slot(0xa0)-V+0x68)[0] if slot(0xa0) else 0
        count[has] += 1; joint, hides = at[assets[name]]; note = ""
        if cages and slot(0xa0):
            found = carrier(v, slot(0xa0)-V, whole); cut["same as " + found[0][0] if found else "no such body"] += 1
            note = "cage of " + " and ".join(f"{n} moved by {d[0]:.2f} {d[1]:.2f} {d[2]:.2f}" for n, d in found)
        lines.append(f"  {v[text:v.index(0, text)].decode():44} on {joint or '-':22} {has:24} {groups} group {shapes} shapes {cells} cells {('hides '+' '.join(hides)) if hides else ''} {note}")
    if each:
        print(*sorted(lines), sep="\n")
    print(f"{car}: {len(lines)} part files; " + "; ".join(f"{k} {n}" for k, n in sorted(count.items())) + ("; cages: " + ", ".join(f"{k} {n}" for k, n in sorted(cut.items())) if cages else ""))


if __name__ == "__main__":
    main(sys.argv[1], "--each" in sys.argv, "--cage" in sys.argv)
