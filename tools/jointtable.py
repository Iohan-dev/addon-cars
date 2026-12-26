"""Writes tables/joints.tsv: every joint name of the seven cars, who has it and what uses it. Read-only.

  jointtable.py           write the table and print a summary
  jointtable.py flags     are the joint flags what they seem to be?

Columns: name; cars (letters: v p d s i t e for car.CARS, a g y r b m for the sedan, SUV, pickup, van, motorcycle and truck of car.TYPES); parent (most common one, * if it differs);
moves (may be shifted, not only turned); limit (axis and degrees, sign included); mesh (b, m, h: a geometry of the base, _mid or
_hi file uses it); part (own collision part and fragment group); shape (listed by joint); body (own body in the damage cage);
lamp (in the list of lamp sizes)."""
import collections
import struct
import sys

import numpy as np

from anatomy import NONE, bodies, joints
from bytemap import CARS, TYPES, TIERS, Map
from locations import ROOT


def bones(m):
    return m.ptr(m.ptr(m.ptr(0x18)+0x18)+0x28)


def limits(m):
    """{joint hash: (low, high) angles about x, y, z}"""
    head = m.ptr(m.ptr(0x18)+0x90)
    if head is None:
        return {}
    at, out = m.ptr(head+0x30), {}
    for i in range(m.u("I", head+0x28)):
        q = np.frombuffer(m.v, "<f4", 8, at+48*i)
        out[m.u("I", at+48*i+0x20)] = q[:3], q[4:7]
    return out


def used(m):
    """Joints that geometries use."""
    d, out = m.ptr(0x18), set()
    for level in range(4):
        at = m.ptr(d+0x50+8*level)
        for i in range(m.u("H", at+8) if at is not None else 0):
            x = m.ptr(m.ptr(at)+8*i)
            n, mask = m.u("H", x+0x36), m.ptr(x+0x28)
            bits = np.unpackbits(np.frombuffer(m.v, "u1", 144*n, mask), bitorder="little").reshape(n, -1)
            out |= set(np.flatnonzero(bits.any(0)).tolist())
    return out


def table():
    rows = collections.defaultdict(lambda: collections.defaultdict(list))
    for car, letter in zip(CARS+TYPES, "vpdsite"+"agyrbm"):
        m = Map(car)
        name, b, limit = joints(m), bones(m), limits(m)
        group = {m.u("I", m.ptr(0x20)+112*i+8) for i in range(m.groups)}
        cage = {x[6] for x in bodies(m)}
        shapes = m.ptr(0x38)
        listed = {m.u("I", m.ptr(shapes)+0x40*i+0x38) for i in range(m.u("I", shapes+0x10))} if shapes is not None else set()
        mesh, lamp = {}, set()
        for tier, t in zip(TIERS, "bmh"):
            other = Map(car+tier)
            if [x for x, _ in joints(other)] != [x for x, _ in name]:
                raise SystemExit(f"{car}{tier}: other joints than the base file")
            mesh[t] = used(other)
            at = other.ptr(other.ptr(other.ptr(0x18)+0x18)+0x50)
            if at is not None:
                lamp |= set(struct.unpack_from(f"<{other.u('I', at+0x88)}I", other.v, at+0xb8))
        for i, (x, p) in enumerate(name):
            h, r = m.u("I", b+80*i+0x1c), rows[x]
            r["cars"].append(letter)
            r["parent"].append(name[p][0] if p >= 0 else "-")
            if m.u("I", b+80*i+0x40) & 0x70 == 0x70:
                r["moves"].append(letter)
            for low, high in [limit[h]] if h in limit else []:
                r["limit"] += [f"{'xyz'[k]}{np.degrees(v):+.0f}" for q in (low, high) for k, v in enumerate(q) if v]
            r["mesh"] += [t for t in mesh if i in mesh[t]]
            for key, yes in (("part", h in group), ("shape", h in listed), ("body", i in cage), ("lamp", i in lamp)):
                if yes:
                    r[key].append(letter)
    return rows


def write():
    rows = table()
    out = ROOT/"tables/joints.tsv"
    out.parent.mkdir(exist_ok=True)
    keys = ("cars", "parent", "moves", "limit", "mesh", "part", "shape", "body", "lamp")
    lines = ["\t".join(("name", *keys))]
    for x, r in sorted(rows.items(), key=lambda q: (-len(q[1]["cars"]), q[0].lower())):
        cells = ["".join(r["cars"])]
        (first, n), *more = collections.Counter(r["parent"]).most_common()
        cells.append(first+"*"*bool(more))
        cells += ["".join(r["moves"]), " ".join(sorted(set(r["limit"]))), "".join(t for t in "bmh" if t in r["mesh"])]
        cells += ["".join(r[k]) for k in keys[5:]]
        lines.append("\t".join((x, *cells)))
    out.write_text("\n".join(lines)+"\n")
    seven = lambda x: len(set(x) & set("vpdsite")) == len(CARS)
    rows = {x: r for x, r in rows.items() if set(r["cars"]) & set("vpdsite")}  # the summary is about the seven cars
    every = [r for r in rows.values() if seven(r["cars"])]
    print(f"{len(rows)} names; {len(every)} in every car, of which", ", ".join(
        f"{sum(seven(r[k]) for r in every)} {what}" for k, what in (("part", "are a part of their own"), ("body", "have a body in the cage"), ("moves", "may be shifted"))),
        "and", sum(not (r["mesh"] or r["part"] or r["body"] or r["shape"] or r["lamp"]) for r in every), "used by no record looked at here")


def flags():
    kids, limited = collections.Counter(), collections.Counter()
    for car in CARS:
        m = Map(car)
        name, b, limit = joints(m), bones(m), limits(m)
        parents = {p for _, p in name}
        for i in range(m.joints):
            f = m.u("I", b+80*i+0x40)
            kids[bool(f & 0x1000) == (i in parents)] += 1
            limited[bool(f & 8) == (m.u("I", b+80*i+0x1c) in limit)] += 1
    print(f"0x1000 says it has children: right {kids[True]}, wrong {kids[False]}; 0x8 says it has a limit: right {limited[True]}, wrong {limited[False]}")


if __name__ == "__main__":
    flags() if sys.argv[1:] == ["flags"] else write()
