"""Vehicle types side by side: typetable.py [MODEL...]   (default: Vitello, Schafter3 and the six other types)
Writes tables/types.tsv and prints it. Model files: copymodels.py; component catalogs: found by donorfacts.py. Read-only."""
import collections, struct, sys
from anatomy import bodies, joints, models, shape_kinds
from bytemap import Map
from car import TYPES
from donorfacts import catalog, h64, pools
from late_vehicle_package import hash32
from locations import EXE, ROOT
from meta import Body, N, S, flat, kind_of, startup
import handling_catalog, handling_map
from local_game_resources import LocalGameResources

cars = sys.argv[1:] or ["vitello", "schafter3", *TYPES]
b = Body(startup(), cars); T = kind_of("CVehicleTypeData"); stock = LocalGameResources(EXE).handling(); H = handling_catalog.split(stock)
kind = {i: N.get(k := struct.unpack_from("<I", stock, 8+16*(i-1))[0], f"{k:08x}").removesuffix("HandlingData") for i in H}
types = {r["modelName"]: r for r in (dict(flat(b.record(T, o))) for o in b.rows(T)) if r.get("modelName") in cars}
rows = collections.OrderedDict()


def pose(m):
    """one 3x4 matrix per joint; in truck and motorcycle all of them are the unit matrix (the skin matrices of the car at rest)"""
    p = m.ptr(0x90)
    if not p:
        return "no"
    unit = (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0)*m.joints
    have = struct.unpack_from(f"<{len(unit)}f", m.v, p+0x20)
    return "unit matrices" if max(abs(a-b) for a, b in zip(have, unit)) < 1e-5 else "yes"


put = lambda key, value: rows.setdefault(key, []).append(value)
for c in cars:
    m, t = Map(c), types[c]; name = {x for x, _ in joints(m)}
    put("joints", m.joints); put("parts with own collision", m.children); put("bodies in the damage cage", len(bodies(m))); put("stored pose", pose(m))
    put("glass data", "yes" if m.ptr(0xe8) else "no")
    w = shape_kinds(m); put("wheel discs in the collision", w.get("disc", 0)); put("doors", sum(f"door_{s}" in name for s in ("dside_f", "pside_f", "dside_r", "pside_r")))
    put("seats", sum(x.startswith("seat_") and x[5:] in ("dside_f", "pside_f", "dside_r", "pside_r", "dside_r1", "pside_r1", "f", "r") for x in name))
    for tier, what in (("_hi", "close"), ("_mid", "medium"), ("", "far")):
        levels = collections.Counter()
        for level, r in models(Map(c+tier)):
            levels[level] += sum(x[1] for x in r)
        put(f"triangles, {what}", " / ".join(map(str, levels.values())))
    q = pools(catalog(c)[2])[0x06b510a2]; put("wheels in the wheel table", next(struct.unpack_from("<I", q, i+16)[0] for i in range(0, len(q), 56) if struct.unpack_from("<Q", q, i+8)[0] == h64(c)))
    for key in ("type", "vehicleClass", "layout", "lodDistances", "HDTextureDist", "dirtLevelMin", "dirtLevelMax", "damageMapScale", "damageOffsetScale", "wheelType", "plateType", "frequency", "identicalModelSpawnDistance", "minSeatHeight"):
        put(key, t.get(key, ""))
    at = next(i for i in range(0, len(H[79]), 72) if struct.unpack_from("<I", H[79], i+8)[0] == hash32(c)); n, _, child = struct.unpack_from("<IIQ", H[79], at+16)
    put("handling parts", " ".join(sorted(kind[x & 0xfffff] for x in struct.unpack_from(f"<{n}Q", H[7], child >> 20))))
out = "\n".join(["\t".join(["", *cars]), *("\t".join([k, *map(str, v)]) for k, v in rows.items())])+"\n"
(ROOT/"tables/types.tsv").write_text(out); print(out, end="")
