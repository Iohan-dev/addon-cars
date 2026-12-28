# What we don't know, and what it means for a producer

One row per finding with open questions; the questions themselves are in the finding. `checks/check_findings.py` makes sure that no finding is missing here.

**Effect:** *none* = curiosity, a producer can ignore it. *Keep the donor's* = safe as long as the donor's data stays as it is. *Limit* = something can't be offered yet. *Risk* = may go wrong; test it in game each time.

## Limits and risks

| Finding | Not known | Effect on production |
|---|---|---|
| BUY-001 | whether a bought add-on can be driven out of its garage; whether a purchase in one of the game's own shops works the same | **Works in a test (E071, E078):** three rows in memory (price, item, unlock), bought at 750,000 and kept in a garage after loading, with an own part on it. The test save has both cars in garages (E086). Left for a player: walk in and drive it out. A player who loads and saves without the mod loses the car |
| BUY-002, LOA-008 | whether loading a garage hangs when an owned add-on is gone (the program itself copes, E050) | **Risk:** tell players not to store an add-on as an owned car; a story save made while sitting in one is safe (LOA-008) |
| TRA-004 | how an add-on in a street group drives over a longer way; what a save or a running game does when the entry changes | **Limit:** works in a test with one entry of `data.rpf` changed in memory, which needs the user's word; it then is as common as each other model of its group. The route by script works in parts (TRA-002, TRA-003) |
| TRA-002, TRA-003 | more than three scripted cars at once; a longer drive watched live | Low gain: three work, and a person has judged the pictures of driver and passenger as good |
| WOR-001 | whether a look can be chosen at the spawn or is used in traffic | *None:* several looks work by the game's own call (`ownlook.py`) |
| WOR-002 | how a part of another shape dents and collides | **Risk:** an own part may be narrower or wider than its original (E062, E065). **Limit:** keep it inside the car's outline; what stands far beyond it is left out when the car itself is not in the picture |
| MES-004 | whether distance counts for a group's sphere, or only the picture's edge | *None:* the compiler makes the spheres right, `checkcar.py` tests them |
| WOR-005, MES-005 | other workshops than Euroform Automotive; the cause of a crash another project warns of, not seen here; parts for slots without a page in the menu (chassis, interior) | **Works (E076 to E078):** the workshop lists, sells and fits own parts with own names and prices, while the test mod runs. **Limit:** a new part for a *stock* car hasn't worked yet; all tries were void because the loader refused the set (E080), the rule for it lies ready |
| WOR-006 | wraps on any car in a test; what else the panel number does; a livery of our own in the game's system | **Limit:** own workshop parts don't wear the game's liveries yet, and a livery of our own is an extra part (E085), not one of the game's. The game's whole liveries work on our bodies, and its stripes too since the loader keeps two cars' design records apart (LOA-011) |
| LOA-011 | whether the pointer into an unloaded file, which the game's fault leaves behind, has ever crashed a game | **Risk** for every add-on that keeps its donor's record names, with any loader but ours: designs in one colour in about half of the starts. *None* with stage 3 (`twins.rs`) |
| WOR-007 | whether anything in the shops uses the numbers of the side windows | *None* seen: stickers and strips of the windscreen show with `glassmarks.py` |
| BUY-003 | whether a part comes back if the game was saved without it in between | **Risk:** keep the id of a part for ever. The car itself stays (E089) |
| WHE-006 | whether driving changes with the drawn track; what a change of wheels in the workshop does to it | *None* seen in two drives (E079) |
| WOR-003 | how far a part is dented itself; parts on lids and wings in a crash | *None* for stock parts on bumper and chassis: they follow the body that carries them |
| WOR-004, WHE-003 | why mesh on a wheel joint sometimes stands still for the life of a car (3 spawns in 162); the normal start is late too, by about 100 updates | **Risk:** use the game's rims and tyres. Rims of our own only as an experiment |
| INS-001 | whether the dial surfaces may be bent for another dashboard | *None:* a new dashboard gets working dials with `dials.py`, also smaller and tilted ones (E066, E067). **Limit:** the face is that of a stock car |
| LAM-006, LAM-007 | the largest number of points of one lamp (stock: 264); why eight stock lamps differ | *None:* build long lamps as strips with addresses along the row and a point every 10 mm (E068) |
| LOA-006 | whether the far shape of an add-on survives loading another save in the same session (by the code, yes) | *None* with stage 3: an add-on can have a far shape of its own (`farshape.py`, `ownfar.py`). **Limit** without it: use a stock car's name |
| LOA-010 | which generated parts hold without a donor | **Risk:** use a stock donor for every vehicle |
| SEA-003 | what in the model file shifts the passenger's pose by up to 12 cm between cars of one layout | **Limit:** the footwell must fit the pose of the layout, not the other way round; another stock layout may be chosen |
| SOU-001 | whether a sound record under an add-on's own name would be found | **Limit:** an add-on sounds like the game's general car unless a mod sets its sounds (SOU-002) |
| SOU-002 | engine speed with another gearbox | **Risk:** let a person listen, an electric car while it drives. **Limit:** only the sounds of a stock car, no sound of its own |
| DAM-012 | why a front splitter of our own on a *bumper* tears into thin strips when a hard crash knocks it off | *None* for cars whose nose hangs on the chassis: `base` on the chassis solves it (E082). **Limit** on a real bumper: only to be seen, no exception. **Open:** in hard crashes the i8 shows such strips at its nose without any splitter (`ks8` to `ks10`, E089); which piece tears isn't known |
| DAM-004, DAM-007, DAM-009, DAM-010 | when doors and lids come off by a crash alone; whether a bumper or wing can be kept on for certain; what the record "damage of a car" does | **Risk:** keep the donor's bodies and mounts and hang panels on the donor's joints; check a crash in game |
| DOO-003 | where the 60 % come from to which a prompt opens the engine cover. The angle follows the limit, so nothing depends on it | *None* |
| HAN-004, HAN-002, MET-007 | meaning of most handling numbers | *Keep the donor's* and change only the tested ones: mass, torque, shift point, wheel mass, lock, grip, drag, centre of mass, engine inertia, roll centre |
| DOO-007 | which script gives a car the mark for the loadout; whether a trunk takes as many bags as reported | **Limit:** bag, storage and loadout work on the Furai as on a stock car (E074); the script side isn't ours |
| WHE-001 | whether the tyre's width follows the collision disc as its radius does | *None:* tyre radius from the four tyre discs, rim size apart from it by the slot `wheel_rim_size` (E059) |
| SKE-005 | meaning of flag 0x40000 | *Keep the donor's* joints and flags; don't invent joints |

## Safe to leave as the donor has it

| Finding | Not known |
|---|---|
| ANA-001, ANA-003, COL-004 | meaning of some records: soft bodies, empty root slots; purpose of collision pieces and distance grids, which showed no effect (E054) |
| COL-002, COL-003, COL-005 | use of the second list of shapes (leaving it out changed nothing); the name of one collision part; what the inertia numbers of the model file are for |
| DOO-005 | what one notices of a wrong `cargo_volume` box; which record decides what a car carries |
| GLA-001, GLA-002 | exact function of the crack map; what kind 1 and tiling 0 change; two odd records of the Emerus; which code reads the skin number; how stones mark glass |
| LAM-001, LAM-003, LAM-004, LAM-005 | why high beam shines without its joint; when ray-tracing files are used |
| MAT-005 | three texture names that stand only in a model or only in a list |
| MAT-002, MAT-004 | two columns of the material table; names of 19 materials |
| MES-001, MES-002, MES-003 | use of the turned boxes (not for the main picture); the outer distances; three bits beside the width flag of joint numbers |
| MET-010 | what the extra table named in the header is for | *None:* `addparts.py` leaves it alone, `checkcar.py` looks for damage |
| MET-006 | how a foreign body floats with the donor's hull file (used in water only) |
| MET-003, MET-004, MET-008, MET-009 | fields no study has changed; which name a workshop shows |
| SEA-001, SEA-004, SEA-005, SEA-006 | why the head rises less than the hips; zero point of the entry places; joints a layout may lack |
| SKE-007, SKE-008, SKE-009, SKE-010 | what reads the local matrices; the rest of the joint table; which of the three skeleton numbers counts and how the game makes them |
| TYP-002 | unnamed handling parts of heavy vehicles |
| SOU-003 | names of the sound banks; one shared bank that was not found |
| WHE-005 | place of the live wheel numbers |

## No effect on production

| Finding | Not known |
|---|---|
| DAM-008 | what decides the rest of the spread in equal crashes (a car that hits turned loses more, the place of impact doesn't count). It means: never judge damage from one crash |
| LOA-005 | details of old crashes that a handling file name of its own avoids |
| MET-001, MET-005 | names of the remaining fields; the same list for other archives |
| SKE-001, SKE-004, SKE-006, TYP-003 | denting without the 253 joints that can be hidden; all others are answered (E057), and all of the donor's joints stay anyway |
| TRA-001 | which drivers go with a street group; what uses the 484 groups that no schedule names |
