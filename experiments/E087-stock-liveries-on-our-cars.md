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

## Measuring, 28 December, allowed by the user

Before any further change the game is only watched. Known from the files: each of the 22 designs' pictures is a mask of its own, and all designs share one more picture, `790e7ae74f998cd9`. The mod writes, twice a second, for these pictures: is there a request that holds it, how it is asked for (wanted, granted, group), is it loaded and at which size (`PHOENIX_PICTURE_WATCH`, `vfs-port/stage3/textures.rs`).

- **Runs:** `pw2` to `pw6` with the Furai, `pw7` and `pw8` with the stock Vitello, set `startup-garage`, page "Customizable Liveries", seven designs one after another. (`pw1` doesn't count: its set was refused by the loader, E080.)
- **Fault:** a design without its pattern. The fault came in 7 of 13 starts, so five runs miss it with a chance of about 2 %.
- **Reading, written before the runs:**

| Seen on a bad design, not on good ones | Then the cause is | Change to try |
|---|---|---|
| picture not loaded when the design goes on, but later | the game doesn't wait for our cars | answer the game's question for the car's request with ours (E031) |
| loaded, then dropped | the request fades | renew it all the time |
| never asked for | the part's list isn't used for our cars | ask for it when the design goes on |
| loaded all the time, body wrong | the body isn't told | put the design on again once the picture is there |

### What the first runs corrected

- **The 22 pictures above were the wrong ones.** They belong to two lists of whole liveries. So tries 1 and 2 asked for pictures no stripe uses, and say nothing about the designs' own pictures.
- **What a design is:** the workshop puts it into a second livery slot, `46268fee`, while the first one, `805d8f10`, gets `0f356a32`. The part's look points to a record in the car's own `vehicleinfostr` file (kind `b07176ab`, 48 of them), and that names the shared picture `790e7ae74f998cd9` and a mask: Twin, Wide and Side Stripe `11dcb5dbb571ad52`, Luxury Stripe `343580d6f5d133c6`, Futurist `e0829072676fc746`, Spacecraft `64e932f9f276333b`. In all there are 20 pictures; from `pw8` on these are watched.
- **None of the 20 is in the list of pictures the mod asks for,** because `texturelist.py` reads only model files.
- `pw2` to `pw5`: all designs right. **`pw6`: Futurist all black.** The watch list was still the wrong one, so these five give only the pictures.
- `pw7`, `pw8`, stock Vitello: all right. With the right list `pw8` shows the mask is asked for the moment its design goes on, at full detail (wanted 3, granted 3, group 3), and dropped a few seconds after the design is taken off.
- **Further runs** `pw9` on: Furai with the right list, until a bad design is caught; same reading table.

### Result: a black design is one whose mask was never asked for

| Run, Furai | Designs all black | Their masks in the log |
|---|---|---|
| `pw9`, `pw12` | none | all asked for, at full detail |
| `pw10` | Twin Stripe, Spacecraft | Spacecraft's never asked for; of Twin Stripe's two only one, which the next design uses too |
| `pw11` | Twin Stripe, Wide Stripe, Futurist | none of them asked for |

That is the third row of the table: the part's look isn't used for our car. Read in the game's code, from the paint backwards:

1. A paint layer asks for its mask only if it has a picture name (+0xa1b7a0). With no name at all the check "are my pictures there" says yes (+0x5002ca0), so the car is painted without a mask: all in the stripe's colour.
2. The name comes from the look's record (+0xd89ef0). Without a record the look's own field is used, and that is empty.
3. The record is searched by name in one table of all records of the kind (+0x49890, table at +0x85681b0). The search halves the sorted table and takes **the first entry with that name it hits. If that one isn't marked as loaded (+0x19), it counts as none;** the search doesn't look at its neighbours.

The Vitello, the Furai and the i8 each bring these 48 records in their `vehicleinfostr` file, **under the same names**. So the explanation is: the search hits the copy of a car that isn't loaded. Which copy it hits depends on the order the files were registered in, which would explain why it differs from start to start and stays within a run.

**Prediction, written before the runs** `pw13` to `pw15` (Furai; `PHOENIX_LOOK_SKINS`, `phoenix77gt/drive/skins.rs`, only reads): the log says for each name which copies exist, which are loaded and which one the search hits. Every design whose hit isn't loaded is black, every other one is right. One design that contradicts this refutes the explanation. Names: Twin `9811866b`, Wide `6ec873ee`, Side `61fdd1a8`, Luxury `50b34501`, Futurist `7694de07`, Spacecraft `e80c9288`.

### The prediction was wrong in one point, and that led to the cause

`pw13`: Twin, Wide, Side and Luxury Stripe black, `pw14`: Twin, Side, Luxury and Spacecraft black; again exactly the designs whose masks were never asked for. But the table never holds two entries of one name at that moment, and none that isn't loaded. It holds 1,000 to 1,500 records and changes all the time, because each file brings its own when it is loaded and takes them along when it is unloaded. So the fault isn't in the search but in how records come and go:

- **Adding** (+0xa793a0) appends an entry {data, loaded, name} and doesn't look whether the name is there already.
- **Removing** (+0xed14d0) gets the record that goes, but looks for its entry **by name** and takes out the one it hits. If another car's file with the same name is loaded, that can be the other car's entry.
- **What stays** is an entry that points into the unloaded file. The design has no mask then, and a pointer into freed memory is also a possible crash.

The game's own cars never share such names, so the fault never shows there. It hits every add-on that carries its donor's records under their old names. Of the kinds of records in our files only this one is shared: 48 names for the Furai and the i8 with the Vitello, 33 for the Phoenix GT with its donor. The program has 93 kinds of records with the same code.

**Second prediction, for `pw15`:** the log names for each of the 48 names in which file its data lies (`known` in `skins.rs`). All names of right designs lie in one file, those of black designs in another one, or they are missing.

**`pw15`: confirmed, six of six.** While two cars' files were loaded, and still after one was gone, the 48 names were spread over two places in memory, 20 in one and 28 in the other:

| Design | Data lies in file | Predicted | Seen |
|---|---|---|---|
| Twin, Luxury, Futurist | 0 | right | right |
| Wide, Side, Spacecraft | 1 | black | black |

So the cause is known, and it isn't one of the four rows of the reading table alone: the masks are never asked for, because the entry was taken out for the wrong car. In all, 6 of the 12 measuring runs with the Furai showed the fault (`pw6`, `pw10`, `pw11`, `pw13`, `pw14`, `pw15`).

## Third change: take out the right entry

The loader (`vfs-port/stage3/twins.rs`) stands in front of the game's removal. If two or more entries have the name, it takes out the one whose data is the record that goes. With one entry the game's own function runs. No archive, no file and no other table is changed; `PHOENIX_TWINS=0` leaves everything to the game. Four tests; the start of the function is compared with 1.0.2.1's.

**Limits, written before the runs**

| | Passed | Failed |
|---|---|---|
| `pw16` to `pw21`, Furai | all six designs right in all six starts, and the log shows entries that the game would have taken out wrongly | one black design |
| `pi1`, `pi2`, i8 | the same | the same |
| respray, Factory Livery, dents, one run each | as before | anything else |

This counts as the first change of this round (two more would be allowed), and as the third in all.

**Results** (the log line counts what the correction did; it is silent if two entries of one name never met):

| Run | Designs | Entries taken out | Of these the game would have taken the other car's |
|---|---|---|---|
| `pw16`, Furai | all six right | 144 | 83 |
| `pw17`, Furai | all six right | 48 | 24 |
| `pw18`, Furai | all six right | 0 | 0 (the two files were never loaded together, so this start proves only that nothing got worse) |
| `pw19`, `pw20`, Furai | all six right | 0 | 0 (as `pw18`) |
| `pw21`, Furai | all six right | 48 | 31 |
| `pi1`, i8 | all six right | 0 | 0 (as `pw18`) |
| `pi2`, i8 | all six right | 48 | 20 |

**Passed:** 8 of 8 starts right, against 6 of 12 without the correction, and all four masks asked for in each. Only the four starts with entries taken out (`pw16`, `pw17`, `pw21`, `pi2`) really tried the correction; in each of them the game would have taken 20 to 83 entries of another car.

`gr1` (respray page, Furai): two paints bought for 475 and 6,800, both show; the game would have taken 49 wrong entries. `gd1` (whole livery `5724d355` plus Factory Livery, both cars): shows near, at 80 m and during the crash; i8 dented at the front with the livery on. **Not seen:** the Furai's dents, because a traffic cone stood in front of that camera; `gd2` repeats it. **By the way:** the test put the Furai's livery on the i8 as well. The game doesn't check whether a part belongs to the car: the windscreen writing floated in front of the i8's glass (E089).

`gd2`: the Furai against the crates, Factory Livery on: nose and front wing dented, the number on the wing bends with the metal, as before. **All limits of the third change are met.**
