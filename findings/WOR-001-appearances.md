+++
claim = "A vehicle has one family with presets (3 to 77) and looks (3 to 58). The Vitello has 11 and 20; one look is the plain car, the others are named specials with extra parts. An add-on can have more than one look too: any look that names its family is its own."
system = "workshop"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = []
affects = ["WOR-002"]
unknown = ["Whether a look can be chosen at the spawn or is used in traffic"]

[[evidence]]
kind = "game"
experiment = "E023-workshop-calls.md"
runs = 2
seen = "wk11, wk12: two whole looks appear on the stock Vitello; the copy keeps its default look"

[[evidence]]
kind = "game"
experiment = "E017-looks-and-parts.md"
runs = 2
seen = "wo11, wo12: a copy whose look has the part list of another look wears that look: spoiler, or the whole race kit"

[[evidence]]
kind = "game"
experiment = "E039-own-looks.md"
runs = 2
seen = "lk21, lk22: a copy with two looks changes between them by the game's call, body and spoiler as listed; lk11, lk12: with a list that names the stock car's body it loses its body for good"

[[evidence]]
kind = "record"
source = "donor notes, appearance and name"

[[evidence]]
kind = "command"
run = 'python facts.py vitello'
expect = 'families 1 children 11 appearances 20'

[[evidence]]
kind = "command"
run = 'python facts.py mule'
expect = 'families 1 children 77 appearances 54'
+++

A look ties itself to a car by the family's name in its field `Spec`; the family has no list of its looks. The looks of the donor name the donor's family, so a copy doesn't take them (E023).

**For producers:** a look must list the car's own body (slot `Chassis`). A look takes off every part it doesn't list, and a body that is gone doesn't come back. `tools/ownlook.py` makes a second look out of the look of a spare copy.
