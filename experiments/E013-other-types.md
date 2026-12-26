# E013: does the add-on route work for other vehicle types?

- **Question (Phase 3):** do unmodified copies of a sedan, SUV, pickup, van, motorcycle and truck spawn, take a driver and drive like the stock vehicle?
- **Method:** `lab/types.sh SET DONOR=NAME` (sets `tpsed tpsuv tppic tpvan tpbik tptru`), each run beside its stock vehicle. Views front, right, rear, doors, dash, eye, gasturn, out, in, in2, in3.
- **Predictions, written before the runs:** sedan, SUV, pickup and van work like the cars. The motorcycle spawns, but the enter and leave views, which look at doors, may fail. The truck spawns; its wheels may be wrong, because twin rear wheels have never been through this route.

## Results, first runs (`tpsed1 tpsuv1 tppic1 tpvan1 tpbik1 tptru1`)

All six pass every step: spawn, driver, doors, driving, out and in. The driver sits within 2 mm to 3 mm of the stock vehicle's driver on sedan, motorcycle and truck. Hands are on the wheel or handlebar. Both predicted problems (motorcycle entry, truck wheels) did not appear.

Differences seen, none of them from the copying itself:

- **Look:** an add-on takes the donor's default look, the stock car a random one. The Mule's default look is an ice-cream style box truck with a large balloon figure, the stock one next to it a flatbed with crates.
- **Number plate:** sedan, SUV and pickup copies have an empty plate holder at the rear, the stock cars a plate. The van has one in both. Compare E019: the plate style number is 3 on the copy and 0 on the stock car.
- **Black square on the side:** sedan and SUV copies (rear wing) and the van copy (side) show a small black square where the stock car has a closed cover, probably the fuel flap. Small dark spots also appear on the front bumper of some Vitello copies (`sj42`, `sj51`, `sd11`, `wh21`), at the first, second or third car of a run, and not on the same car every time. So it is chance, not the copying; probably a missing cover as part of the random wear.

**Second runs, 23 December** (`tpsed2 tpsuv2 tppic2 tpvan2 tpbik2 tptru2`): all six pass every step again. Hips and head lie within 2 mm of the first run on every type. The copy of the Mule has the box body, the balloon figure and the blue sacks again, the stock one a flatbed with timber.

**Follow-up, 23 December (`sq11` sedan, `sq12` van, `sq13` SUV; the cure of E031 is on by default now):** is the black square a missing texture? **Prediction, written before the runs:** yes; with the textures requested, square and dark spots are gone and the copies look like the stock cars.

**`sq11`, `sq12`, `sq13`, 23 December: as predicted.** Sedan, van and SUV copies have closed sides, badges and lettering in place, no black square and no dark spots. So the squares were missing textures (MAT-005), not wear; the guess under the first runs was wrong. The empty plate holder stays: it doesn't depend on the textures (E019).
