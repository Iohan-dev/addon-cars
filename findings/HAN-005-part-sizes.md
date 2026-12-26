+++
claim = "Every part of a driving profile belongs to one vehicle and the parts of a kind lie back to back. The size of a part is therefore the length of its pool divided by the number of its owners, for all 60 kinds. With that, the profile of each of the 309 stock vehicles that has one can be copied under a new name."
system = "handling"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["HAN-002"]
affects = ["TYP-004"]
unknown = []

[[evidence]]
kind = "command"
run = 'python usable.py'
expect = '(?s)60 kinds of part with a known size; 309 of 327 vehicles can be copied; 0 can.t.*18 of 18 are in the catalog, 15 different ones.*15 of 15 of these can be copied'

[[evidence]]
kind = "game"
experiment = "E031-dials.md"
runs = 1
seen = "in15: a copy of the Thrax, whose ActiveAero part had stopped the build before, spawns, takes the player and drives like the stock car"
+++
Before this the compiler knew the sizes of eleven kinds, measured one by one, and refused 112 vehicles, among them the Banshee, Buffalo, Dubsta, Furia, Neon, Raiden, Tempesta and Thrax. The derived sizes repeat all eleven. Some parts point to further pools (axles, tyres); the axles are copied, any number of them, the tyres stay shared with the stock car unless a value is changed.

The 18 types without a profile of their own name aren't without one: `handlingId` of the type record names the profile, and all 18 are in the catalog (15 different ones: `airmule` and `metromule` share one, the two baggage trailers another, the grain and tank wagons a third). `usable.py` prints them and copies each of the 15 by its hash without an error, so the profile of every one of the 327 types can be copied (offline; none of these 15 was driven). `blazer4` and `train` have a profile of their own name and still name another one, so read `handlingId` and don't go by the name.
