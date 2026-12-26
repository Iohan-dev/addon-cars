"""How the records of the vehicle table fit together, checked over every vehicle in the game: model.py [CAR...]
model.py --shared: what the options are that are no part of the vehicle table; reads the shared parts in data.rpf (needs tools/rtread)
type record <- spec (one car that can be owned) <- recipes (random build for traffic and parked cars) and presets (fixed builds)."""
import collections, re, sys
import meta
from meta import Body, S, joaat, kind_of, startup
from schema import joaat as J
cars = [a for a in sys.argv[1:] if a != "--shared"]
b = Body(startup(), cars)
K = {k: kind_of(k) for k in ("CVehicleTypeData", "CVehicleSpecData", "CVehicleRecipeData", "CVehiclePresetData", "CVehicleModData", "CVehicleRecipeSlot", "CVehicleRecipeOption")}
off = {k: {n: f for f in S[h]["fields"] for n in (f["name"], meta.nm(meta.N, f["name"]))} for k, h in K.items()}


def get(k, o, name):
    f = off[k][name]; return b.value(f, o+f["at"])


def u32(k, o, name):
    return b.u("I", o+off[k][name]["at"])[0]


types = list(b.rows(K["CVehicleTypeData"]))
spec = {u32("CVehicleSpecData", o, "name"): o for o in b.rows(K["CVehicleSpecData"])}
recipes, presets = collections.defaultdict(list), collections.defaultdict(list)
[recipes[u32("CVehicleRecipeData", o, "vehicleSpec")].append(o) for o in b.rows(K["CVehicleRecipeData"])]
[presets[u32("CVehiclePresetData", o, "Spec")].append(o) for o in b.rows(K["CVehiclePresetData"])]
mods = {u32("CVehicleModData", o, "name") for o in b.rows(K["CVehicleModData"])}
print("types", len(types), "specs", len(spec), "recipes", sum(map(len, recipes.values())), "presets", sum(map(len, presets.values())), "mods", len(mods))
print("recipes without a spec", sum(len(v) for k, v in recipes.items() if k not in spec), "presets without a spec", sum(len(v) for k, v in presets.items() if k not in spec))
vt = off["CVehicleSpecData"]["vehicleType"]["at"]
specs_of = collections.Counter(b.u("Q", o+vt)[0] for o in spec.values())
print("types used by specs", len(specs_of), "most specs per type", specs_of.most_common(1)[0][1])
sums, unknown, total = collections.Counter(), collections.Counter(), 0
for rows in recipes.values():
    for o in rows:
        f = off["CVehicleRecipeData"]["Slots"]; cap, n, r = b.u("IIQ", o+f["at"])
        for i in range(n):
            _, at = meta.address(r, b.t, 64*n); at += 64*i
            c2, m, q = b.u("IIQ", at+8)
            if m:
                _, a = meta.address(q, b.t, 8*m); w = [b.u("If", a+8*x) for x in range(m)]
                s = sum(x for _, x in w); sums["100" if abs(s-100) < .1 else "0" if s == 0 else "other"] += 1
                total += m; unknown.update(b.name(k) for k, _ in w if k not in mods)
print("option chances per slot add up to", dict(sums), "options", total, "no mod with that name", sum(unknown.values()), dict(unknown.most_common(3)))
if "--shared" in sys.argv:
    import subprocess
    from locations import DONORS, EXE, GAME, ROOT
    f = DONORS/"arch/data/row476.bin"; f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        subprocess.run([ROOT/"tools/rtread/target/release/rtread", EXE, GAME/"data.rpf", "0", "dump", "476", f], check=True, capture_output=True)
    s = Body(f.read_bytes()); shared = {s.u("I", o+off["CVehicleModData"]["name"]["at"])[0] for o in s.rows(K["CVehicleModData"])}
    null = J("null"); names = {int(k, 16) if re.fullmatch("[0-9a-f]{8}", k) else J(k) for k in unknown}
    print(f"shared parts {len(shared)}; options that are no part of the vehicle table: {len(names)}, null {null in names}, shared parts {len(names & shared)}, neither {len(names-shared-{null})}")
for c in cars:
    o = next(o for o in types if u32("CVehicleTypeData", o, "gameName") == J(c))
    import mmh3
    sp = [s for s in spec.values() if b.u("Q", s+vt)[0] == mmh3.hash64(c.encode(), signed=False)[0]]
    ks = [u32("CVehicleSpecData", s, "name") for s in sp]
    lay = u32("CVehicleTypeData", o, "layout")
    print(f"{c:10s} specs {len(sp)} recipes {sum(len(recipes[k]) for k in ks)} presets {sum(len(presets[k]) for k in ks)} usable mods {sum(len(get('CVehicleSpecData', s, 'usableMods')) for s in sp)}",
          f"slots closed {sum(len(get('CVehicleSpecData', s, 'disabledSlots')) for s in sp)} class {get('CVehicleTypeData', o, 'vehicleClass')} type {get('CVehicleTypeData', o, 'type')} layout shared by {sum(u32('CVehicleTypeData', x, 'layout') == lay for x in types)}")
