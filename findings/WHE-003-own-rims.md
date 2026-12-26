+++
claim = "Mesh hung on a wheel joint turns with the wheel on nearly all spawns and stood still on 3 of 162, with the same file; on 7 more it began to turn some seconds late. So rims of our own can't be relied on."
system = "wheels"
level = "inferred"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["WHE-002", "SKE-002"]
affects = []
unknown = ["Why the drawn turning sometimes never starts; a late start of about 100 updates is normal, on stock cars too", "Whether the left and right wheels of a car always fail together"]

[[evidence]]
kind = "game"
experiment = "E026-own-rims.md"
runs = 1
seen = "ri31: the mirror on wheel_lf of the third car stands still while its wheels roll; the same file turns in ri32"

[[evidence]]
kind = "game"
experiment = "E041-standing-wheel.md"
runs = 4
seen = "ws21 to ws24: the wheel joint turned on all 24 spawns, and on the 12 with pictures the mirror moves; the title skipped no update of a wheel joint, there or on 1,014 cars in traffic"

[[evidence]]
kind = "game"
experiment = "E041-standing-wheel.md"
runs = 7
seen = "ws31 to ws35, zi1, zi2: of 119 spawns 2 stood in all pictures and 7 in the first ones; the logged joint stays at 0 for about 100 updates after a spawn while the wheel already turns, on the copies and on the stock zion2"

[[evidence]]
kind = "record"
source = "donor notes, wheel table; the user saw rims of our own turn on one side only"

[[evidence]]
kind = "record"
source = "PROJECT-OASIS 58745e3 (zzXTion, read as a reference, its code is not used): its author reports turning rims made the same way"

[[evidence]]
kind = "record"
source = "Vice City Studio 500a389 (DVS-code), its notes: the stock zion2 came without a front wheel on 2 of 16 spawns; not repeated by us in 20 spawns (right side seen), and another fault than ours, but decided at the spawn as well"
+++
The look is not the cause: with, without rims and without rims and tyres the mirror turned (E026).

**For producers:** use the game's rims and tyres. If a car must bring its own: hang them on `wheel_*`, list the joint in the mesh section (SKE-002), leave out the rim and the tyre part of the look, and accept that they may stand still now and then.
