+++
claim = "Each car has one type record of 1,152 bytes with 141 fields, which names its layout, handling, sounds, effects, cameras, tags, distances and limits."
system = "metadata"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "any vehicle"
depends_on = ["MET-002"]
affects = ["SEA-004", "HAN-001", "SOU-001", "TRA-001"]
unknown = ["Effect in game of fields that no study has changed yet"]

[[evidence]]
kind = "command"
run = '''python meta.py vitello phoenix deviant schafter3 italirsx thrax emerus'''
expect = '''256 2f19c989 layout +d9d664fe . f55e6dcf . f55e6dcf . 5633cf1b . 8b20ea40 . 8b20ea40 . 8b20ea40'''
+++

`tools/meta.py CAR...` prints them side by side. Wheel size (`wheelScale`) is stored here, equal for front and rear in all seven cars.
`frequency` is 30 for Phoenix, Thrax and Emerus, 80 for Schafter3 and 100 for the others; `maxNum` is 999 for all.

**No visible effect** when changed one at a time on a copy placed by script (E009, two runs each): `wheelScale`, `dirtLevelMin`/`Max`, `lodDistances[0]`, `wheelType`, `vfxInfoName`, `22220dd5`, batch-LOD name (looked at from up to 22 m only). `instrumentType` could not be judged. They may matter for cars the game places itself, in a workshop or from far away.
