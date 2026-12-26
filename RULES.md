# A new body on a donor: free, bound, fixed

The donor route: take a stock vehicle's files, keep everything whose meaning is not known, replace the visible body, and move what must follow it. Below: which part of the car falls into which group. "Check" names the automatic check in `tools/checkcar.py`, or *game* if only a run can tell.

## Free: change as you like

| What | Limits | Findings | Check |
|---|---|---|---|
| Shape of the visible mesh in all detail levels | the mesh must hang on the donor's joints; each section lists its joints | SKE-002, MES-001 | joint lists |
| Material of a surface: part number, and the table row behind it | numbers mean the same on every car of a type; paint goes on 0, 1, 5, 59 to 62 | MAT-002, MAT-004 | none needed: every number has a row. A wrong number shows a wrong material; *game* |
| Shared parts of the look: paint, trim, rims, tyres, tint | must exist in the common files | WOR-004 | none needed while the donor's looks are copied: at least one look |
| Mass, engine torque, steering lock, grip, centre of mass, brakes | torque is absolute: scale it with the mass | HAN-004 | own handling name; *game* for the feel |
| Camera offset | | SEA-002 | *game* |
| How far doors and lids open | limits equal in all three files | DOO-006 | *game* |
| Name, make, year | the spec record may hold the donor's name as well, and it wins | LOA-007, MET-009 | no spec record carries the donor's name; *game* |

## Bound: may move, but everything that holds its place must follow

| What moves | What must follow | Findings | Check |
|---|---|---|---|
| any joint | record, both matrices, place and cell in the damage cage, collision part, box in the search tree | SKE-001, SKE-007, DAM-001, DAM-002, COL-001 | joints agree with cage and collision |
| panels, doors, lids | hinge at the real hinge line, latch at the other end, mesh on the lid's joint | DOO-001, DOO-002, SKE-009 | latch opposite the hinge; *game* for the swing |
| visible mesh | its cell records in the cage, or it does not dent | DAM-003 | vertices lie in their cells |
| driver's seat | the joints below the mover, not the mover itself | SEA-001, SKE-003 | seat over the floor; *game* for clipping |
| steering wheel | the camera goes with it | SEA-002 | *game* |
| lamps | joint, glow points, and the lens with lamp shader, part 11 and address; a lamp of another shape as bulbs | LAM-001, LAM-002, LAM-006 | points lie on the car, each lamp has a surface |
| wheels | tyre discs in the collision data of all three files (they set the size of tyre and rim and the ride height), wheel table, brake discs in table and collision, arches. On the Phoenix and the Deviant the compiler scales the brakes in the files instead; never both | WHE-001, WHE-004, E029 | wheel table matches the discs |
| panes | a record of their own for each and the skin number in their vertices, or they never break. One object, one material, roughly flat | GLA-001, GLA-002 | a record for each pane, skin number; *game* |
| joint numbers in the mesh | one byte each, two only when one is above 255, and the flag for two bytes in the meshlet buffer, or mesh follows wrong joints: a door like a comb, a lens or pane torn along (the compiler sees to both) | MES-003 | joint number width; two-byte numbers announced |
| stock textures the new body names (part numbers, stock wheel, dials) | the add-on's list `textures.tsv`, or they stay black or smooth (`run.py` makes it at each run) | MAT-005 | *game*, with no stock car of the donor's model near |
| storage | `body_storage` in the free space under the lid | DOO-005 | joint present |
| size of a record | every pointer behind it, and the seam at the last 64 KiB | ANA-002, ANA-004 | no record across the seam |

## Fixed: keep the donor's

| What | Why | Findings |
|---|---|---|
| names, number and order of the joints | parts are found by name; the joint table must lead to them | SKE-008, SKE-009 |
| layout and entry points | animations belong to it; choose a donor with the same doors and seats | SEA-004, SEA-007 |
| collision shape of the shell | the compiler does not fit it to the new body: what sticks out passes through walls, what is missing hits the air. Keep the outline within a few centimetres of the donor's, or list it as a limit | COL-001, E029 |
| damage cage of a door or lid | the compiler stretches it over the new part, but a part more than 5 cm (middle value) outside is refused. A saloon's boot cage is bent like an L, a flat and low lid falls into its hollow. `newcar.sh --check` names the part before the build | DAM-001, DAM-003, E030 |
| damage cage of the shell | it keeps the donor's size; what lies outside does not dent (a roof 15 to 25 cm outside stayed whole). `newcar.py` prints the share before the build | DAM-001, DAM-003, E029 |
| engine under a lid | it stays the donor's and can stick out of a low lid | E029 |
| soft bodies with their mounts, tearing data, second bodies | without soft bodies the game crashes at the spawn; a mount that starts nearly worn out makes the part fall off six times as often, none keeps it on for certain (`tools/mounts.py`) | DAM-007, DAM-009, DAM-010 |
| rims and tyres of the game | own rims stand still on some spawns | WHE-002, WHE-003 |
| records with unknown meaning | `OPEN.md` | ANA-001 |
| sounds | an add-on gets the general `default_car` sounds; a mod can give it those of any stock car while the game runs; the field `audioNameHash` does nothing | SOU-001, SOU-002 |

## The donor's name must be gone

The add-on's files, its handling file (inside too), its records and labels carry its own name; LOA-005 shows what happens otherwise. Check: `ownname.py`, `checkcar.py`.

## Which donor

Same type of vehicle, same number of doors and seats, engine at the same end, lids at the same places; then the closest wheelbase, track and width. Any stock vehicle can serve (TYP-004). In this order, because the layout can't be changed freely, a hinge can, and a wheelbase is only a place.

What the compiler can do today depends on the donor:

| Donor | New body | Moving parts | Seen |
|---|---|---|---|
| `vitello` | yes | front doors, both lids | Furai, box car |
| `phoenix` | yes | front doors, both lids | Phoenix GT, box car |
| `deviant` | with the donor's windows and handling only | front doors, both lids | not tested here |
| `schafter3`, `italirsx` | fixed body: no moving part, seat or part left out | none | not tested here |
| `asterope2`, `granger3600lx`, `yosemite1500`, `rumpo` | yes, with `any-body.patch` | all side and rear doors, the lids the donor has | box cars, driven, crashed and lit (E030) |
| `mule` | with limits | two doors | box lorry: drives, but the donor's cargo body, its load and its boards come along; not solved (E030) |
| other four-wheeled stock vehicles | not tried; the tools read what they need from the donor's files, so it may work. The driving profile is no obstacle (HAN-005); an unchanged copy of the Thrax drives | the donor's | repeat the box car test of E030 first; `usable.py NAME` shows the profile |
| `sanchez`, any motorcycle | **no**: no body cage, glass or doors, and the new-car tools expect them. Unchanged copies work | | TYP-002, TYP-004 |

What else the donor decides, seen on the box cars of E030:

- **Lamps.** A new body has only the lamps of the donor's table. The Yosemite has no tail, reversing or indicator lamps there (they come with a part of its look), and such a lens shines all the time. `newcar.py` says "always lit" before the build. Donors with one glow point per lamp get a longer list (LAM-007).
- **Kits and livery.** Parts of the donor's look that bring a mesh of their own are left out, and so is its livery.
- **Load.** What lies in the boot or the hold comes at the donor's place (DOO-005).

## Without a donor

A public tool builds the whole car from the model (LOA-010). It is the only way for a body no stock vehicle comes near, but its generated damage, glass and workshop data are not proven in game, and it takes a stock seat layout all the same. Not used here.
