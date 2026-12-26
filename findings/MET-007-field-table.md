+++
claim = "Of the 157 values in a type record, 32 are never set on any of the 327 vehicles, and 98 are alike in all seven examined cars. 59 tell the cars apart."
system = "metadata"
level = "consistent"
build = "1.0.2.1"
vehicles = ["all 327 stock vehicles"]
scope = "any vehicle"
depends_on = ["MET-001", "MET-003"]
affects = ["HAN-002"]
unknown = ["Names of about four fifths of the handling values", "Which of the values the game still reads (23 handling values tried one by one in E010, E046 and E063; 9 of them without a clear effect)"]

[[evidence]]
kind = "command"
run = '''python fieldtable.py'''
expect = '''type record: 157 fields, 32 never set, 98 alike in the seven cars, 59 differ'''
+++

`tables/fields.tsv` lists every value of the records that describe a vehicle: type, spec, recipe, preset, part, seats, entry points and all handling parts.
For each it gives the default, how many vehicles set it, and its smallest and largest stock value. A value of a new vehicle outside that range is suspicious; a value no stock vehicle sets can be left alone.
