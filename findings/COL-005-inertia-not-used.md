+++
claim = "The inertia numbers, the shape hashes and the numbers for what a part hits, all stored in the collision of the model file, do not change how a car drives or crashes on flat ground."
system = "collision"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["COL-001", "COL-003"]
affects = ["HAN-004"]
unknown = ["What the numbers are for; shots, people and other cars were not tried"]

[[evidence]]
kind = "game"
experiment = "E014-collision-and-mass.md"
runs = 2
seen = "co11, co12: inertia x3, hits = 0, hashes = 0: sprint, circle, braking and crash inside the range of equal cars"
+++
**For producers:** set the mass and the centre of mass in the handling file; the model file needs no change for them.
