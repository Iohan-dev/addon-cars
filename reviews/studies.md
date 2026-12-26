# The sixteen studies: what was asked, what was answered

The goals of phase 2 of `PLAN.md`, study by study. *Yes* = a finding of level verified or consistent answers it. *Partly* = answered as far as a producer needs, or only inferred. *No* = unknown, see `OPEN.md`. "Test car" is our first port of a foreign body (the Furai) or a car of boxes (E029, E030).

| # | Study | Question and answer | Experiments with one change, seen twice | Test car |
|---|---|---|---|---|
| 1 | Loading | what must exist before a spawn: **yes** (LOA-001, LOA-004); the old crash: **yes** (LOA-005) | E003, E007 | yes |
| 2 | Skeleton | which joints are required: **partly** (SKE-009 for the working parts; the rest stays from the donor, SKE-006); what makes a part separate: **yes** (SKE-002) | E008 | yes |
| 3 | Collision and mass | which shapes: **yes** (COL-001 to COL-003); effect on driving: **yes** (COL-005, HAN-004) | E014 | yes |
| 4 | Wheels | why own rims don't turn: **no**, rate measured (WHE-003); the other wheel numbers: **yes** (WHE-001) | E001, E011, E026 | yes |
| 5 | Handling | effect of each value: **partly**, the tested ones (HAN-004); Forge against stock: **yes** (HAN-002, HAN-005) | E010, E012 | yes |
| 6 | Doors, lids, storage | latch, limits, prompts, loot: **yes** (DOO-001 to DOO-003, DOO-005, DOO-006); breaking of a latch: **partly** (DOO-004) | E008, E015 | yes |
| 7 | Seats, camera, hands | driver and camera: **yes** (SEA-001, SEA-002); passenger's feet: **no**, it is not skeleton or layout (SEA-003) | E012, E028 | yes |
| 8 | Materials, paint | which surface: **yes** (MAT-002, MAT-004); textures: **yes**, but for their sharpness (MAT-005); dirt and wear: **partly** (E019: calls work on copy and stock car alike) | E019, E020, E031 | yes |
| 9 | Glass | breaking in a crash: **yes** (GLA-002); cracks from shots: **no**, our shots left no mark on any car (E019) | E021, E029 | yes |
| 10 | Lamps | strips, glow, lens: **yes** (LAM-001, LAM-002, LAM-006, LAM-007); ray-tracing file: **partly**, no use of it seen (LAM-003) | E008, E018, E025, E027 | yes |
| 11 | Damage | dents: **yes** (DAM-001 to DAM-003); loose parts: **partly** (DAM-004, DAM-007, DAM-009); engine: **partly** (DAM-005) | E019, E021, E028 | yes |
| 12 | Instruments | dials and screens: **yes** (INS-001, MAT-005); dial set and Advanced Tracker: **no** | E031 | yes, it has no dial surface |
| 13 | Sound | how sounds are chosen: **no** (SOU-001): equal cars sound too different for our measure; a person must listen | E016 | no |
| 14 | Workshop | kits, parts, looks: **yes** (WOR-001 to WOR-004); own parts in the menu: **no** | E017, E023 | respray by the user |
| 15 | Buying, saving | what a shop item is: **yes** (BUY-001); an owned add-on after the mod is gone: **no** (BUY-002); a story save: **partly**, seen once (LOA-008) | E022 (calls only) | no |
| 16 | Traffic, NPCs | who drives: **yes** (TRA-003); where traffic cars come from: **partly** (TRA-001, MET-008), nothing changed there, since it lies outside the permitted entry | E024 | no |

**Two goals of the plan are missed on purpose.** Studies 13, 15 and 16 have no one-variable result: sound needs ears, buying needs an item of its own, traffic needs a change in `data.rpf`. The workflow lists all three as limits.

**In every run** `packs.rpf` had the same hash before and after. The tests of the patched compiler show only the 8 failures it had before the patches (55 of 63 files pass).

**Other cars:** the file side of each finding was checked on the vehicles named in its head, mostly seven or thirteen. The game side was tried on the Vitello and its copies, and where a second donor mattered also on others (E013, E029 to E031).
