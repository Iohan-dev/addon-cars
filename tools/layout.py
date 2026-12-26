"""Seats and ways in and out of a car: its layout record and everything that record names.
Needs DONORS/arch/layouts: the layout archive inside packs.rpf (rtread TITLE packs.rpf 0x8a4a000 dumpall DONORS/arch/layouts).
Usage: layout.py CAR...            seats and entry points, with the joints they name; ! marks a joint the car's skeleton does not have
       layout.py --full CAR...     also every field of the records used
       layout.py --joints CAR...   only the joints: named by the layout, missing in the skeleton
       layout.py --users           every layout with the types that use it"""
import json, sys
from collections import defaultdict
from functools import cache
import meta
from locations import DONORS, ROOT
from schema import joaat

FILE = {"CVehicleLayoutInfo": 21, "CVehicleSeatInfo": 19, "CVehicleSeatAnimInfo": 10, "CVehicleEntryPointInfo": 4, "CVehicleEntryPointAnimInfo": 12, "CVehicleExtraPointsInfo": 16}
JOINT = {"%08x" % joaat(j): j.lower() for j in (l.split("\t")[0] for l in [*open(ROOT/"tables/joints.tsv"), "trans_ext_boot", "door_extra_1", "ik_trunk_handle"])}  # the last three: found by trying names, on no examined car
SEATS, ENTRIES, LINKS, SEAT, SEATANIM, REAR = "15f3f6fb 0e782794 6f612b1d 196de9ad a320a21a 9f835e61".split()
ENTRY, ENTRYANIM, REACH, TO = "152fc8b0 ad46aa1b 685c0496 fb09d127".split()
SEATJOINT, FLAGS, SEEN = "d9781b77", "3165fb7d", "92e4233d"
PARTS = {"door": "ce43fe2e", "second": "81bd9c92", "handle": "37a54a15"}
WINDOW, SIDE, ENTRYFLAGS, KIND = "20a63613 4b4aa576 4b621302 531cd8a3".split()


@cache
def table(struct):
    """record name (hash) -> record; the name sits at +8, in the part taken over from the base structure"""
    b, k = meta.Body((DONORS/f"arch/layouts/{FILE[struct]}.bin").read_bytes()), meta.kind_of(struct)
    return {"%08x" % b.u("I", o+8)[0]: b.record(k, o) for o in b.rows(k)}


@cache
def types():
    b, k = meta.Body(meta.startup(), meta.cars()), meta.kind_of("CVehicleTypeData")
    at = {meta.nm(meta.N, f["name"]): f["at"] for f in meta.S[k]["fields"]}
    return [(b.u("I", o+at["gameName"])[0], b.name(b.u("I", o+at["gameName"])[0]), "%08x" % b.u("I", o+at["layout"])[0]) for o in b.rows(k)]


def layout_of(car):
    return next(l for h, _, l in types() if h == joaat(car))


def named(layout):
    """joint name or hash -> what names it"""
    out, l = defaultdict(list), table("CVehicleLayoutInfo")[layout]
    for i, s in enumerate(l[SEATS]):
        r = table("CVehicleSeatInfo")[s[SEAT]]
        for k in (SEATJOINT, "c339ca25", PARTS["door"]):
            if r[k]:
                out[JOINT.get(r[k], r[k].lower())].append(f"seat {i}")
    for i, e in enumerate(l[ENTRIES]):
        r = table("CVehicleEntryPointInfo")[e[ENTRY]]
        for what, k in PARTS.items():
            if r[k]:
                out[JOINT.get(r[k], r[k].lower())].append(f"entry {i} {what}")
    return out


def skeleton(car):
    f = DONORS/(car+".json")
    return {b["name"].lower() for b in json.loads(f.read_text())["drawable"]["skeleton"]} if f.exists() else None


def fields(r):
    return "; ".join(f"{meta.nm(meta.N, k)}={v}" for k, v in r.items() if v not in ("", 0, 0.0, 1.0, -1.0, [], None, "map") and not isinstance(v, (dict, list)) and not (isinstance(v, tuple) and not any(v)))


def show(car, full):
    name = layout_of(car); l, have = table("CVehicleLayoutInfo")[name], skeleton(car)
    j = lambda h: (lambda x: x+("!" if have is not None and x not in have else ""))(JOINT.get(h, h.lower())) if h else "-"
    order = [s[SEAT] for s in l[SEATS]]
    print(f"{car}: layout {name}, {len(order)} seats, {len(l[ENTRIES])} entry points, shared by {sum(x == name for *_, x in types())} types")
    for i, s in enumerate(l[SEATS]):
        r = table("CVehicleSeatInfo")[s[SEAT]]
        print(f"  seat {i} {j(r[SEATJOINT]):18s} {r[SEEN]:16s} moves on to {[order.index(x['06704b97']) if x['06704b97'] in order else x['06704b97'] for x in s[LINKS]]} {r[FLAGS]}")
        if full:
            print("      ", fields(r)); print("       animation", s[SEATANIM], fields(table("CVehicleSeatAnimInfo").get(s[SEATANIM], {})))
    for i, e in enumerate(l[ENTRIES]):
        r = table("CVehicleEntryPointInfo")[e[ENTRY]]
        print(f"  entry {i:2d} {r[KIND]:19s} {r[SIDE]:10s} to seats {[order.index(x[TO]) for x in e[REACH] if x[TO] in order]}", " ".join(f"{w} {j(r[k])}" for w, k in PARTS.items() if r[k]), r[ENTRYFLAGS])
        if full:
            print("      ", fields(r)); print("       animation", e[ENTRYANIM], fields(table("CVehicleEntryPointAnimInfo").get(e[ENTRYANIM], {})))


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if x[0] != "-"]
    if "--users" in sys.argv:
        users = defaultdict(list)
        for _, n, l in types():
            users[l].append(n)
        for l, u in sorted(users.items(), key=lambda x: -len(x[1])):
            r = table("CVehicleLayoutInfo").get(l)
            print(l, f"{len(r[SEATS])} seats {len(r[ENTRIES])} entries" if r else "NOT IN THE FILE", len(u), " ".join(sorted(u)))
        print(len(users), "layouts used by", len(types()), "types;", len(table("CVehicleLayoutInfo")), "in the file")
    elif "--joints" in sys.argv:
        for c in a:
            n, have = named(layout_of(c)), skeleton(c)
            miss = {k: v for k, v in n.items() if k not in have}
            print(f"{c}: {len(n)} joints named, {len(miss)} missing", {k: v for k, v in miss.items()})
    else:
        for c in a:
            show(c, "--full" in sys.argv)
