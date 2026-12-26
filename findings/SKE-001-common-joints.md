+++
claim = "The seven cars have 290 to 355 joints. 176 names occur in all of them, 572 in at least one."
system = "skeleton"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = []
affects = ["DAM-001"]
unknown = ["Whether a car dents without the 253 that can be hidden"]

[[evidence]]
kind = "command"
run = 'python car.py common'
expect = 'in all 7 cars: 176 in any: 572'
+++
