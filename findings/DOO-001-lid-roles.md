+++
claim = "The joint name bonnet means the lid over the engine and boot the lid over the storage, wherever they sit. On the Vitello the engine cover is at the rear and the storage in the nose."
system = "doors"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "mule"]
scope = "any vehicle"
depends_on = []
affects = ["DOO-002"]
unknown = []

[[evidence]]
kind = "record"
source = "checklist, donor table; prompts seen in game"

[[evidence]]
kind = "command"
run = 'python fit.py all'
expect = '''16 of 17 lids named after what they cover'''
+++
The place of the joint `engine` lies under the lid named `bonnet` and not under the one named `boot`, on 16 of 17 lids of eleven vehicles. The exception is the Mule, a truck whose engine sits under the cab and whose `bonnet` is a flap in the nose. Emerus and the motorcycle have no lids, Thrax and Schafter3 no separate bonnet in their mesh.
