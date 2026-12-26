"""What an add-on's records contain next to its donor's, field by field: compare.py STARTUP DONOR ADDON
STARTUP: startup.deflate of a built set. Prints the type record, the spec, and how many recipes, presets and files each has."""
import sys, zlib
from pathlib import Path
import meta
from meta import Body, N, S, flat, joaat, kind_of
raw = Path(sys.argv[1]).read_bytes(); donor, addon = sys.argv[2:4]
body = zlib.decompress(raw, 15 if raw[0] == 0x78 else -15)
b = Body(body, [c+s for c in (donor, addon) for s in ("", "/vehicleinfo", "/vehicleinfostr", "/handlinginfo", "/lights", "/hullinfo")])
fd = lambda k: {meta.nm(N, f["name"]): f for f in S[k]["fields"]}
T, C, R, P = map(kind_of, ("CVehicleTypeData", "CVehicleSpecData", "CVehicleRecipeData", "CVehiclePresetData"))
print("records of each kind:", {meta.nm(N, k): sum(1 for _ in b.rows(k)) for k in (T, C, R, P)})
model = {b.value(fd(T)["modelName"], o+fd(T)["modelName"]["at"]): o for o in b.rows(T)}
types = [flat(b.record(T, model[c])) for c in (donor, addon)]
spec = {b.value(fd(C)["vehicleType"], o+fd(C)["vehicleType"]["at"]): o for o in b.rows(C)}
specs = [flat(b.record(C, spec[c])) for c in (donor, addon)]
for title, (x, y) in (("type record", types), ("spec", specs)):
    print("==", title, "different fields")
    for k in dict.fromkeys([*x, *y]):
        if x.get(k) != y.get(k):
            print(f"  {k:28s} {str(x.get(k))[:90]} -> {str(y.get(k))[:90]}")
for t, k, f in (("recipes", R, "vehicleSpec"), ("presets", P, "Spec")):
    g = fd(k)[f]["at"]; key = [b.u("I", spec[c]+fd(C)["name"]["at"])[0] for c in (donor, addon)]
    print(t, [sum(b.u("I", o+g)[0] == q for o in b.rows(k)) for q in key])
