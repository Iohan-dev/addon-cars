+++
claim = "Everything Vehicle Forge must know about a donor can be found in the game's archives by the model name alone, so any stock vehicle can serve as donor."
system = "types"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["TYP-001", "MET-006", "HAN-005", "MAT-005"]
affects = []
unknown = []

[[evidence]]
kind = "game"
experiment = "E013-other-types.md"
runs = 2
seen = "copies of all six types spawn, take the player, drive, open and let the player out and in; driver within 3 mm of the stock car's; second runs within 2 mm of the first. The black square on some sides was a missing texture (MAT-005)"

[[evidence]]
kind = "command"
run = 'python donorfacts.py /tmp/donorfacts-check.json vitello'
expect = '(?s)200212496, 2417.*74161754112, 2.*5c38065729fc43e6b9ca82048505a27d038c21be10e639e81f10b87ab84be26e.*49, 672, 22.*2017, 3154551658'
+++
`donorfacts.py` finds the model hashes, vehicle info, handling file, component catalog, counts, year and make. For the Vitello it gives the values that were once found by hand. Vehicle Forge keeps these per donor in its source; the patch `any-donor.patch` lets it read them from a file instead (`VF_DONORS`).

Differences the patch handles: two or six wheels, a corona map of four groups, handling files with a second vehicle, handling parts a car does not have, parts of any kind (HAN-005), builds that use another driving profile.
