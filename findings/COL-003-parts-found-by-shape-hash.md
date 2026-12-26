+++
claim = "Each collision part is found by a hash stored in its shape, not by its place in the list. The hash is the joaat of a name, for nearly all parts the joint's name with `_coll` behind it, so the same part has the same hash in different cars."
system = "collision"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["COL-002"]
affects = []
unknown = ["The name of one hash of the cars, fb2ce61e, listed between cargo_volume and chassis_lowlod (no word of up to six letters after chassis_, cargo_, car_, or before _coll, _col, _volume, _lod gives it); names of 45 of the 170 hashes of the other vehicle types"]

[[evidence]]
kind = "command"
run = 'python anatomy.py children'
expect = '(?s)vitello: 48 of 48 parts found by the hash of their shape.*emerus: 53 of 53.*hashes in all cars: 31 in any: 90'

[[evidence]]
kind = "command"
run = 'python anatomy.py collnames'
expect = "90 hashes: 77 are a joint's name [+] _coll, 12 other names, 1 unknown"

[[evidence]]
kind = "record"
source = "TYP-001: the same commands with --types on six other vehicles"
+++
Table at `+0x90` of the whole-car collision, shape hash at `+0x18`. `joaat("door_dside_f_coll")` = `f1cb3d14` and so on. The 77 names from joints fit at a chance of about one in a million each. The 12 others were found by trying words (`cover_coll` in every car, `chassis_coll_1`, `engine_fan_coll`): they fit the hash and make sense, but no file spells them out. Spelling mistakes are kept: `spolier_coll`, `sillls_l_coll`.

On the six vehicles of other types 117 of 170 hashes are a joint's name with `_coll`, 8 are among the other names, 45 are open (`anatomy.py collnames --types`).

**For producers:** give a new collision part the hash of its joint's name with `_coll`, as the stock cars do. Whether the game minds another hash wasn't tried.
