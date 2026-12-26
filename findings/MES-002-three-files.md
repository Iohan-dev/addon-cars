+++
claim = "Each car has four detail levels in three files: _hi up to 15 m, _mid with two levels that change at 30 m, and the base file, a rough car of about 3,000 triangles, from about 60 m on. The type record holds the same distances."
system = "models"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["ANA-001"]
affects = ["LAM-003"]
unknown = ["That the game switches files at these distances is not tested", "Meaning of the last three numbers (120, 500 and 350 m)"]

[[evidence]]
kind = "command"
run = 'python anatomy.py models'
expect = '(?s)vitello: distances \[9998.0.*vitello_mid: distances \[30\.0.*vitello_hi: distances \[15\.0.*emerus_hi: distances \[15\.0'

[[evidence]]
kind = "command"
run = 'python meta.py --all vitello phoenix schafter3'
expect = 'lodDistances +\[15.0, 30.0, 60.0, 120.0, 500.0, 350.0\] \| \[15.0, 30.0, 55.0, 110.0, 500.0, 350.0\] \| \[15.0, 30.0, 70.0, 140.0, 500.0, 350.0\]'

[[evidence]]
kind = "command"
run = 'python anatomy.py models --types'
expect = '''mule_hi: distances \[15\.0'''
+++
The model files say 15 and 30 m in all seven cars, and so does `lodDistances` in every type record; its third number, 50 to 70 m, differs per car. 85 of 327 vehicles have the Vitello's six numbers, large ones have larger (aircraft 50 to 4,000 m). _mid and _hi split each level into three models. The triangle counts are in the output.
