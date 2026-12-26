+++
claim = "A car's driving comes from a named handling profile in a separate catalog, found through the changeset."
system = "handling"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix"]
scope = "cars"
depends_on = ["LOA-001"]
affects = ["HAN-002"]
unknown = []

[[evidence]]
kind = "game"
experiment = "E010-handling.md"
runs = 2
seen = "copies that differ from the control in one number of their own profile drive differently (mass, torque, lock, grip)"

[[evidence]]
kind = "game"
experiment = "E007-leave-one-out.md"
runs = 2
seen = "without a profile under its own name the car crashes the game at the spawn request"

[[evidence]]
kind = "record"
source = "project log, stage 6a"
+++
