+++
claim = "The game finds joints through a hash table in the skeleton: slot = name hash modulo table size, else the next free slot. A joint that this search does not reach hangs the game while the car loads."
system = "skeleton"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["ANA-001", "SKE-001"]
affects = ["SKE-002", "SKE-003", "SKE-006"]
unknown = ["What the second, small number of each joint in the table is for", "Whether the search tree of the names (SKE-004) must match too"]

[[evidence]]
kind = "command"
run = 'python edits.py --lookup vitello phoenix deviant schafter3 italirsx thrax emerus sanchez mule'
expect = '^([^\n]*filled anew the same: True\n){27}'

[[evidence]]
kind = "game"
experiment = "E008-hidden-joints.md"
runs = 4
seen = "runs sk11, sk21, sk31, sj11: renamed joint left in its old slot: hang at +0x2215c35 after the spawn request, three of three; same cars with the table filled again: load"
+++
**For producers:** after renaming, adding or removing a joint, fill the table again in all three model files. Stock files are filled in joint order, but the order among joints that want the same slot does not matter: the Opel Corsa, a public add-on that works, has another order. `checkcar.py` tests only whether each joint can be reached. Free slots hold ffffffff.
