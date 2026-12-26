+++
claim = "The root of a model file is 0x100 bytes with ten pointers in the base file and eight in _mid and _hi, which lack the damage cage and the damage record."
system = "anatomy"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "cars"
depends_on = ["ANA-001"]
affects = ["COL-002", "DAM-006"]
unknown = ["Root slots 0x40 to 0x58, 0x70, 0x78, 0x90 and 0x98 are empty in all 21 files"]

[[evidence]]
kind = "command"
run = 'python bytemap.py --all --root'
expect = '''(?s)\A(?:\w+ 0x8 page map; 0x10 physics: mass and inertia; 0x18 drawable; 0x20 parts \(fragment groups\); 0x28 collision children; 0x38 shapes by joint: head;(?: 0xa0 damage cage: head;)? 0xa8 name of the file;(?: 0xe8 damage of a car: head;)? 0xf0 breakable windows\n){21}\Z'''
+++

| Slot | Leads to | More in |
|---|---|---|
| 0x10 | mass and inertia | study 3 |
| 0x18 | drawable: skeleton, materials, detail levels | MES, SKE, MAT |
| 0x20, 0x28 | parts that can break off, and their collision children | COL-003, DAM-007 |
| 0x38 | simple shapes by joint | COL-002 |
| 0xa0 | damage cage (base file only) | DAM-001 |
| 0xe8 | damage of a car (base file only) | DAM-005 |
| 0xf0 | breakable windows | study 9 |

Earlier notes listed 0x140, 0x190 and 0x1e0 as root blocks. They lie behind the root: they are the name pointers of the first joints.

The 16 bytes at 0x100 are not part of the root either. They hold the number of joints and belong to the joint list, which follows directly in stock files. Experiment E002 showed this: with the list moved away from its count, the game crashed when it unloaded the car.
