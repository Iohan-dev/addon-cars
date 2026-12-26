+++
claim = "The lids are entry points too: TRUNK names the joint boot, HOOD the joint bonnet. They lead to no seat. The Vitello's trunk is entered as at the front, every other examined car's at the rear."
system = "seats"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["SEA-004", "DOO-001"]
affects = ["DOO-003", "DOO-005"]
unknown = ["Does the prompt disappear if the entry point is missing? (study 6)", "Why the Vitello's bonnet, which is at the rear, has SIDE_FRONT like all others"]

[[evidence]]
kind = "command"
run = '''python layout.py vitello phoenix schafter3'''
expect = '''TRUNK +SIDE_FRONT to seats \[\] door boot[\s\S]*HOOD +SIDE_FRONT to seats \[\] door bonnet handle bonnet_lock[\s\S]*TRUNK +SIDE_REAR[\s\S]*TRUNK +SIDE_REAR'''
+++

Whether a car can open its front lid is thus a property of the layout, the joints and the lid itself together, not of the model alone.
