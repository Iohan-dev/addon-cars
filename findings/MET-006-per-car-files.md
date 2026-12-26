+++
claim = "Each car has up to five metadata files: vehicleinfo, vehicleinfostr, handlinginfo, lights and hullinfo. The large vehicle table is the merged content of all vehicleinfo files."
system = "metadata"
level = "consistent"
build = "1.0.2.1"
vehicles = ["all 327 stock vehicles"]
scope = "any vehicle"
depends_on = ["MET-002", "LOA-004"]
affects = ["LOA-001"]
unknown = ["How much a body of another shape floats and splashes wrongly with the donor's hull file; read in the program, not tried in water"]

[[evidence]]
kind = "command"
run = '''python where.py --names vitello/'''
expect = '''vitello/handlinginfo[\s\S]*vitello/hullinfo .*504d1013:712[\s\S]*vitello/lights[\s\S]*vitello/vehicleinfo [\s\S]*CVehiclePresetData:20 CVehicleSpecData:1[\s\S]*vitello/vehicleinfostr'''

[[evidence]]
kind = "code"
rva = ["0x3484f0", "0x53f8a80", "0x852bc0", "0x5200830", "0x54075e0", "0x53f8780"]
says = "two small functions hand out the points and the grid of the hull file, found by its 64-bit name; they have four callers. The largest works with 1000 and 9800, the density of water and its weight per cubic metre in newtons, so it is the lift in water; another goes through a list of emitters above a set speed"
+++

`hullinfo` holds points on the body with their normal and area (712 for the Vitello, from the floor to 0.81 m), and a grid to find them. The program uses them for the lift in water; no use on the road was found. The type record's `metaDeps` lists `vehicleinfostr`, `hullinfo` and `handlinginfo`.
An add-on made with Vehicle Forge gets its own `vehicleinfostr` and `handlinginfo` but keeps the donor's `hullinfo`: a foreign body therefore still has the donor's hull shape.
The part files under `_common` are chosen by the slot of the workshop part (WOR-004).
