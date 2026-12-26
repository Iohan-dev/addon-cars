+++
claim = "The model lists, for every detail level, its models, their geometries and one or more turned boxes that enclose each geometry's vertices."
system = "models"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["ANA-001"]
affects = []
unknown = ["Use of the boxes: with all of them 100 m away the car still looks whole, so not for hiding geometry in the main picture", "Meaning of the four numbers"]

[[evidence]]
kind = "command"
run = 'python anatomy.py boxes'
expect = '(?s)\A(?:[^\n]*ranges fit the models: True;[^\n]*at most (?:0\.\d\d|-\S+) mm outside them\n){21}\Z'

[[evidence]]
kind = "record"
source = "TYP-001: the same commands with --types on six other vehicles"

[[evidence]]
kind = "game"
experiment = "E052-six-small-questions.md"
runs = 2
seen = "mx11, mx12: every box 100 m away: nothing missing from outside, from the driver's seat or while circling"
+++
Drawable `+0xb0`. Each geometry also has four numbers that are probably texture density. A changed mesh gets new boxes from the compiler; old ones did no visible harm.
