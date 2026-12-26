+++
claim = "The game works out once per skeleton which joint is which and gives the result to every later car with the same three numbers in the skeleton's head (+0x60, +0x64, +0x68). An add-on that keeps its donor's numbers but renames or hides joints breaks the stock donor if it spawns first: its wheels are gone or lie flat."
system = "skeleton"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["SKE-008"]
affects = ["SKE-006", "SKE-009", "WHE-004"]
unknown = ["Which of the three numbers is the key", "How the game computes them", "Whether added joints break other cars the same way"]

[[evidence]]
kind = "game"
experiment = "E057-shared-skeleton.md"
runs = 5
seen = "253 joints hidden and spawned first (jn11, jo1, jo4b): the unchanged copy and the stock Vitello after it have no upright wheels; unchanged copy first (jo3, jo5): all three cars fine"

[[evidence]]
kind = "game"
experiment = "E057-shared-skeleton.md"
runs = 2
seen = "the same car with three numbers of its own (sg1, sg2), spawned first: it, the unchanged copy and the stock Vitello have all wheels and drive"
+++
Moving joints does no harm: the Furai moves 45 joints by up to 0.93 m and keeps the names, and the stock Vitello after it looked normal in two runs.

**For producers:** keep the donor's joint names. If you rename, hide or add a joint, write three numbers of your own at the same place in all three model files (`edits.py CAR u32 "skeleton:.head+0x60" HEX`, and 0x64, 0x68). `checkcar.py` reports a car that still has the donor's.

**For tests:** a car with changed joints shows its own behaviour only as the first of its skeleton in the run, or with its own numbers.
