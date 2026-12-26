+++
claim = "A moved joint keeps the donor's cell unless it gets a new one, and then jumps back to the donor's place at the first touch, before the health falls."
system = "damage"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["DAM-001"]
affects = ["SEA-001", "DOO-001"]
unknown = []

[[evidence]]
kind = "game"
experiment = "E028-five-predictions.md"
runs = 2
seen = "pm26, pm27: front lid joint 20 cm lower. With the old cell it goes from 0.246 to 0.452 m (pm26) and 0.247 to 0.448 m (pm27), the height of the unchanged car, while the body health still reads 1.000; with a new cell it stays at 0.246 to 0.253 m"

[[evidence]]
kind = "record"
source = "damage-lattice notes: 0.6-0.9 m before, about 3 cm after the fix; hits not identical"
+++
A common fault of ports: the public Opel Corsa has it on three joints (boot 6.4 cm, bonnet_mesh 1.3, bonnet_latch 0.8), our test car had it on one. `checkcar.py` finds it.

A joint can also miss its cell because its hinge lies beside the panel, outside the panel's cage (E033: 25 cm). The cage must be pulled out to it, in the compiler's own copy too, or the vertices' cells no longer fit: `hinge-in-cage.patch`.
