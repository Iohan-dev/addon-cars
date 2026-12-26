+++
claim = "The left wheel joint of an axle is the reference for that axle: without wheel_lf or wheel_lr the game draws no tyre and rim there, and turns the rim of the right wheel on the same axle inside out."
system = "wheels"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["SKE-009", "WHE-001"]
affects = ["WHE-003"]
unknown = []

[[evidence]]
kind = "game"
experiment = "E008-hidden-joints.md"
runs = 2
seen = "sj22, sj23, sj24; sj25, sj26: driven, the car hangs at that corner, circles wide to the left (17 m against 11.3) and tight to the right (7 to 9 m)"

[[evidence]]
kind = "game"
experiment = "E052-six-small-questions.md"
runs = 2
seen = "mx11, mx12: the same at the rear without wheel_lr: no tyre and rim at the left, the right rear rim inside out, front wheels untouched"
+++
The brake of the left front wheel is still drawn: it hangs on another joint. The rim turned inside out is also what happens without a wheel table (WHE-001). So the side of a wheel is worked out, not stored in the rim's mesh.
