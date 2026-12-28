# E087: do the game's own liveries show on our cars?

28 December 2026, build 1.0.2.1.

- **Known from the files:** a livery part has no shape, only a Feature (its look). The picture is laid over the body by channel 30 of each corner, wraps by channels 29 and 31. On the Vitello 93 % of the corners lie on the picture; on the i8 and the Furai all are 0. The workshop still lists the 50 liveries for both, because the list comes from the donor.
- **Question 1 (control):** does a stock livery show on the Vitello and not on the i8? Livery `2cd5a6dd` in slot `livery` (805d8f10), put on by the test. Runs `lc1`, `lc2`, set `startup-i8g`.

| Expected | Otherwise |
|---|---|
| picture on the Vitello, i8 unchanged | shows on the i8: the reading of the files is wrong, and this experiment ends. Not on the Vitello either: the test puts it on in the wrong way |

- **Idea for the fix:** `tools/liverymap.py` gives each painted corner the picture place of the nearest point of the Vitello's body that faces the same way.

| Passed, both runs | Failed |
|---|---|
| three stock liveries and one wrap show on i8 and Furai, close up and from 80 m; both sides; no smeared triangles larger than a hand; respray and dents as before | nothing shows, or torn pictures after 3 tries. Then the liveries leave our cars' lists |

The idea to look at how liveries lie on a body comes from the description of CarsVIMod (Lqpv); all rights reserved there, so only the fact is used.

## Results

- **Question 1, `lc1` and `lc2`: as expected.** The Vitello wears the picture (sides, nose, roof), the i8 with the same part looks exactly as before. So the reading of the files is right.
- **The fix became simpler than planned:** `tools/liverymap.py` lays plain views from above, both sides, front and rear onto the picture instead of copying the Vitello's places, because both our bodies differ too much from it. Corners at a seam are made twice, and the compiler's thinning keeps the two apart (`forge-linux/patches/livery-seams.patch`).
- **Runs for the fix,** set `startup-both`, i8 and Furai in the same run, each livery put on by the test, views: test corner, left, right, top, rear, 80 m:

| Runs | Part |
|---|---|
| `lv1`, `lv2` | livery `2cd5a6dd` |
| `lv3` | livery `5724d355` |
| `lv4` | livery `353448b5` |
| `lv5`, `lv6` | wrap from the slot `body_kit` |

## First try: fitted, but invisible

- `lv1`: livery `2cd5a6dd` sits in its slot on i8 and Furai, and nothing shows on either. `lv5`: the wrap was refused by all three cars, the stock Vitello too, so that run says nothing about wraps.
- **What it is not** (one change per run, livery `2cd5a6dd` put on by the test):

| Run | Car | Livery | So it isn't |
|---|---|---|---|
| `ldg1` | i8, red byte of the corner colour 0 as on the Vitello | invisible | the red byte |
| `ldg2` | the same, and channel 29 = channel 30 | invisible | channel 29 |
| `ldg3` | Vitello first, then the i8 in the same run | Vitello yes, i8 no | the loading of the picture |
| `ldg4` | the unchanged Vitello under a new name (`vitctrl`) | **shows** | being an added car |
| `ldg5` | the i8's body in the set of `vitctrl` | invisible | the records: **the cause is in the body file** |
| `ldg6` | the Vitello's body in the i8's set | **shows** | the i8's records, seen from the other side |
| `ldg7` | i8, paint at the first material numbers | invisible | the order of the materials |
| `ldgb`, `ldgc` | both cars with the pictures of the Vitello's largest paint material (1 instead of 0) | invisible; the relief of small parts lies over the whole body | the material's pictures. Material 0 was right for a body |
| `ldg9` | `vitctrl`, every paint corner with our constant values in channels 24, 25 and 29 | **gone** | so it is one of these values |
| `ldw1` | `vitctrl`, only the red byte of channel 24 | shows | the red byte |
| `ldw2` | `vitctrl`, only the part number (0 everywhere) | shows | the part number |
| `ldw3` | `vitctrl`, only channel 25 | **gone** | **the cause** |

- A mistake on the way: the pictures of the paint had been called alike because their names were compared, and the names are empty texts; the numbers beside them differ. Found by looking at the raw record, and then ruled out by `ldgb`.
- `ldga` stopped while loading: two materials may not share one table of pictures.

## The cause: a panel number

The last byte of channel 25 (the second colour) names the panel a corner belongs to. On the Vitello, Deviant, Emerus and Asterope 2 the numbers mean the same places:

| Number | Panel |
|---|---|
| 0, 1 | front lid, left and right half |
| 6, 7 | rear lid |
| 12 to 17 | front bumper |
| 18 to 20 | rear bumper |
| 24, 25 / 32, 33 | left / right door, upper and lower part |
| 50 to 57 | roof |
| 58, 60 | sills |
| 71 to 82 | rear quarters and rear end |
| 83 / 87 | left / right front wing |
| 91, 92 | mirrors |
| **63** | **none: 99 % of trim, cabin and engine, and every hidden side of a painted panel** |

Vehicle Forge writes the constant 64, 128, 255, 63 on every painted corner, so no car made with it can wear a livery.

## Second try: with panel numbers

The compiler now writes a panel number on every painted corner that has a place on the picture, chosen by the view it lies in (left 25, top 53, right 33, rear 75, nose 13), and keeps 63 for corners without a place (`vfs-port/forge-linux/patches/livery-panels.patch`). `checkcar.py` warns when a car has places but no numbers.

| Run | Panel numbers | Livery `2cd5a6dd` on i8 and Furai |
|---|---|---|
| `ldx1` | by view | **shows** near and from 80 m, lettering the right way round on both sides, no smeared triangles seen |
| `ldx2` | 25 everywhere | shows the same on every side |

So for this livery the number only switches it on or off. Whether other game functions read the panel itself is not known, therefore the numbers follow the views and not one constant.

**Three stock liveries on both cars**, seen near from five sides and from 80 m, no exception:

| Run | Livery | Seen |
|---|---|---|
| `lv2` (repeats `ldx1`) | `2cd5a6dd`, dark with lettering | whole body, lettering the right way round |
| `lv3` | `5724d355`, bright cartoon pattern | whole body; no smeared areas. On the Furai's side vents a few stripes 1 to 2 cm wide come from the top view: their faces look up |
| `lv4` | `353448b5`, yellow and pink | whole body, no seams seen |

What stays plain is not body paint: the i8's black roof, bonnet panel and bumper parts, the Furai's carbon and rear wing.

**Known limit: coarser than on stock cars.** `lvv` (`5724d355` on the stock Vitello and the i8 in one run): sharp on the Vitello, on the i8 single pixels show up close, some areas more than others, and it doesn't sharpen while the car stands. The unchanged copy of the Vitello under a new name (`ldg4`) is coarser than the stock car (`ldg3`) as well: the small lettering can't be read. So it isn't our body but the open question of E031 (the game gives added cars a coarser version of its own pictures), closed there after three tries. At 80 m the livery looks clean (`lv3`; no stock car beside it). Our own race livery carries its picture itself and is sharp.

**With the finished set** (`startup-garage`, numbers from the compiler): `lg1` shows `5724d355` on both cars near, from 80 m, and after a hard crash; the picture stays on the dented panels, no exception.

## Open fault: the workshop's stripes on the Furai

The liveries above are whole ones, put on by the test. The workshop's page "Customizable Liveries" sells designs of stripes instead. On the Furai they are **unreliable**: in some starts one or more designs show without their pattern, the whole car in the stripe's colour or left in its own. Which designs differs from start to start; within a run it stays. Looked at in the workshop's preview, one design after another, not all designs in every run:

| Car | Runs right | Runs with a fault |
|---|---|---|
| Furai | `sh28a`, `sh28d`, `sh28m`, `sh28n`, `sh28o` | `sh28h`, `sh28k`, `sh28p`, `sh28q`, `sh28v` |
| stock Vitello | `sh28r`, `sh28s`, `sh28t`, `sh28u` | none |
| i8 | 1 run, one design | none |

- **What it is not:** the order of buying and taking off our own livery (`sh28k` has the fault from the first moment); the place of our livery in the sticker slot (`sh28n` is right with the same set).
- **Try 1, the 22 pictures of the designs asked for beforehand** (runs `sh28o`, `sh28p`, `sh28q`, limit: all designs right in all three): failed, `sh28p` and `sh28q` are wrong.
- **Try 2, the same at full detail from the start** (`PHOENIX_TEXTURE_LEVEL=3`, runs `sh28w`, `sh28x`, `sh28y`, same limit): failed. `sh28w` shows no fault, `sh28x` leaves "Spacecraft" plain, `sh28y` paints five designs in one colour.
- **Guess, not tested:** the design's picture reads as empty on some starts. The cause isn't known. Both tries are taken out again; a third needs a look at how the game hands the design's picture to the material, not another change on suspicion.
