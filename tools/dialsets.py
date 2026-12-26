"""Dial set of the type record, and the first texture of the dial face, for the thirteen vehicles or those given.
  dialsets.py [CAR...]
A name shows where a public word list knows it, otherwise the hash. "-": no dial set, or no dial face (shader 5a693bbe)."""
import struct, sys
import checkcar
import mmh3
import car as C
from checkcar import sections
from locations import DONORS
from schema import joaat, word_lists
from meta import Body, flat, kind_of, startup

known = sorted({x for words in word_lists() for x in words if x.lower().startswith("vit_")})
short = {"%08x" % joaat(x[4:]): x for x in known} | {"%08x" % joaat(x): x for x in known}
long = {mmh3.hash64(x.encode(), signed=False)[0]: x for x in known}
body, kind = Body(startup(), []), kind_of("CVehicleTypeData")
sets = {r.get("modelName"): r.get("instrumentType") for r in (dict(flat(body.record(kind, o))) for o in body.rows(kind))}
print(f"{len({x for x in sets.values() if x})} dial sets, {sum(x in short for x in {x for x in sets.values() if x})} with a known name")
for car in sys.argv[1:] or (*C.CARS, *C.TYPES):
    f, v, d = sections(DONORS/f"{car}_hi.zft"); u = lambda o, t="I": struct.unpack_from("<"+t, v, o)[0]; faces = []
    for i in range(u(f.group+24, "H")):
        s = f.ptr(f.ptr(f.group+16)+8*i)
        if u(s) == 0x5a693bbe:
            h = u(u(f.ptr(f.ptr(s+16))+48, "Q")-0x50000000+8, "Q"); faces.append(long.get(h, "%016x" % h))
    print(car, "set", short.get(sets.get(car), sets.get(car)) or "-", "face", *(faces or "-"))
