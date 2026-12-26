+++
claim = "The rims and tyres one sees are parts named by the look, drawn on the wheel joints; they are not in the car's model. A look that names no rims shows tyres with a small hole, one that names neither shows bare brakes. Wheels a car brings in its mesh are drawn as well as those."
system = "wheels"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["WHE-001", "WOR-004"]
affects = ["WHE-003"]
unknown = []

[[evidence]]
kind = "game"
experiment = "E026-own-rims.md"
runs = 5
seen = "ri11, ri31, ri32, ri41, ri42: copies without the rim part, and without rim and tyre part, beside a complete copy"

[[evidence]]
kind = "record"
source = "project log, 22 Dec: own and donor's wheels drawn on top of each other"
+++
The tyre takes its inner radius from the rim part: without one it closes in to a small hole at the same outer size. The brakes belong to the model and stay.

**For producers:** choose rims and tyres of the game by naming their parts in the look (WOR-004).
