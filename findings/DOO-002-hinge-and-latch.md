+++
claim = "A lid turns about its joint, and its latch joint lies at the opposite end. The player stands at the latch end."
system = "doors"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "mule"]
scope = "any vehicle"
depends_on = ["DOO-001"]
affects = []
unknown = []

[[evidence]]
kind = "record"
source = "fault notes 2"

[[evidence]]
kind = "command"
run = 'python fit.py all'
expect = '''17 of 17 latches opposite the hinge'''
+++
That the player stands at the latch end was seen on the Vitello and the Furai only.

On 17 of 17 lids (11 vehicles) the hinge lies at one end of the lid's mesh and the latch at the other. Vehicles without a latch joint or lid mesh are left out.
