+++
claim = "Each mesh vertex stores the same kind of record. If it does not match the vertex, the visible body does not follow the bent cage."
system = "damage"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "mule"]
scope = "any vehicle"
depends_on = ["DAM-001"]
affects = []
unknown = []

[[evidence]]
kind = "record"
source = "fault notes 4: records 26-51 cm off, nose moved 3.9 cm instead of 13 in the simulated dent; seen in game after the repair"

[[evidence]]
kind = "command"
run = 'python fit.py all'
expect = '''vertices within 1 cm of their cell.s place'''
+++
In the stock files 97.5 to 100 % of the vertices with a cell lie within 1 cm of the place their cell gives; most of them within 1 mm. The rest are parts whose mesh is bent or folded a little outside its cage. A vertex without a cell holds `0x8000 | joint` and follows its joint only. All detail files use the cage of the base file.

**For producers:** Vehicle Forge's patch `exact-damage-records` computes the cells. `tools/fit.py --file BASE.zft` checks a built car, `checkcar.py` warns below 97 %.
