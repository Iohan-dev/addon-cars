+++
claim = "Channel 31 of a bumper part's corners is a place on a tear map: a straight projection of the bumper that tells the game where the mesh parts when it breaks in two. It parts at the borders of the cage's three cells. Triangles that reach across a border and aren't hidden by the map are drawn out into long strips."
system = "damage"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "BMW i8"]
scope = "workshop parts on a bumper"
depends_on = ["DAM-007", "DAM-011"]
affects = ["WOR-005"]
unknown = ["What channel 30 is for", "Whether an add-on's own bumper needs the map too: ours have their front on the chassis", "Why a splitter of our own still tears into thin strips although map, cells and borders are right"]

[[evidence]]
kind = "command"
run = 'python addparts.py --cells vitello vitello_splitter_histr_04'
expect = '(?s)tear map: 100 % of the corners on one straight projection'

[[evidence]]
kind = "game"
experiment = "E082-parts-on-a-bumper-in-a-crash.md"
runs = 9
seen = "the stock splitter comes off whole or in two halves; the stock splitter with only channels 30 and 31 set to 0 is torn into strips on both cars; with other channels changed it isn't."
+++
**For producers:** `tools/addparts.py` carries both channels over from the stock part named in `like`, cuts the shape at the borders and refuses triangles that hang on two cells. That isn't enough yet: a front splitter still tears into thin strips in most hard crashes that knock it off (E082). Take a `like` from the same bumper and of about the same reach.
