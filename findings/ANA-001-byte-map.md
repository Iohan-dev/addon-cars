+++
claim = "Every byte of the model files belongs to a known record: 21 of 21 files are walked from the root without overlaps and without unexplained bytes."
system = "anatomy"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = []
affects = ["ANA-002"]
unknown = ["Meaning of the records marked layout, mostly soft bodies, collision pieces and distance grids; the last two have no visible effect when missing or wrong (E054)"]

[[evidence]]
kind = "command"
run = 'python bytemap.py --all'
expect = '(?s)\A(?:[^\n]*unknown 0 \(0\.000%\)[^\n]*\n){21}\Z'

[[evidence]]
kind = "record"
source = "TYP-001: the same commands with --types on six other vehicles"

[[evidence]]
kind = "game"
experiment = "E054-leftover-records.md"
runs = 2
seen = "gd12, gd13: all distance grids set to 10 m away: the car still loads, drives and dents"
+++
Seven cars, three files each. *Known* means the fields are understood, *layout* means the structure is known but not all of its meaning: 16 to 21 % of a base file, about 1 % of the larger files. One value in the soft bodies of the Deviant's base file looks like a pointer and is not followed; it is probably a number.

Most layouts were read from OpenRage and Vehicle Forge first and then checked here.
