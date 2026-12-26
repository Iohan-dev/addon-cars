+++
claim = "The skeleton holds a compressed search tree of the joint names, followed by the joints in the order of that tree."
system = "skeleton"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["ANA-001"]
affects = []
unknown = ["Who searches by name instead of by hash", "Exact fields of a tree node"]

[[evidence]]
kind = "command"
run = 'python anatomy.py names'
expect = 'vitello: 329 joints, tree of 5410 bytes, 329 different joints after it, 329 names end'

[[evidence]]
kind = "command"
run = 'python anatomy.py names --types'
expect = '''mule: 255 joints, tree of 3949 bytes, 255 different joints after it, 255 names end in its text'''
+++
Skeleton `+0x48`: joint count, size of the tree, tree nodes, then one index per joint. A file with added, removed or renamed joints needs a new tree; whether the game notices a stale one is not tested.
