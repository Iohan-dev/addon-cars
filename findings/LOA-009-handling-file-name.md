+++
claim = "Vehicle Forge renames the key inside a copied handling file but leaves the donor's 64-bit name in it."
system = "loading"
level = "consistent"
build = "1.0.2.1"
vehicles = ["phoenix", "deviant", "schafter3", "italirsx"]
scope = "any vehicle"
depends_on = ["LOA-004"]
affects = ["LOA-005"]
unknown = []

[[evidence]]
kind = "command"
run = 'python upstreamname.py'
expect = '''(?s)(\w+: donor's name at 16328, own name at -1\s*){4}'''
+++

The file is a small resource: a holder (structure `b027d799`: `name`, then the map `HandlingEntries`) and per-axle geometry as
double-precision numbers. The game lists loaded files by `name`. The matching `_vehicleinfostr` file does get the add-on's own name.
Fixed in our clone by `own-handling-name.patch`: byte 16312 of the unpacked file, the same place in all five donors.
Worth offering to Vehicle Forge.
