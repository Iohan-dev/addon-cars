# What changes with the type of vehicle

The file format, the metadata and the way into the game are the same for every type (TYP-001, TYP-004, E013). What differs is the content, and with it the choice of donor. All numbers: `tables/types.tsv`, `tables/joints.tsv`.

| Type | Copied model | Runs as an add-on | A producer must |
|---|---|---|---|
| Two-door, engine at the rear | `vitello`, `italirsx`, `thrax`, `emerus` | yes, studied in full | know that `bonnet` is the lid over the engine, wherever it is (DOO-001) |
| Two-door, engine in front | `phoenix`, `deviant` | yes | the same; nothing else |
| Saloon | `asterope2`, `schafter3` | yes | place four doors and four seats; `door_dside_r` and `door_pside_r` with their handles, `seat_dside_r`, `seat_pside_r` (SEA-004); the layout must be that of a four-door car (SEA-007) |
| SUV | `granger3600lx` | yes | as the saloon; own layout; keep the unnamed handling part `20fccd1c`; starts dirty by its type record |
| Pickup | `yosemite1500` | yes | keep the donor's bed and its joints; there is no trunk lid of the usual kind, so no trunk prompt; keep handling parts `20fccd1c` and `0d1b158a` |
| Van | `rumpo` | yes | place up to six seats; keep handling part `20fccd1c`; side and rear doors have collision of their own while closed, so their collision parts move with them (COL-001) |
| Motorcycle | `sanchez` | yes | take a motorcycle as donor: 89 joints, no damage cage, no glass, no doors, two wheels in the table, `BikeHandlingData`, its own layout; a stored pose with one matrix per joint, to be kept in step with moved joints as a precaution (TYP-002); the part numbers above 59 mean other things than on cars (MAT-004) |
| Truck | `mule` | yes | take a truck: ten wheel discs, six rows in the wheel table for twin rear wheels, distances of 25, 50, 100 and 200 m, a second vehicle in the handling file, handling part `20fccd1c`; a stored pose like the motorcycle's |

**Budgets** (triangles near / medium 1 / medium 2 / far): cars and vans 130,000 to 175,000 / 75,000 to 102,000 / 21,000 to 30,000 / about 3,000; motorcycle 84,000 / 36,000 / 10,000 / 1,600 (MES-002, TYP-002).

## What was tried in game on the six other types

Spawn, driver, doors, driving, getting out and in: E013, two runs each. The driver sits within 3 mm of the stock vehicle's.

## What was studied on cars only

Damage records (DAM-007 to DAM-009), lids and prompts (DOO-003, DOO-005), lamps in game (LAM-002, LAM-007), wheel table in game (WHE-001, WHE-004), driving values (HAN-004), someone else at the wheel (TRA-003). The data behind them is alike on the other types except the motorcycle's; nobody has looked at them in game there. **For a type of its own, repeat the acceptance test of the step on an unchanged copy of the donor first.**

## Not looked at

Boats, aircraft, trains, trailers, bicycles, tracked vehicles, convertible roofs.
