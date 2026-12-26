+++
claim = "A save keeps one record per owned car, with an ID of its own, the car's family and its list of parts. The program's own calls refuse a family that isn't installed without a crash, but authors of public add-ons report a black screen when an owned add-on is gone."
system = "buying"
level = "consistent"
build = "1.0.2.1"
vehicles = ["public add-ons"]
scope = "any vehicle"
depends_on = ["LOA-008", "BUY-001"]
affects = []
unknown = ["Whether the scripts that load a garage wait for the missing car for ever, the likely reason for the black screen; it needs an add-on registered by hand on a scratch save", "How to take an owned car out of a save"]

[[evidence]]
kind = "game"
experiment = "E050-owned-car.md"
runs = 2
seen = "ow1, ow2: a stored family and its parts become a setup for the Vitello and for an installed add-on, and 0 for one that isn't installed; the game goes on"

[[evidence]]
kind = "code"
rva = ["0x4abcd10", "0x4ab82c0"]
says = "0x4abcd10 looks a family up and makes a setup from it and a list of parts, 0 when it isn't there; 0x4ab82c0 builds a car from a setup and ends with an error when the model isn't known"

[[evidence]]
kind = "record"
source = "read-me files of the Opel Corsa and Bullet 350 add-ons: sell or remove the car first, then the mod"

[[evidence]]
kind = "record"
source = "DarthPotato, gta6-mod-research 2a687c2 (CC BY 4.0): save records and script records of owned cars"
+++
**For producers:** tell the user to get rid of the car before removing the mod, until a test shows that it is safe.
