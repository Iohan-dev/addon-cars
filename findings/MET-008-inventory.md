+++
claim = "Besides its model files and its own metadata files, the Vitello is named in 14 other files: the item list, street and scenario groups, towing, seating choices, interactions, scenarios, the display preset and one script."
system = "metadata"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["MET-005", "MET-006"]
affects = ["LOA-001", "TRA-001"]
unknown = ["Files over 32 MB were only searched by file name", "What the 24 files of resource type 11 in levels.rpf that name it are for"]

[[evidence]]
kind = "command"
run = '''python moverules.py default vitello phoenix schafter3 emerus mule'''
expect = '''default 45671, vitello 27, phoenix 25, schafter3 11, emerus 0, mule 0'''

[[evidence]]
kind = "record"
source = "tools/placements.py vitello, 23 Dec (20 minutes, so not repeated by the checks): named in 87 files of levels.rpf; 56 are placement files, which put it at 157 places on the map"

[[evidence]]
kind = "command"
run = '''python inventory.py vitello'''
expect = '''packs +0x8a35000 row +0[\s\S]*vehiclehandling|row +44[\s\S]*CHandlingEntry.HandlingName[\s\S]*row +101[\s\S]*row +144[\s\S]*row +420[\s\S]*script'''

[[evidence]]
kind = "game"
experiment = "E056-getting-in.md"
runs = 2
seen = "an11, an12: same poses and door times on an unchanged copy and the stock car"
+++

**Two files of `packs.rpf`:**

- Row 147 holds the rules for people's movements. Some of its branches are chosen by the car: a list of car names and `default`. The Vitello stands in 27 of them, the Phoenix in 25, the Schafter3 in 11, the Emerus and the Mule in none. An add-on takes `default` like these two (`tools/moverules.py CAR...`). To the eye that changes nothing: the player gets out and in the same way, door times within 0.1 s (E056). Injured or crouching people weren't tried.
- The list with 713 names (`0b8fb773`) gives each a game mode, 0 or 0 and 1. It names cars this build doesn't have (Alpha, Bullet) and leaves out 70 that it has, the Asterope2 among them, which works like the others. So a car doesn't need to be in it.

An add-on has none of these entries. It can still be spawned, entered and driven, so they are not needed for that; each is a candidate for something an add-on lacks:

| File in data.rpf | What an add-on without an entry may lack |
|---|---|
| `data/ai/vehiclemodelsets_population`, `_custom`, `_scenario` | Appearing in traffic, parked or in scenes (TRA-001) |
| `data/ai/vehicletowinginfo` | Being towed |
| `data/ai/vehiclelayoutsets` | Seating choices by tags |
| `data/ai/entityinteractiondata` | Interactions of people with the car |
| `data/rendertargetpresets` | Screens in the cabin |

**The world map** puts the car at 157 fixed places (rows of 0x60 bytes with its 64-bit name, place and turn). Such a car can stand there without any traffic group. An add-on can't be added there, since `levels.rpf` is not to be changed.

These files are outside the one entry of `packs.rpf` that may be changed in memory.
