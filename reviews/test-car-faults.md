# The test car's faults against the findings

The last test of phase 4: is every known fault of the Furai, our first port of a foreign body, explained by a finding, or named as a gap? The numbers are those of its checklist. "Lesson" is what the workflow must do so that the next car doesn't have the fault.

| # | Fault | Explained by | Lesson | State |
|---|---|---|---|---|
| 1, 2 | tyres through the body, rims still or stuttering | WHE-001, WHE-002, WHE-003 | wheel table from the donor, the game's own rims | explained, but **gap:** why own mesh on a wheel joint sometimes stands still (WHE-003) |
| 3 | leg through the side when getting in | SEA-004, SEA-007 | the entry animation belongs to the layout: a donor with a sill as high and as wide | explained |
| 4, 21 | first person blocked | SEA-002 | camera follows the wheel joint: place the wheel, then look | explained |
| 5, 23 | bonnet and boot swapped, wrong end | DOO-001, DOO-002, DOO-003 | names by function, hinge and latch at opposite ends | explained |
| 6, 20 | player through the roof, no dents | DAM-001, DAM-002, DAM-003 | every joint and vertex gets its own place in the damage cage | explained |
| 7 | light strips dim at night | LAM-001, LAM-002, LAM-006, LAM-007 | lamp shader, glow points as bulbs along the lens | explained |
| 8 | things in the trunk | DOO-005 | `body_storage` into the free space | explained; taking things out by hand not tried |
| 9 | foot 40 cm to the side | SEA-001 | pedals and seat moved together | explained |
| 10, 14 | steering wheel without marks | MAT-005, MAT-004 | the donor's materials by part number, textures requested | explained |
| 11 | engine warning late | DAM-005, DAM-008 | none, stock cars do it | explained |
| 12 | no fuel gauge | INS-001 | keep the donor's dial surface, or list it as a limit | explained; **gap:** a new dashboard with working dials was not built |
| 13 | Advanced Tracker inherited | none | none | **gap** (INS-001) |
| 15 | cover pops open after a knock | DOO-004, DOO-003 | keep the limits; the mod can hold it shut | **gap:** DOO-004 is inferred. Stock cars do it too |
| 16 | hinges in the air | DOO-002, SKE-001, RULES "bound" | the hinge is the joint: move it to the pillar | explained |
| 17 | grey shell for a second | LOA-006 | none, stock cars do it | explained; its source is unknown |
| 18 | passenger clips | SEA-003 | the footwell fits the animation, not the other way round | explained as far as a producer needs; **gap:** what places the feet |
| 19 | trunk prompt without effect | DOO-001, SKE-009 | the lid must be a mesh of its own on its joint | explained |
| 22 | empty name bar | LOA-007 | the label needs its table reference | explained |
| 24 | crash after the add-on is gone | LOA-005, LOA-009 | own name inside the handling file | explained |
| 25 | the donor's hull data | MET-006 | none | only used in water, by the program; not tried in water |
| 26 | cover jumps in a crash | DAM-002 | as 6 | explained |
| 27 | the donor's shop item | BUY-001 | own key before any sale | explained |
| 28 | far model too heavy | MES-002, MAT-003 | base file about 3,000 triangles; `checkcar.py` counts | explained |
| 29 | windows never break | GLA-001, GLA-002 | one object per pane, own record, skin number | explained |
| 30 | doors like a comb from afar | MES-003 | width flag; `checkcar.py` looks | explained |
| 31 | smooth black instead of carbon | MAT-005 | texture list | explained |

**Result:** 24 of 26 rows are explained by findings, some with a smaller gap inside; two are gaps as a whole (13, 25). Neither stops a producer.

**Faults found with the box cars, not on the Furai:** one-sided surfaces look like holes from inside (inner skins needed, E029); lenses the donor has no lamp for shine all the time (E030); the donor's cargo body stays on a lorry (E030).
