+++
claim = "Only the base file holds the cage; the _mid and _hi files rely on it."
system = "damage"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["DAM-001", "ANA-003"]
affects = []
unknown = []

[[evidence]]
kind = "command"
run = 'python bytemap.py --all --root'
expect = '''\A(?:[^\n]*0xa0 damage cage: head[^\n]*\n(?:(?![^\n]*damage cage)[^\n]*(?:\n|\Z)){2}){7}\Z'''

[[evidence]]
kind = "record"
source = "damage-lattice notes"
+++
