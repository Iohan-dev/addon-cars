+++
claim = "The prompt opens a lid to a fixed part of its limit: the Vitello's engine cover to 60 %, its nose trunk to all of it. With other limits the angle follows. Copy and stock car agree and repeat within 0.6 degrees."
system = "doors"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["DOO-002", "DOO-006"]
affects = []
unknown = ["Where the 60 % come from"]

[[evidence]]
kind = "game"
experiment = "E004-normal-variation.md"
runs = 3

[[evidence]]
kind = "game"
experiment = "E053-joints-lids-camera.md"
runs = 2
seen = "ld11, ld12: limits of 75, 50 and 25 degrees give 45, 30 and 15 for the cover and 75, 49 and 24 for the nose; the stock car like 50"
+++
**For producers:** if the hood opened by a person strikes something or stays too low, change the limit (DOO-006); the prompt follows.

One run seemed to contradict this: the stock cover reached 48.8 degrees. The log shows why. Until 13.8 s it stood at 30.0 degrees; then an aeroplane taxiing over the apron hit the car and threw the cover up.
