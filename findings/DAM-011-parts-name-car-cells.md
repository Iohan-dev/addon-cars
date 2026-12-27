+++
claim = "The corners of a workshop part name cells of the car's damage cage, not of the small cage in the part's own file."
system = "damage"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "BMW i8"]
scope = "workshop parts with a damage cage"
depends_on = ["DAM-001", "DAM-003"]
affects = ["WOR-005"]
unknown = []

[[evidence]]
kind = "command"
run = 'python addparts.py --cells vitello vitello_splitter_histr_04 vitello_diffuser_01 vitello_spoiler_01'
expect = '(?s)splitter_histr_04 bumper_f: cells 57 to 59 of 57 to 59.*diffuser_01 bumper_r: cells 60 to 62 of 60 to 62.*spoiler_01 chassis: cells 1 to 5 of 0 to 29'
+++
The part's own cage counts its cells from 0. The chassis is the first body of every car's cage, so for parts on the chassis both numberings agree and the mistake doesn't show.

**For producers:** `tools/addparts.py` writes the car's numbers and stops if the corners of a part don't lie where their records say in the car's cage.
