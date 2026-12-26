+++
claim = "The whole car collides with meshes, eight wheel discs and a few boxes. A second list gives single joints their own simple shapes, mostly hulls of eight corners."
system = "collision"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["COL-001"]
affects = []
unknown = ["What the second list is used for (PROJECT-OASIS gives it wheels, doors and seat backs)"]

[[evidence]]
kind = "command"
run = 'python anatomy.py shapes'
expect = 'vitello: whole car \{.mesh.: 39, .disc.: 8, .box.: 1\}; by joint \{.hull.: 229'

[[evidence]]
kind = "game"
experiment = "E052-six-small-questions.md"
runs = 4
seen = "mx11, mx12, nc1, nc2: list left out: same drive, same shot panes and health (0.989), same doors; wall crash within the spread"
+++
The second list is at root `+0x38`, 259 shapes on the Vitello, each with the hash of its joint. A copy without the list drives, takes shots, loses its panes, lets the player out and in and dents as before. **For producers:** the donor's list can stay as it is; a mistake in it wasn't seen to do harm.
