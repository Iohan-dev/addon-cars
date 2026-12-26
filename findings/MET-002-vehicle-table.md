+++
claim = "The vehicle table in packs.rpf is 131 blocks; every block of records matches one described structure exactly."
system = "metadata"
level = "consistent"
build = "1.0.2.1"
vehicles = ["all 327 stock vehicles"]
scope = "any vehicle"
depends_on = ["MET-001", "LOA-002"]
affects = ["MET-003", "MET-004"]
unknown = []

[[evidence]]
kind = "command"
run = '''python meta.py --pools'''
expect = '''121 e59aa857 CVehicleTypeData +376704 bytes 327 rows of 1152'''
+++

The block's type number is the structure's name hash; numbers below 0x200 are blocks of plain values. All 90 record blocks divide
evenly by the structure's size.
