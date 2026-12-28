+++
claim = "The game lays a livery only on corners that have a place on its picture (channel 30) and a panel number other than 63 (last byte of channel 25). The numbers mean the same panels on all stock cars looked at. A body without them wears nothing, though the workshop still sells the parts, because the list comes from the donor."
system = "workshop"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "deviant", "emerus", "asterope2", "BMW i8", "Furai on vitello"]
scope = "cars and add-ons"
depends_on = ["WOR-005", "MAT-004"]
affects = []
unknown = ["Why the workshop's designs of stripes lose their pattern on the Furai in about half of the starts (E087, two tries failed)", "Wraps (slot body_kit, channel 31): the test could not put one on, not even on the stock car", "What else the panel number does, for example for stickers and layers", "A livery with a picture of our own in this system: it needs a new record in the game's list of looks"]

[[evidence]]
kind = "game"
experiment = "E087-stock-liveries-on-our-cars.md"
runs = 14
seen = "shows on the Vitello and its renamed copy; gone on that copy when only channel 25 is made constant (ldw3), not by the red byte or the part number (ldw1, ldw2); shows on i8 and Furai once both the place and the panel number are there (ldx1), near and at 80 m; three liveries on both cars (lv2 to lv4)"
+++
| Number | Panel |
|---|---|
| 0, 1 | front lid, left and right half |
| 6, 7 | rear lid |
| 12 to 17 | front bumper |
| 18 to 20 | rear bumper |
| 24, 25 and 32, 33 | left and right door, upper and lower part |
| 50 to 57 | roof |
| 58, 60 | sills |
| 71 to 82 | rear quarters and rear end |
| 83, 87 | left and right front wing |
| 91, 92 | mirrors |
| 63 | none: trim, cabin, engine, and the hidden sides of painted panels |

**For producers:** `newcar.sh` runs `tools/liverymap.py`, which gives each painted corner a place by five plain views (top, both sides, front, rear), and the patch `livery-panels.patch` writes the panel numbers. Vehicle Forge alone writes 63 everywhere. `checkcar.py` tests both. Own workshop parts don't wear the livery yet. **Limit:** the workshop's own stripes ("Customizable Liveries") are unreliable on the Furai: in 7 of 13 starts at least one design showed without its pattern, on the stock Vitello in none of 4 (E087). Up close the picture is coarser than on a stock car, as with all the game's own pictures on added cars (E031).
