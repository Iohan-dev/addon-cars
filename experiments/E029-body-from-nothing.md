# E029: can a body made from nothing be built with the recorded rules alone?

- **Question (Phase 4, foreign bodies):** do the rules in `RULES.md` hold for a body that has nothing in common with a stock car or the Furai? The Furai was fitted by hand and by trial; this body is not.
- **Method:** `tools/testbody.py` writes a primitive car of flat 6 cm grids, about 15,000 vertices, sized after the Vitello's joints: body, two doors, two lids, six panes, sixteen lamps, seats, steering wheel, empties for hinges and seats. `tools/newcar.py` turns it into a project; `kit/vfs-port/tools/lab/newcar.sh` runs the whole chain up to `checkcar.py`. No step is done by hand.
- **Control:** the stock Vitello in the same runs from `bx13` on. `bx11` and `bx12` have no control.

## First look, without predictions

`bx11` (day) and `bx12` (night), 23 December, one run each. **No prediction was written down before these two runs**, so they count as observations, not as tests:

- The car spawns, is entered, and the player sits, holds the wheel and sees ahead in first person.
- The game paints it. Both lids open; the driver's door turns by about 70 degrees when the player gets out. It carries the name from `car.toml`.
- Headlamps, high beam, running lights, tail lamps and the left rear indicator glow. Eight lamps set to no points at all did no visible harm.
- The brake lenses stay dark in the view `brake`. The stock Vitello shows no difference between that view and the tail lamps either, so the view may not switch the brake lamp on. Open.
- The compiler reports that all six panes have no breakable glass, and the roof lies 15 to 25 cm outside the donor's damage cage.
- `bx11` ended with a time-out in the drive step after the views `nose` and `hood`, which leave the player on foot. `bx12`, without them, passed.

## Predictions, written after `bx11` and `bx12` and before any result of `bx13` to `bx15` was seen

1. `bx13`: the body dents, but the roof, outside the cage, moves wrongly.
2. `bx13`: the windows of this build, without records of their own, do not break; the Vitello's in the same crash do.
3. `bx15`: the same body with the option `own_windows` (a record and crack map made for each new pane) breaks its windscreen like the Vitello.
4. `bx14`: under full braking from speed the brake lenses glow red.

## Results
`bx13`, 23 December. Both cars reached 25.0 m/s. They hit different things (the box car a pallet, the Vitello the hangar wall), so depths can't be compared, only what happened at all.

| Prediction | Outcome |
|---|---|
| 1. The body dents | **Right.** Left headlamp joint moved 50 cm, left wing 20 cm; the front and the lid are visibly bent |
| 1. The roof, outside the cage, moves wrongly | **Wrong.** It kept its place and shape in every picture. Being outside the cage by 15 to 25 cm did no visible harm in this crash; whether it can dent at all is open |
| 2. No window breaks, the Vitello's do | **Right.** The game's own answer for windows 0 to 9 after the crash: box car `1100001111`, all six intact; Vitello `0000000100`, one left. Rolling down and removing windows by script works on the box car: 0 and 1 go down and come up again |
| 4. Brake lenses glow | **Not judged by `bx14`.** The view `sprint` films the side. A new view `stop` films from behind during full braking: `bx16` |

## Second donor: the Phoenix

The same primitive body, sized after the Phoenix's joints (`testbody.py DIR phoenix`), stopped at registration: *startup catalog overflow*. Cause: every part group left out leaves a changed copy of the weights behind, and the compiler packs that table only for some donors. A Phoenix keeps its size when nothing is left out, which is why the first car of this project never showed it. Fix, `compact-when-omitting.patch`: pack only when the table overflows. A first version packed whenever something was left out; it changed the table of an already installed package, which the compiler then refuses. Kept as a rule: **a change to the compiler must leave the table of installed packages byte for byte as it was.**

Predictions, written before the first run of this car (`bp11` day, `bp12` night):

5. It spawns, seats the player at the wheel and drives like the box car on the Vitello, with no further change.
6. Both lids and both doors open; the lid over the engine is at the front here, and the prompt for it works.
7. The front indicators glow, because the Phoenix has lamps for them.

`bx15`, own window records, 23 December: **not judged.** The box car only brushed a lorry (body health 95 %, no joint moved more than 4 cm) and all panes stayed whole, which such a touch may not break on any car. The test is repeated with shots instead of a crash, `bx17` with own records and `bx18` without. Written before both: a pistol shot marks and breaks the windscreen in `bx17` and on the Vitello, and leaves no mark or a mark without a crack in `bx18`.

`checkcar.py` found one real difference before the first run: the build has no wheels record of its own, because `newcar.py` asked for it only on other donors. From E007 this should give giant brakes and right rims turned inside out. `bp11` runs the car as it is, to test that check on a second donor; `bp13` runs the same body with the record (`boxph2`). Written before both: the fault shows in `bp11` and is gone in `bp13`.

`bp11`, day, control the stock Phoenix, 23 December:

| Prediction | Outcome |
|---|---|
| 5. Spawns, seats the player, drives without a change | **Right.** Head and hips in the same place as in the stock Phoenix to the millimetre |
| 6. Lids and doors | **Right for both lids** (front lid up with the engine under it, rear lid up); in the crash both doors stay shut. Doors by hand not tested here |
| 7. Front indicators | open, night run `bp12` |
| Wheels fault without a wheels record | **Wrong.** Brakes and rims are normal. For the Phoenix and the Deviant the compiler scales the brakes and turns the right rims in the model files themselves (`effective_fit`), and refuses both ways at once. The rule is therefore: *one of the two ways*, not *always a wheels record*. `bp13` was dropped, the build with both is refused |

The front of the body crumples at the wall (front bumper joint 31 cm, the stock car 28 cm at a pallet) and the lid, left loose, stays on. The stock engine's intake sticks out of the lid by 10 cm: the engine is not left out with the body, so a low lid needs a hole, a scoop, or another donor.

`bp12`, Phoenix body at night, and `bx16`, Vitello body, both with the new view `stop` (full throttle to 25 m/s, full brakes from second 4; about 1.6 s of braking, one picture):

| Prediction | Outcome |
|---|---|
| 7. Front indicators on the Phoenix | **Right**, they flash amber |
| 4. Brake lenses | Phoenix body: **right**, both lenses blaze red while braking and are dark before and after, like the stock car's. Vitello body: **wrong**. The lenses glow all the time the car is driven, before, during and after braking |

Why: the Vitello has no left and right brake lamp but one strip in the middle, `brakelight_m`; it lit in the same picture on the stock car. The compiler knows only the names `brakelight_l` and `brakelight_r`, found no such joint, and left the lenses on the shell with a glow of its own that no lamp switches. The same holds for the daytime lamps (`drlight_lf`) and for the front indicators, which the Vitello calls `indicator_lm` and `indicator_rm`. This also answers the open point of the first look: the view `brake` does not brake, it only gives the order to a parked car.

Rule: **a lens must hang on a lamp joint the donor has.** `newcar.py --lamps` now moves such lenses to the donor's own joint (`edits.py rebind` with a box) and names lenses the donor has no lamp for. Built as `box3`; written before its run (`bx21`, night): brake lenses dark while accelerating and lit while braking; front indicators flash.

`bx21`, 23 December: **right on all three points.** Accelerating, only the tail lenses glow; in the picture taken while braking the brake lenses beside them light too, and go dark after. The front indicators flash amber on `indicator_lm`. The lenses show as rows of dots because the box lens is one flat grid with a glow point per vertex group; a real lens wants its shape filled (LAM-006).

Glass: in `bx17` the shots left no mark on the stock car either (as in E019), so nothing is judged; the crash at 25 m/s after them broke the Vitello's windscreen but no pane of the box car could be seen broken. The script call `BREAK_ENTITY_GLASS` replaces the shots: `bx19` with own records, `bx20` without. Written before both: the call breaks the panes of the Vitello and of `bx19`, not those of `bx20`.

`bx20` (box car without records of its own, crash and window state): box car body health 0.81, all windows whole; Vitello 0.90, windows 0 and 8 broken. `bx19` (with records, 0.82): all whole too. In `bx19` the Vitello was hit harder (0.49), so that pair alone proves nothing; but a Vitello with a lighter hit than either box car (`bx20`) already loses windows. **Records of its own are not enough to make a pane break in a crash**: prediction 3 is wrong as it stands. The call `BREAK_ENTITY_GLASS` did nothing on any car, so it is no test.

Next, on stock copies, to split the question. Written before the runs:

- `gl11`: Vitello without the table of records (`vitrbrk` of E021), beside `vitrdmg` as control. If the table decides, `vitrbrk` keeps all windows in a crash that breaks some of the control's.
- `gl12`: Vitello whose six records are made by our own writer from its own panes (`glass own` in `edits.py`), beside a plain copy. If our writer is at fault, its windows stay whole; if they break, the fault lies in the pane or the part of the box car.

The edit found a fault in the writer: a pane with a hollow outline stopped it. `own-glass.patch` now stores the notch as 0.

A difference found while the two runs were waiting: the panes of the box car lie at 0.53 to 0.97 m, those of the Vitello at 0.42 to 0.73 m. The box car's glass is therefore mostly above the damage cage, and up to 24 cm away from the collision parts of the windows, which keep the donor's place and shape. `testbody.py` now takes the height of belt and roof. `bx22`: box car `boxlow1` with belt 0.40 and roof 0.76 above the axles, so that glass and roof lie where the Vitello's do, own records as in `bx19`. Written before the run: **its windows break in the crash like the Vitello's.** If they do, the rule is that a pane must lie inside the donor's cage and near its collision part; if they stay whole, the pane's mesh is next.

`dm11` (E021, 23 December) already logged the window states after its crash, unread until now: `vitrbrk` `1100001111` at body health 0.85, `vitrdmg` `0000000100` at 0.63. This supports the first line above; `gl11` repeats it.

### Window results, 23 December

| Run | Car | Body health | Windows 0 to 9 after the crash | Prediction |
|---|---|---|---|---|
| `gl11` | `vitrbrk`, no table of records | 0.82 | `1100001111`, all whole | right; `dm11` showed the same, so seen twice |
| | `vitrdmg`, control | 0.82 | `0100000101`, three of six broken | |
| `gl12` | `vitgown`, records made by our writer | 0.80 | `1000000110`, three broken | our writer is **not** at fault |
| | `vitgctl`, plain copy | 0.84 | `0100001100`, three broken | |
| `bx22` | `boxlow1`, glass at the Vitello's height, own records | 0.82 | `1100001111`, all whole | **wrong**: height is not the reason |
| | stock Vitello | 0.61 | `0000000100` | |

So a record is needed, our records work, and the reason lies in the pane itself. What still differs is the vertex data: on stock glass the first byte of channel 24 is a number for the window (101 left, 105 right, 102 and 106 quarters, 93 and 94 windscreen, 63 rear), channel 25 ends in a small number (0 to 3), channels 26 and 29 to 31 carry values. The box car's panes have the part number in the last byte, as other surfaces have, and zeros elsewhere.

`gl21`: three Vitello copies whose panes get the box car's values: `vitgpan` channel 24, `vitgpbn` channel 25, `vitgpcn` channels 26 and 29 to 31. Written before the run: **the panes of `vitgpan` stay whole, the other two cars' break.**

`gl21`: **my prediction was wrong, but the cause is found.**

| Car | Changed on all panes | Body health | Windows after the crash |
|---|---|---|---|
| `vitgpan` | channel 24 | 0.90 | `0100000101`, broken as usual |
| `vitgpbn` | **channel 25** | 0.69, the hardest hit | `1100001111`, **all whole** |
| `vitgpcn` | channels 26, 29 to 31 | 0.76 | `0100000101`, broken as usual |

Channel 25 on stock glass is (255, 255, 0, n) with n = 0 on the outer skin of a pane, 1 on the inner skin 5 mm behind it, 2 and 3 on a second pair of skins of side windows that roll down. This holds for all 13 vehicles (`panes.py all`). The compiler writes other values there.

Next, written before the runs: `gl31` splits the channel on stock copies: `vitgqan` only the last byte wrong (63), `vitgqbn` only the first two wrong, `vitgqcn` all as stock but n = 0 on both skins. Prediction: only `vitgqan` keeps its windows. `bx23`: the low box car with (255, 255, 0, 0) on its panes. **Prediction: its windows break.**

`bx23`: **right, the box car's windows break.** After the crash the game reports `0100000111` (body health 0.61): left window and windscreen gone; the stock Vitello `0000000100` (0.59). Same car as `bx22` with nothing changed but channel 25 of the four panes.

Why the compiler wrote a wrong value: every channel it has no data for gets the value of the first vertex of the first donor surface (`pack_geometry`, `default`). On a painted surface that is harmless, on glass it is not. `own-glass.patch` now writes (255, 255, 0, 0) on panes. `bx24` repeats the crash with the first box car, built anew by the corrected compiler, nothing edited afterwards; prediction: windows break.

**What was wrong in the reasoning:** the records looked like the whole story because they are the only place that names a window. The pane's own vertices were never compared with stock glass until three guesses had failed. For any part that does nothing on a new body: compare *every* channel of its mesh with the stock part first.

`gl31`: **as predicted.** `vitgqan` (only the last byte wrong) keeps all windows at body health 0.85; `vitgqbn` (first two bytes wrong) `0000000100` at 0.67; `vitgqcn` (one skin number, 0, on every vertex) `0100000100` at 0.75. The skin number alone decides, and 0 everywhere is enough.

`bx24`: **right.** The first box car, built anew by the corrected compiler and not edited afterwards, loses three windows in the crash: `0100000111` at body health 0.87, the stock Vitello beside it `0100000101` at 0.88. With `bx23` that is the second box car whose glass breaks, and the first that needs no work by hand. The glass of the first box car sits high, above the damage cage, so the height does not matter.
