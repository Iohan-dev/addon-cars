+++
claim = "Every mesh section lists the joints its vertices may use: exactly those they name, and joint 0. A vertex on a joint that is missing from the list is not drawn."
system = "skeleton"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["SKE-001", "MES-001"]
affects = ["WHE-003", "LAM-002"]
unknown = []

[[evidence]]
kind = "command"
run = 'python jointlists.py all'
expect = '''865 sections: 865 list exactly the joints their vertices name \(and joint 0\), 0 list more, 0 lack one'''

[[evidence]]
kind = "game"
experiment = "E026-own-rims.md"
runs = 1
seen = "ri21: a mirror moved to a joint outside the list is gone on all three cars"

[[evidence]]
kind = "game"
experiment = "E051-tyre-disc-and-joints.md"
runs = 2
seen = "tyb1, tyb2: joint 0 off every list whose vertices don't name it: nothing missing"

[[evidence]]
kind = "record"
source = "damage-lattice notes: mesh on joint 258 was only drawn once the list named the whole skeleton"
+++
The list belongs to the model (`+0x28`, count at `+0x36`): 144 bytes per section, one bit per joint, so 1,152 joints at most. The size also explains the old observation that joints above 255 were "not drawn": the compiler's lists ended there.

Joint numbers of the vertices (channel 20) have four forms: one byte; one number of 2 bytes, in cars with more than 256 joints; with weights in channel 16, four bytes (small skeletons), four numbers of 2 bytes, or eight.

Joint 0 need not be listed when no vertex names it (E051); the stock files list it all the same.

**For producers:** whoever moves mesh to another joint must add that joint to the section's list. `tools/checkcar.py` tests it.
