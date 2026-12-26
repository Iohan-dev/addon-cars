+++
claim = "Each collision part belongs to a joint. A moved joint must take its shape and its box in the search tree along."
system = "collision"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["SKE-001"]
affects = ["DAM-002"]
unknown = []

[[evidence]]
kind = "record"
source = "damage-lattice notes, fix"

[[evidence]]
kind = "command"
run = 'python fit.py all'
expect = '''738 of 738 parts on their joint'''
+++
The place of a part in the car's collision equals the part's own pose times the bind matrix of its joint, on every part of all thirteen vehicles. A part left behind shows only later: the parked driver sat at the old place, and in a crash everything on that joint jumped (damage-lattice notes).

**For producers:** Vehicle Forge moves the shapes along; `checkcar.py` fails if one is off.
