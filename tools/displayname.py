"""Which stock vehicles carry a display name in their spec record; it wins over the name in the vehicle type. Read-only.
  displayname.py"""
import mmh3

import car as cars
from items import fields, of
from meta import Body, cars as named, startup

b = Body(startup(), named()); k = of("CVehicleSpecData"); f = fields(k)
for c in [*cars.CARS, *cars.TYPES]:
    rows = {b.name(b.u("I", o+f["gameName"])[0]) for o in b.rows(k) if b.u("Q", o+f["vehicleType"])[0] == mmh3.hash64(c.encode(), signed=False)[0]}
    print(f"{c}: {', '.join('empty' if r == '00000000' else r for r in sorted(rows)) or 'no spec record'}")
