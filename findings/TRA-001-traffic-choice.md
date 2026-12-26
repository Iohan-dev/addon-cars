+++
claim = "Cars for the streets are picked by place and time: an area of the map has one of 137 schedules, a schedule weighs classes of vehicles for 12 times of day, a class names groups, and a group lists models with a chance each. Only 69 of the 553 street groups are in a schedule, and none of the Vitello's 8 is."
system = "traffic"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "any vehicle"
depends_on = ["MET-004", "MET-008"]
affects = ["TRA-004"]
unknown = ["Which driver goes with it (DriverGroup is empty for the Vitello)", "What uses the 484 street groups that no schedule names"]

[[evidence]]
kind = "command"
run = '''python traffic.py vitello emerus deviant'''
expect = '''population: 553 groups[\s\S]*vitello population: 8 groups custom: 22 groups scenario: 3 groups[\s\S]*emerus custom: 7 groups'''

[[evidence]]
kind = "command"
run = '''python schedule.py'''
expect = '''137 schedules, 23 classes, 79 groups named; not among our groups: 0; in files \{'population': 69, 'custom': 10\}'''

[[evidence]]
kind = "command"
run = '''python schedule.py vitello'''
expect = '''vitello: in 8 street groups, 0 of them in a schedule'''
+++

The groups are `CAmbientVehicleModelSet` records in `data/ai/vehiclemodelsets_*` of `data.rpf`. Each also holds the largest size of its cars, tags, and names for the groups of drivers and passengers.
Besides the groups, the map itself names cars at fixed places: the Vitello at 157 (MET-008, `tools/placements.py`).
232 of 312 named vehicle types are in at least one street group.
The schedules are in `levels/americas/popcycle` of `levels.rpf`. Which area of the map has which schedule was not read by us; it comes from Zia-ullah-khan's spawn maps in NotHGM/gta6-hash-database, as do the names of classes and schedules. Emerus and Deviant are in no street group.
