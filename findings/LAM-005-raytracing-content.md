+++
claim = "A ray-tracing file holds one structure for each model of the matching model file, in the same order, and nothing else."
system = "lamps"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["MES-002"]
affects = ["LAM-003"]
unknown = ["How PengVIn uses the structures", "Rest of the tag"]

[[evidence]]
kind = "command"
run = 'python anatomy.py rt'
expect = '(?s)\A(?:[^\n]*pure rotations: True[^\n]*level and model numbers fit: True[^\n]*only zeros after: True[^\n]*\n){21}\Z'

[[evidence]]
kind = "command"
run = 'python anatomy.py rt --types'
expect = '''(?s)\A(?:[^\n]*level and model numbers fit: True[^\n]*\n){18}\Z'''
+++
Header: count, a rotation per model, size and a tag with level and model number. The structures are built for the console's graphics chip and are not taken apart here. They hold the donor's shape, so a car with a new body needs new ones for correct shadows and reflections.
