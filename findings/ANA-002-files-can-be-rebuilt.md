+++
claim = "A model file can be taken apart and its records put in another order with new pointers, as long as none crosses the seam. The game accepts such a file, and it can be put back to the identical bytes."
system = "anatomy"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["ANA-001", "ANA-003", "ANA-004"]
affects = []
unknown = []

[[evidence]]
kind = "command"
run = 'python bytemap.py --rebuild --all'
expect = '(?s)\A(?:[^\n]*shuffled file reads the same: True; put back: byte-identical\n){21}\Z'

[[evidence]]
kind = "game"
experiment = "E006-seam.md"
runs = 2

[[evidence]]
kind = "record"
source = "TYP-001: the same commands with --types on six other vehicles"
+++
Two Vitello copies with all three files shuffled look, open their lids, drive, crash and unload like the control. So the order of the records means nothing to the game, and the byte map knows every pointer the game follows in these tests. Not covered: views from far away, the workshop and saving. The three rules found on the way are in experiment E002.
