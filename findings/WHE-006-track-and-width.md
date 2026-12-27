+++
claim = "Track and tyre width of a car can be changed by the game's own shared parts in its look: spacing from -4 to +10 cm per wheel in one slot for both axles and one for each, width likewise from -18 cm. The steps of the slots add up, so 8 cm inwards are possible."
system = "wheels"
level = "verified"
build = "1.0.2.1"
vehicles = ["BMW i8 on vitello"]
scope = "any vehicle"
depends_on = ["WOR-004", "WHE-001"]
affects = []
unknown = ["Whether driving changes with the drawn track", "What the workshop does with these slots when the player changes the wheels"]

[[evidence]]
kind = "game"
experiment = "E079-narrower-track.md"
runs = 2
seen = "tw1, tw2: wheels 8 to 12 cm outside the body before, flush with it after the five parts"

[[evidence]]
kind = "command"
run = 'python addparts.py --wheels -0.08 -0.08 -0.04 -0.09'
expect = 'ada63d72 72d4838b addf454e 1b001d9b 08898352'
+++
**Why it is needed:** the body is scaled to the donor's wheelbase, but the hubs keep the donor's distance from the middle and its tyres their width. A road car on a wide sports car's donor then stands on wheels outside its body.

**For producers:** `[wheels]` in `map.toml` or `car.toml` with `spacing_front`, `spacing_rear`, `width_front`, `width_rear` in metres. Hub places and tyre widths of the donor: `donors.py`, `meta.py --catalog`.
