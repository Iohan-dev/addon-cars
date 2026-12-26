+++
claim = "All seven cars use the same ten shader programs, 22 to 26 materials each. One of them, 4aa38282, serves most of the body and cabin."
system = "materials"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = []
affects = ["MAT-002"]
unknown = []

[[evidence]]
kind = "command"
run = 'python car.py shaders'
expect = '''(?s)vitello 24 \{'4aa38282': 8.*emerus 26 \{'4aa38282': 8'''
+++
