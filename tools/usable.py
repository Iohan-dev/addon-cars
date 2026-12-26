"""Which stock vehicles the compiler can copy the driving profile of, tried one by one. Read-only.
  usable.py            totals, and the vehicles without a profile of their own name
  usable.py NAME...    these vehicles, with the parts of their profile
Uses the clone vehicle-forge-any beside the usual one: only that one has any-donor.patch."""
import struct, sys
from locations import CLONE, EXE
sys.path.insert(0, str(CLONE.with_name("vehicle-forge-any")/"compiler"))
import donor_profiles
import handling_catalog
from late_vehicle_package import hash32
from local_game_resources import LocalGameResources
from meta import N, Body, flat, kind_of, startup

stock = LocalGameResources(EXE).handling(); H = handling_catalog.split(stock); size = handling_catalog.part_sizes(H)
name = lambda i: N.get(k := struct.unpack_from("<I", stock, 8+16*(i-1))[0], f"{k:08x}").removesuffix("HandlingData")
row = {struct.unpack_from("<I", H[79], i+8)[0]: struct.unpack_from("<IIQ", H[79], i+16) for i in range(0, len(H[79]), 72)}
b = Body(startup(), []); T = kind_of("CVehicleTypeData")
cars = sys.argv[1:] or sorted(m.lower() for o in b.rows(T) if (m := dict(flat(b.record(T, o))).get("modelName")))
none, bad = [], []
handling_catalog.hash32 = lambda n: int(n[1:], 16) if n.startswith("#") else hash32(n)  # "#6abd326b": a profile known by its hash only


def copied(profile):
    donor_profiles.EXTRA.setdefault(profile, {}); donor_profiles.PINS.setdefault(profile, ())
    try:
        handling_catalog.extend(stock, ["zzcopy"], donors={"zzcopy": profile})
    except ValueError as e:
        bad.append(f"{profile}: {e}")
        return False
    return True


for c in cars:
    if hash32(c) not in row:
        none.append(c); continue
    n, _, child = row[hash32(c)]; parts = [x & 0xfffff for x in struct.unpack_from(f"<{n}Q", H[7], child >> 20)]
    copied(c)
    if sys.argv[1:]:
        print(c, " ".join(f"{name(i)}:{size[i]}" for i in parts))
print(len(size), "kinds of part with a known size;", len(cars)-len(none)-len(bad), "of", len(cars), "vehicles can be copied;", len(bad), "can't", *bad)
if none:
    print("no profile of their own name:", *none)
    # their type names another record of the catalog
    named = {r["modelName"].lower(): r.get("handlingId") for o in b.rows(T) if (r := dict(flat(b.record(T, o)))).get("modelName")}
    print("their types name:", *(f"{c}={named[c]}" for c in none if c in named))
    print(sum(int(str(named.get(c, "0")), 16) in row for c in none), "of", len(none), "are in the catalog,", len({named.get(c) for c in none}), "different ones")
    ids = sorted({"#"+str(named[c]) for c in none if c in named}); print(sum(map(copied, ids)), "of", len(ids), "of these can be copied", *bad)
