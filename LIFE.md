# The life of a vehicle

From the archives to its removal: what the game does, what data it reads there, what fails if that data is wrong. Each step names its findings; their level is in `findings/INDEX.md`. Steps in *italics* are our reading of the order, not observed one by one.

| # | Stage | What happens | Data | If it is wrong |
|---|---|---|---|---|
| 1 | Boot | The game reads the vehicle table once, as one entry of `packs.rpf`. Our mod adds the add-on's records to it in memory (LOA-002) | type, family, looks, recipes, wheels, handling link (MET-003, MET-004, MET-005) | the model is unknown, nothing spawns (LOA-001) |
| 2 | Boot | The add-on's loose files must be registered with the first streaming registration, and its changeset row with them (LOA-003) | three model files, vehicleinfo, vehicleinfostr, handlinginfo, lights, hullinfo (LOA-004, MET-006) | too late: no handling, or no car |
| 3 | Name | Two places ask for the car's name (LOA-007) | text label | the HUD shows NULL or the donor's name |
| 4 | Request | A model is asked for and streamed. Each section of a file arrives in two blocks (ANA-004) | records and pointers, joint table (SKE-008) | crash, torn parts, or an endless wait |
| 4b | Textures | With a model from an archive the game asks for every texture on the archive's list. For an add-on our mod asks, once (MAT-005) | list of texture names | black dials and screens, no badge, no carbon weave. A stock car near by hides the fault |
| 5 | Spawn | The car stands as a rough shell for a second (LOA-006), then the look is put together: paint, trim, tyres, rims and parts, one slot after the other (WOR-004) | preset, spec, part models (WOR-001 to WOR-003); part numbers and material table (MAT-002, MAT-004) | without the material table only the shell stays |
| 6 | Standing | The game finds the working parts by the names of their joints (SKE-009) and draws with the bind matrices of the base file (SKE-007). Wheels hang on their joints and take their size from the wheel table (WHE-001, WHE-002) | skeleton, collision, damage cage | lost doors, wheels inside out, parts not drawn (SKE-002) |
| 7 | Distance | `_hi` up to 15 m, `_mid` with two levels up to its limit, then the base file (MES-002) | distances in model and type record | a coarse car near by, a costly one far away |
| 8 | Entry | The layout lists seats and entry points; each names its door, handle and seat joint. Lids are entry points too (SEA-004, SEA-005) | layout, joints | no prompt, or the player stands in the wrong place |
| 9 | Sitting | The body goes to the seat joint, the hands to the wheel, and the first-person camera follows the wheel (SEA-001, SEA-002). The passenger's feet follow the animation (SEA-003) | seat, wheel and pedal joints; camera offset | clipping, a blocked view |
| 10 | Driving | A named profile gives mass, engine, gears, tyres, brakes, springs (HAN-001, HAN-002, HAN-004) | handling file with a name of its own | the donor's or a default behaviour; later a crash of the stock car (LOA-005) |
| 11 | Night | Each lamp makes its glow at the points listed for it, and its lens glows if it has a lamp's surface. The beam comes from the joint (LAM-001, LAM-002, LAM-006) | catalogue, lamp joints, lens material | dark lenses, dots floating in the air |
| 12 | Lids | The prompt opens a lid to its set angle about its joint; the latch is at the other end (DOO-002, DOO-003). What lies in the trunk hangs on `body_storage` (DOO-005) | `boot`, `bonnet`, joint limits | no prompt, empty trunk |
| 13 | Crash | The cage of cells bends; joints, mesh and collision follow by their cell records (DAM-001 to DAM-003). Hinged parts change to their second body, bumpers and wings tear at a seam (DAM-007) | cage, cell records, soft bodies (DAM-009) | parts jump back to the donor's place, the paint stays smooth, or the game crashes at the spawn |
| 14 | Wear | Engine health falls in uneven steps; the HUD warns below about a half (DAM-005, DAM-008) | | |
| 15 | Someone else drives | A created person can drive it like a stock car (TRA-003). Street traffic picks from groups an add-on is not in (TRA-001) | driving profile, layout | |
| 16 | Save | A save made while sitting in an add-on loads with and without it (LOA-008). An owned car is a record of its own (BUY-002) | | an owned add-on without its mod: not tested |
| 17 | Removal | The car's data is unloaded, also what it shares with its donor | names inside the files | shared names take the donor's data away: the stock car crashes (LOA-005) |

## What this means

- **Names bind everything.** Joints, collision parts, files, profiles and parts are found by hash. A copy that keeps a name shares the thing; a part whose name is missing loses its function without an error.
- **A place is stored many times.** The place of one joint stands in its record, in two matrices, in the damage cage twice (place and cell), in the collision part and in the search tree over it. The game reads different ones at different times: the parked car shows one fault, the crashed one another.
- **What the donor has and we keep is right by construction.** Only what a new body moves or replaces can be wrong.
