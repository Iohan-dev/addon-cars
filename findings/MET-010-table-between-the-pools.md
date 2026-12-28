+++
claim = "The header of the vehicle table names one more table (+0x28) that is in no pool. It can lie between two pools, and the compiler's entries in it point to 128 bytes just before it. Whoever makes a pool longer must leave both alone, or the game stops while loading."
system = "metadata"
level = "verified"
build = "1.0.2.1"
vehicles = ["BMW i8", "Furai on vitello"]
scope = "startup sets with rows added after the compiler"
depends_on = ["MET-002"]
affects = ["WOR-005"]
unknown = ["What the table is for"]

[[evidence]]
kind = "game"
experiment = "E085-parts-and-livery-of-the-furai.md"
runs = 11
seen = "eight runs with the table or the bytes before it overwritten stop before the menu, at +0x4da6315 or +0xc110f0; fcd2 with the untouched table and fp5, fp6 with both kept run"
+++
Seen only with two cars in one set: with one car the table lies behind the last pool, where nothing grew into it.

**For producers:** `tools/addparts.py` leaves the space alone, and `tools/checkcar.py` fails a set in which a pool was written over it.
