+++
claim = "The game sets the local place of the seat_base_*_mover and window_*_mover joints itself, with the donor's numbers. On a new body these joints must keep those numbers, and the offset must sit on the joints below them."
system = "skeleton"
level = "inferred"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["SKE-001"]
affects = ["SEA-001"]
unknown = []

[[evidence]]
kind = "record"
source = "damage-lattice notes, fix"

[[evidence]]
kind = "game"
experiment = "E058-furai-fixes.md"
runs = 2
seen = "fx1a, fx1b: window movers keep the donor's local numbers below the moved door and the window joint takes the rest: window_lf stands at the same place in both runs, door shut and open; fx0, offset put on the mover: a pane hung above the roof"
+++
