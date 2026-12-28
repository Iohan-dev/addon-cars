# E082: why a splitter of our own flies apart in a hard crash

- **Seen:** i8 with GT wing and race splitter, hard crash `ic2` (engine health 0.295, two parts off): long black strips from the front to a point in the air. Not in the milder `ic1` (0.645, one part off), and not on the i8 without parts (`i8crash`, 0.333, three parts off).
- **Guesses and how each was tested, without the game:**

| Guess | Test | Result |
|---|---|---|
| triangles of the body hang on two damage bodies, one of which breaks off | count them in all three files | none in the i8 and the Furai; the stock Vitello has some, only in its suspension. **No** |
| corners of the part lie outside its cage | distance to the cage | 0 cm for both splitters. **No** |
| the corners name other cells than a stock part's | compare the first number of each corner's damage record | a stock splitter names cells 57 to 59, ours 0 to 2. **Yes** |

- **First fix (own fault, but not the cause of the strips):** a part's file has a small cage of its own, numbered from 0, but its corners name the cells of the **car's** cage: 57 to 59 are the Vitello's front bumper, 60 to 62 the rear one (DAM-011). `addparts.py` wrote the small numbers, and 0 to 2 are cells of the chassis. For parts on the chassis both numberings agree, so the Furai's wing never showed it. `addparts.py` now adds the first cell of the car's body and checks each corner against the car's cage; on the faulty set the check gives 3.96, 3.85 and 1.22 m for the two splitters and the diffuser.
- **Limits, written before the runs** `ic3`, `ic4` (race splitter, diffuser, GT wing) and `ic5` (street splitter), hard crash with at least 0.5 engine health lost, beside a stock Vitello wearing the same parts:

| Passed | Failed |
|---|---|
| no strips; the splitter dents and comes off, like the car around it; no exception | strips, or the splitter stays in the air where the bumper was |

## Results of the first fix: failed

Strips in `ic3` (i8 and Vitello) and `ic5`. The pictures show them only on the splitter that has come **off**: both ends lie rightly on the ground, the middle is pulled to a point in the air.

## Splitting the question

Each run a hard crash of the i8 and a stock Vitello, both with the test splitter; engine health 0.0 to 0.4 afterwards.

| Runs | Splitter | Strips |
|---|---|---|
| `sc1`, `sc2` | the game's own | none; the loose bumper with it is whole |
| `va1`, `va2` | the game's own shape, written by our tool | `va1` yes; `va2` splitter not to be seen |
| `vb1` | our race shape without its middle | none |
| `xa1`, `xa2` | our file, but all values per corner taken from the stock part | none; `xa1` shows both halves lying apart |
| `xb1` | the stock file with our constants in vertex streams 12 to 15 | yes |
| `ya1` | the stock file with our constants in streams 12 and 13 only | none |
| `yb1` | the stock file with 0 in streams 14 and 15 (channels 30 and 31) | **yes, both cars** |

- **Cause:** a bumper tears in the middle, and its splitter with it. Channel 31 of each corner is a place on a map of the bumper, for the splitter a straight projection from above (0.133 per metre across, 0.129 along; middle error 0.004). It says along which line the mesh parts. We wrote 0 for all corners, so the triangles between the halves stayed and were drawn out.
- **Fix:** `addparts.py` carries channels 30 and 31 over from the stock part it follows (nearest corner, plus the slope of the projection). A diffuser has its upper and lower side at two places of the map; all corners take one, so that no triangle runs across.
- **Limits** for `id1`, `id2` (race splitter, diffuser) and `id3` (street splitter): as above.

## Results of the second fix: better, not passed

- `id1`, `id3`: no strips on either car; in `id3` the loose street splitter lies whole beside the i8.
- `id2`: the race splitter breaks into halves, but a few triangles between them are still drawn out. **Failed.**
- **Why:** the splitter tears at the borders of the cage's three cells. In the stock part a neat strip of 12 cm lies across each border (x -1.43 to -1.29 and -0.68 to -0.55 from the joint), and the tear map hides just that strip. Our triangles reach across the border elsewhere: 172 of 1,822 in the race splitter, 24 of 690 in the street splitter, 40 of 500 in the diffuser. This also explains `vb1`: without its middle, no triangle crossed a border.
- **Third fix:** `addparts.py` cuts the shape exactly at the borders and gives each side corners of its own, so no triangle hangs on two cells. Area before and after is equal (2.2558 m2), corners stay within 0.4 mm. A new check refuses parts that have such triangles; it fails on the set before.
- **Limits** for `ie1b`, `ie2b`, `ie3b` (race splitter) and `ie4b` (street splitter): as above. This is the last try without asking.

## Results of the third fix: failed

Eight hard crashes of the i8 (engine health 0 to 0.24 afterwards) and of a stock Vitello with the same part, all without an exception. Judged on enlarged pictures; on the small sheets I had first counted `ie4b` and `ig2` as clean.

| Runs | Parts | i8 | Vitello |
|---|---|---|---|
| `ie1b` | race splitter, diffuser | **black wedge from the ground to a point in the air**, six parts off | no strip |
| `ie2b` | race splitter, diffuser | **torn pieces with frayed edges**, no long strip | no strip |
| `ie3b` | race splitter, GT wing | none to be seen | no strip |
| `ie4b` | street splitter | **long black strips up the wall** during the crash, gone in the last picture | no strip |
| `ig1` | race splitter alone (a measurement, no new fix) | none; the splitter is still on the car | no strip |
| `ig2` | race splitter alone (the same) | **thin wedge**, as in `ie1b` | no strip |
| `ig3`, `ig4` | diffuser alone (the same) | none | no strip (the last picture of `ig4` is black) |

- **Failed:** with a splitter on, four of the i8's six crashes show it torn. The strips are thinner than before the fixes, no more.
- **It is the front splitter,** both of ours, not the diffuser. In a frontal crash the rear bumper seldom comes off, though, so the diffuser isn't proven good.
- On the Vitello our splitter mostly stays on the car in these crashes, so its clean pictures say little.
- The thin line in the Vitello's picture of `ig4` is a braided cable of the airport.
- **Open guess:** a cell itself is torn, not only its borders, and the game hides the torn place by the map. In a stock part the mesh and the map fit each other there; ours only follow the map.
- Three fixes are used up. A fourth waits for the user's word. The fault is only to be seen, and only after the splitter has been torn off.

## Fourth try, allowed by the user on 27 December: on the chassis

- **Idea:** not another repair of the tear map but another carrier. The i8's and the Furai's own nose hang on the chassis and never come off, so a splitter that hangs on the bumper is torn from a car that keeps its nose. With `base = "vitello_spoiler_01"` a part takes joint, damage cage and files from a stock part on the chassis; slot, shops, features and price item still follow the stock splitter.
- **Limits, written before the runs** (set `startup-i8g`): `qc1`, `qc2`, `qc3` race splitter, `qc4`, `qc5`, `qc6` street splitter, `qc7`, `qc8` diffuser; hard crash with at least 0.5 engine health lost; judged on enlarged pictures.

| Passed | Failed |
|---|---|
| no strips in all eight; the part dents with the nose or tail; no exception | any strip, or a part left in the air. Then no fifth try: these parts leave the shop |

## Result of the fourth try: passed

| Runs | Part | Engine health afterwards | Strips on enlarged pictures |
|---|---|---|---|
| `qc1`, `qc2`, `qc3` | race splitter | 0.48, 0.26, 0.38 | none |
| `qc4`, `qc5`, `qc6` | street splitter | 0.30, 0.26, 0.49 | none |
| `qc7`, `qc8` | diffuser | 0.42, 0.24 | none |

- The nose is dented each time and the splitter stays with it. No exception, saves and `packs.rpf` unchanged.
- **Limits of this result:** all eight crashes are frontal, so the diffuser was never hit itself, and the last picture shows the car from the front right, with the outermost tip of the nose cut off in some.
- **So:** a part belongs on the body that really carries it in the finished car. For an add-on whose nose hangs on the chassis that is a base on the chassis, not the donor's bumper.
