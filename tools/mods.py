"""Which workshop parts belong to a car, read from the vehicle table. Read-only.
  mods.py CAR...            per car: parts it may wear (usableMods of its family), by slot; how many bring a model of their own; how many other families may wear them
  mods.py --slot SLOT CAR   the parts of one slot in full
  mods.py --models CAR...   part models: where each is fixed to the car and which of the car's joints it hides; one line per car, then the joints
  mods.py --look CAR        the parts each look (appearance) of the car wears, by slot
  mods.py --tracker CAR...  which looks of the car carry a tracker, and which one"""
import collections
import sys
from pathlib import Path

from meta import N, S, Body, joaat, kind_of, startup
from schema import nm


def joints():
    return {"%08x" % joaat(n): n for n in (r.split("\t")[0] for r in open(Path(__file__).parents[1]/"tables/joints.tsv"))}


def places(b):
    """name -> (joint it is fixed to, joints it hides) of every part model"""
    k = kind_of("CVehicleModElementData"); J = joints(); at = lambda h: J.get(h, h); out = {}
    for o in b.rows(k):
        e = {nm(N, f): v for f, v in b.record(k, o).items()}
        out[e["name"]] = at(e["079baba7"]), [at(h) for h in e["hideBones"]]
    return out


def tables(words, b=None):
    b = b or Body(startup(), words)
    kind = {nm(N, k): k for k in S}
    get = lambda name: [{nm(N, f): v for f, v in b.record(kind[name], o).items()} for o in b.rows(kind[name])]
    return get("CVehicleModData"), get("CVehicleSpecData"), get("CVehiclePresetData")


if __name__ == "__main__":
    a = sys.argv[1:]; cars = [x for x in a[2 if a[0] == "--slot" else 0:] if x[0] != "-"]
    body = Body(startup(), cars); mods, specs, presets = tables(cars, body)
    if "--fields" in a:
        print(mods[0]); print({k: str(v)[:80] for k, v in specs[0].items()}); print({k: str(v)[:80] for k, v in presets[0].items()}); sys.exit()
    by = {m["name"]: m for m in mods}
    users = collections.Counter(x for s in specs for x in set(s["usableMods"]))
    print(len(mods), "parts,", len(specs), "families,", len(presets), "looks in the game")
    if a[0] == "--tracker":
        T = {"%08x" % joaat(f"{k}_tracker"): k for k in ("basic", "integrated", "advanced", "military")}
        has = [(p, T[x]) for p in presets for x in p["defaultMods"] if x in T]
        print(len(has), "looks with a tracker:", *(f"{n} {k}" for k, n in collections.Counter(k for _, k in has).most_common()))
        for car in cars:
            family = next(s for s in specs if s["vehicleType"] == car)["name"]
            print(f"{car}: {sum(p['Spec'] == family for p in presets)} looks, with a tracker:", *([f"{p['name']} {k}" for p, k in has if p["Spec"] == family] or ["none"]))
        sys.exit()
    if a[0] == "--models":
        el = places(body); used = collections.Counter(); hid = collections.Counter()
        for car in cars:
            s = next(s for s in specs if s["vehicleType"] == car); e = [el[y] for x in s["usableMods"] if x in by for y in by[x]["7e5d1612"] if y in el]
            used.update(p for p, _ in e if p); hid.update(h for _, hs in e for h in hs)
            print(f"{car}: {len(e)} part models, fixed to {len({p for p, _ in e if p})} joints, hiding {len({h for _, hs in e for h in hs})}")
        print("fixed to:", *(f"{k} {n}," for k, n in used.most_common())); print("hidden:", *(f"{k} {n}," for k, n in hid.most_common()))
        sys.exit()
    for car in cars:
        s = next(s for s in specs if s["vehicleType"] == car)
        slots = collections.defaultdict(list)
        for x in s["usableMods"]:
            slots[by[x]["slot"] if x in by else "(no record)"].append(x)
        if a[0] == "--slot":
            for x in slots[a[1]]:
                print({k: str(v)[:110] for k, v in by[x].items() if v not in ("", 0, None, [], {})}, "families", users[x])
            continue
        if a[0] == "--look":
            for p in presets:
                if p["Spec"] == s["name"]:
                    print(p["name"], collections.Counter(by[x]["slot"] if x in by else "?" for x in p["defaultMods"]))
            continue
        print(f"{car}: {len(s['usableMods'])} usable parts in {len(slots)} slots, {len(set(s['usableMods']))-len(set(s['usableMods'])&by.keys())} without a record")
        for k, v in sorted(slots.items(), key=lambda t: -len(t[1])):
            own = sum(users[x] == 1 for x in v); model = sum(bool(by.get(x, {}).get("7e5d1612")) for x in v)
            print(f"  {k:34s} {len(v):4d} parts, {own:3d} only for this car, {model:3d} with a model")
