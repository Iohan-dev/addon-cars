+++
claim = "Damage bends a cage of cells. Each joint that has a cell stores its place as cell and three fractions, and this repeats its place in the skeleton within 0.03 mm."
system = "damage"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["SKE-001"]
affects = ["DAM-002"]
unknown = []

[[evidence]]
kind = "command"
run = 'python car.py cage'
expect = '(?s)vitello: 184 of 329.*emerus: 174 of 300 joints have a cell, largest miss 0\.0[012]\d mm'
+++
Checked on two cars before, now on seven. A joint that is moved without a new cell jumps back to the donor's place in the first hard hit.
