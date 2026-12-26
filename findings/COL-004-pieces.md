+++
claim = "Many collision meshes also carry a tree of cuts: each cut stores both halves with their triangles and the vertices the cut added."
system = "collision"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["COL-002"]
affects = ["DAM-007"]
unknown = ["Purpose of the pieces"]

[[evidence]]
kind = "command"
run = 'python anatomy.py cuts'
expect = '(?s)vitello: 19 meshes with pieces, 89 cuts.*emerus: 14 meshes with pieces, 86 cuts'

[[evidence]]
kind = "command"
run = 'python anatomy.py cuts --types'
expect = '''mule: 19 meshes with pieces, 86 cuts'''

[[evidence]]
kind = "game"
experiment = "E054-leftover-records.md"
runs = 2
seen = "gd12, gd13: a copy whose 19 meshes no longer point to their pieces drives, dents and loses parts, and nothing falls through the ground"
+++
A car without them behaves the same in four crashes at 25 m/s, so a new car can leave them out.
