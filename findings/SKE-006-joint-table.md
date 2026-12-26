+++
claim = "Of the 176 joints all seven cars share, 32 are parts of their own, 15 have a body in the damage cage and 62 are used by none of the model file records examined."
system = "skeleton"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["SKE-001"]
affects = []
unknown = ["Whether any of the 62 matters in a crash"]

[[evidence]]
kind = "command"
run = 'python jointtable.py'
expect = '572 names; 176 in every car, of which 32 are a part of their own, 15 have a body in the cage, 26 may be shifted and 61 used by no record'
+++
The table with every joint is `tables/joints.tsv`. The 62 are places the game looks up by name: handles, engine, exhaust, neon, slipstream, attachment points of tuning parts. On the Vitello 253 of 329 joints can be hidden at once without a visible loss outside a crash (E057); hiding only the targets of the suspension arms makes the wheels lean. The wheels are drawn only in the base file; in the other two files they come from the component catalog (WHE-001).
