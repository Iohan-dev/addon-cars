# Evidence review: may the workflow be written?

> History: written on 23 December 2026 as the gate before the workflow, before experiments E033 and later. What holds today is in `WORKFLOW.md`, `OPEN.md` and the findings.

The rule of the plan: no step of the workflow may rest only on an *inferred* finding, unless it is marked as a risk. This table goes through the steps a producer takes. "Seen" is what a run showed in practice, also where the *why* is only inferred.

Verdicts: **firm** = verified or consistent findings carry the step. **Works, reason inferred** = the step has worked in every run, but our explanation is not proven. **Risk** = the workflow must say so and give a test. **Limit** = the workflow must say it can't be done.

| Step | Findings it needs | Weakest level | Seen | Verdict |
|---|---|---|---|---|
| Choose a donor | TYP-004, HAN-005, SEA-007, MES-002, DOO-001 | consistent | new bodies on Vitello, Phoenix, Asterope, Granger, Yosemite and Rumpo; copies of 14 vehicles; driving profiles of 309 vehicles read | firm for these six; **limit** elsewhere (`RULES.md`, donor table) |
| Stock textures | MAT-005 | verified | eight copies right, carbon weave on the Furai (`in16` to `in21`, `sq11` to `sq13`) | firm; **limit**: a coarser version than on stock cars |
| Read the donor's data | TYP-001, ANA-001, MET-002 | consistent | 21 + 18 files walked without unexplained bytes | firm |
| Hang mesh on joints, by name | SKE-002, SKE-008, SKE-009 | verified | box cars, E008 | firm |
| Detail levels | MES-001, MES-002, MAT-003 | consistent | compiler makes them; one file too heavy shows as a slow far view | firm |
| Materials by part number | MAT-002, MAT-004 | consistent | box cars painted by the game, respray works | firm |
| Doors and lids | DOO-001, DOO-002, DOO-003 | consistent | E028 number 3: hinge moved 50 cm, same angle | firm |
| Lid after a crash | DOO-004 | inferred | stock car does the same | not a step; note for testers |
| Driver, wheel, camera | SEA-001, SEA-002 | verified | E028 numbers 1 and 2, twice | firm |
| Seat joints below the mover | SKE-003 | inferred | Furai seat fix, box cars | works, reason inferred; the tool does it |
| Passenger | SEA-003 | inferred | three layouts, feet within 9 cm | **limit**: the footwell fits the animation |
| Lamps | LAM-002, SKE-009, LAM-006, LAM-007, LAM-001 | inferred (beam) | box cars: every lamp kind lit, brake lamps only while braking, on both donors (`bp12`, `bx21`) | firm, but only on lamp joints the donor has (E029) |
| Glass that breaks | GLA-002, GLA-001 | consistent | windows of a box car break like the stock car's (`bx23`), those of three earlier builds never did, and we know why | firm for crashes; shots not tested |
| Wheels | WHE-001, WHE-002, WHE-004 | verified | E007, box cars on both donors | firm |
| Rims of our own | WHE-003 | inferred | stood still on 1 of 12 spawns | **risk**: use the game's rims |
| Damage | DAM-001, DAM-003, DAM-002, DAM-006 | consistent | a joint with an old cell jumps back 20 cm, with a new cell it stays (`pm26`, `pm27`); box car dents like the stock car | firm; whatever lies outside the cage doesn't dent |
| Parts that come off | DAM-004, DAM-007, DAM-009 | inferred (what makes a part detach) | bumpers, wings, doors and lids of copies come off, with and without tearing records (`dm12`, `dm13`); no box car has lost a part yet, its loose lid stayed on (E029) | **risk**: keep the donor's bodies |
| Collision | COL-001, COL-003 | consistent | | firm for moved joints; **limit**: the shell keeps the donor's shape |
| Handling | HAN-004, HAN-002, LOA-005 | verified | E010 to E012 | firm for the tested values |
| Own handling name | HAN-001, HAN-003, LOA-009 | inferred (HAN-003) | E009: crash gone with the own name, twice | firm (LOA-005 is verified); the reason is inferred |
| Registration | LOA-001, LOA-002, LOA-003, LOA-004 | inferred | 137 runs: every built car registered and spawned unless a record was left out on purpose; `packs.rpf` unchanged each time | works, reason inferred; the tool does it |
| Name on screen | LOA-007 | inferred | every run | works, reason inferred |
| Looks and paint | WOR-001, WOR-004, MAT-004 | consistent | respray by the user; one look per add-on | firm for one look |
| Workshop parts of our own | WOR-002, WOR-003 | consistent | none built | **risk**: untested |
| Sound | SOU-001 | unknown | recordings of equal cars differ too much (E016) | **risk**: the sound is the game's choice; a person must listen |
| Buying, garage, saves | BUY-001, BUY-002, LOA-008 | inferred | story save loads with and without the mod | **limit** and **risk**, see `OPEN.md` |
| Traffic | TRA-001, TRA-002, TRA-003 | inferred | an NPC drove the add-on | **limit**: not through tables |
| Gauges and gadgets | INS-001 | verified | dials of the donor's own cabin light up | firm if the donor's cabin stays; **limit** for a new dashboard |
