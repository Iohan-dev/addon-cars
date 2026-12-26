"""Writes tables/fields.tsv: every field of the records that describe a vehicle, over the whole game. Read-only.
Columns: structure; offset; field; type; default; set (rows that differ from the default) of rows; kinds (different values); range (numbers: smallest and largest);
seven (of the seven cars: = all alike, or how many different values)."""
import os
os.environ["PUBLIC_NAMES"] = "1"  # the table is published
import meta
import handling_catalog as hc
from locations import DONORS, GAME, ROOT
from layout import FILE
from schema import joaat, label
CARS = ("vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus")
N, S = meta.N, meta.S


def flat(k, at=0, pre="", depth=0):
    for f in S[k]["fields"]:
        name = pre+meta.nm(N, f["name"])
        if f["type"] == "struct" and not f["sub"] and f.get("of") in S and depth < 4:
            yield from flat(f["of"], at+f["at"], name+".", depth+1)
        else:
            yield name, dict(f, at=at+f["at"])


def rows(b, k, key=None):
    fs = list(flat(k)); all_ = list(b.rows(k))
    if not all_:
        return
    mine = [o for o in all_ if key and b.u("I", o+key)[0] in {joaat(c) for c in CARS}]
    for i, (name, f) in enumerate(fs):
        nxt = fs[i+1][1]["at"] if i+1 < len(fs) else S[k]["size"]
        w = 4 if nxt-f["at"] >= 4 else 2 if nxt-f["at"] >= 2 else 1
        get = lambda o: b.value(f, o+f["at"], 5, w)
        v = [get(o) for o in all_]; dflt = f.get("default", 0)
        dflt = float("%.6g" % dflt) if isinstance(dflt, float) else dflt
        on = [x for x in v if x not in (dflt, "", [], None) and not (dflt == 0 and x in (0, 0.0)) and not (isinstance(x, tuple) and not any(x))]
        num = [x for x in v if isinstance(x, (int, float)) and not isinstance(x, bool)]
        rng = f"{min(num):g}..{max(num):g}" if num and len(num) == len(v) and f["type"] not in ("enum", "bitset", "bool") else ""
        s = len({str(get(o)) for o in mine})
        yield "\t".join(map(str, (meta.nm(N, k), f["at"], name, f["type"]+("" if not f.get("item") else " of "+f["item"]["type"]), f"{dflt:g}" if dflt else "", f"{len(on)}/{len(v)}", len({str(x) for x in v}), rng, "=" if s == 1 else s if s else "")))


table = meta.Body(meta.startup()); out = ["structure\toffset\tfield\ttype\tdefault\tset\tkinds\trange\tseven"]
T = meta.kind_of("CVehicleTypeData"); at = {meta.nm(N, f["name"]): f["at"] for f in S[T]["fields"]}
for s in ("CVehicleTypeData", "CVehicleSpecData", "CVehicleRecipeData", "CVehicleRecipeSlot", "CVehiclePresetData", "CVehicleModData", "CVehicleModElementData"):
    out += rows(table, meta.kind_of(s), at["gameName"] if s == "CVehicleTypeData" else None)
hand = meta.Body(hc.original(GAME/"data.rpf")); E = meta.kind_of("CHandlingEntry")
key = next(f["at"] for f in S[E]["fields"] if meta.nm(N, f["name"]) == "HandlingName")
for h in sorted({"%08x" % k for k, n, _ in hand.t} & S.keys()):
    out += rows(hand, h, key if h == E else None)
for s, n in FILE.items():
    out += rows(meta.Body((DONORS/f"arch/layouts/{n}.bin").read_bytes()), meta.kind_of(s))
(ROOT/"tables/fields.tsv").write_text("\n".join(out)+"\n")
rs = [x.split("\t") for x in out[1:]]
print(len(rs), "fields;", sum(r[5].startswith("0/") for r in rs), "never set;", sum(r[6] == "1" for r in rs), "the same in every row")
t = [r for r in rs if r[0] == "CVehicleTypeData"]
print("type record:", len(t), "fields,", sum(r[5].startswith("0/") for r in t), "never set,", sum(r[8] == "=" for r in t), "alike in the seven cars,", sum(r[8] not in ("=", "") for r in t), "differ")
