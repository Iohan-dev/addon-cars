+++
claim = "Of the damage records in the base file only the soft bodies are needed to spawn: with their count at zero the game crashes. Windows break only with the table of breakable windows. The tearing records and 'damage of a car' are not needed for dents, loose parts or broken glass."
system = "damage"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["DAM-006", "DAM-007"]
affects = []
unknown = ["What the record 'damage of a car' does", "What the tearing records add to the look of a crash", "Whether soft parts come off more easily without the tearing records: 27 against 12 in 18 crashes each, not predicted (E037)", "The crash without soft bodies was seen once only"]

[[evidence]]
kind = "game"
experiment = "E021-damage-records.md"
runs = 2
seen = "dm12, dm13: without tearing records bumper, wings and doors come off (13 and 15 parts off after opening all, others 12 to 14); dm11 to dm13, gl11: without the window table all panes stay whole at body health 0.69 to 0.85, others lose the windscreen; without 'damage of a car' dents, lost parts and broken glass as usual; dm11, once: crash at +0x47e4478 without soft bodies"

[[evidence]]
kind = "game"
experiment = "E037-loose-parts.md"
runs = 2
seen = "pb11, pb12: without 'damage of a car' or without tearing records the body bends as much as the stock car's (medians of nine crashes inside the stock car's middle half in both runs)"

[[evidence]]
kind = "record"
source = "the public Opel Corsa B add-on v1.0 works with three damage records switched off"
+++
**For producers:** keep the donor's soft bodies and fit them to the new body; do not set them to zero to be safe.
