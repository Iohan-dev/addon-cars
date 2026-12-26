+++
claim = "Every part that can come loose has two bodies in the damage cage, one for the mounted and one for the second state. Bumpers and wings have one body and tear at their seam instead."
system = "damage"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["DAM-001"]
affects = ["DAM-004"]
unknown = ["When the game switches to the second body"]

[[evidence]]
kind = "command"
run = 'python anatomy.py cage'
expect = '(?s)vitello: 38 bodies, nodes and cells add up: True; 15 are second versions, paired both ways: True; soft bodies \[.chassis., .bumper_f., .bumper_r., .mirror_l., .mirror_r., .wing_lf., .wing_rf.\]; tearing: \[.bumper_f., .bumper_r., .wing_lf., .wing_rf.\].*emerus: 42 bodies'
+++
Checked on all seven cars. Pairs: bonnet, boot, doors, mirrors, engine block, exhaust, seats. That the second body is used once the part is loose is a guess from its flags. Soft bodies are the parts that bend by themselves; the bonnet is one on Phoenix, Deviant and Schafter only.
