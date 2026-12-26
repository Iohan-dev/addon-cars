+++
claim = "The limit stored in the joint of a door or lid is the angle to which it opens, less about half a degree. Doors and lids are independent of each other."
system = "doors"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "any vehicle"
depends_on = ["DOO-001", "DOO-002"]
affects = ["DOO-003"]
unknown = []

[[evidence]]
kind = "game"
experiment = "E015-lid-and-door-limits.md"
runs = 2
seen = "do11, do12: limits x1.5 give 107.5 and 74.5 degrees, x0.5 give 36 and 24 degrees; the untouched ones stay at 72 and 49"
+++
The limit must be the same in all three model files. **For producers:** choose the angle by the new body: a door that would strike the wing gets a smaller limit. The person still gets out through a door that opens 36 degrees.
