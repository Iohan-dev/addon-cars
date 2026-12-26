+++
claim = "The game program contains a description of every metadata structure: size, and each field's offset, type, default value, value list, linked structure and the base structure it extends."
system = "metadata"
level = "consistent"
build = "1.0.2.1"
vehicles = ["all 327 stock vehicles"]
scope = "any vehicle"
depends_on = []
affects = ["MET-002", "HAN-002"]
unknown = ["Names of about four fifths of all fields (most vehicle fields are named)", "Links of about one structure field in a hundred", "The base of about one structure in forty"]

[[evidence]]
kind = "command"
run = '''python schema.py --count'''
expect = '''16944 structures, 93109 fields, 2568 enumerations'''

[[evidence]]
kind = "command"
run = '''python schema.py 0xe59aa857'''
expect = '''CVehicleTypeData size 1152[\s\S]*172 ec41bd9c handlingId[\s\S]*392 933301be wheelScale +float'''
+++

One fixed record per structure lies in the data section; `tools/schema.py` reads it without running anything. Fields are stored as name
hashes. OpenRage's public lists name some; most vehicle fields still use the names known from GTA V's `vehicles.meta`,
`carvariations`, `carcols` and `handling.meta`, and match in type and purpose (`tables/names.txt`).
Two structures of the same meaning can exist: `CVehicleTypeData` is what this build uses, `8250cb03` has the old GTA V layout.
