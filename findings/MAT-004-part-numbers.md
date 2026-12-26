+++
claim = "Part numbers mean the same on every vehicle: 0 is the body, 1 and 5 the lids, 59 to 62 doors and wings, 11 and 12 chrome trim, 23 aluminium, 30 rubber trim, 31 steel, 40 and above the cabin. 54 of 256 rows are equal in all eleven vehicles; painted parts and cabin differ."
system = "materials"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["MAT-002"]
affects = []
unknown = ["Whether the game treats a number specially apart from its row (E020: doors and bonnet)"]

[[evidence]]
kind = "command"
run = 'python surfaces.py'
expect = '''(?s)\n11 chrome.*all the same\n.*\n23 aluminium1.*all the same\n.*\n31 steel1.*all the same'''
+++
**For producers:** give faces the donor's number for the same kind of surface instead of inventing materials. The motorcycle uses many numbers above 59 for other things, so take numbers from a donor of the same type.
The painted rows hold different materials from car to car (`red`, `dark silver`, `graphite black`), and the Vitello's doors even hold the plain black default, yet are drawn in the car's paint. So the paint of those parts does not come from the row alone; E020 tests this.
