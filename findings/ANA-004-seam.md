+++
claim = "The game loads each section of a model file in two blocks at unrelated addresses: all full 64 KiB units, and the rest. No record may lie across the seam between them."
system = "anatomy"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "any vehicle"
depends_on = ["ANA-001"]
affects = ["ANA-002", "SKE-007"]
unknown = []

[[evidence]]
kind = "command"
run = 'python bytemap.py --all --seam'
expect = '(?s)\A(?:[^\n]*the last one is free: True; block counts \d\+\d follow the sizes: True\n){21}\Z'

[[evidence]]
kind = "game"
experiment = "E006-seam.md"
runs = 2
+++
The seam is the last multiple of 64 KiB inside the section. In 17 of 21 files it is the only such boundary no record crosses; the others are crossed freely, because they lie inside the first block. The page map of the root states the number of blocks of both sections, and the game writes the address of each block into the zeros behind it.

For a producer: either pad each section to a full multiple of 64 KiB, so that there is no second block (Vehicle Forge does this), or lay out the records so that none crosses the seam (the stock files do this). A torn record shows in unlike ways: parts missing or stretched across the screen, or a crash while loading. See experiments E002 and E006.
