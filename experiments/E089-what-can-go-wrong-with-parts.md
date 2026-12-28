# E089: what can go wrong when parts are added

28 December 2026, build 1.0.2.1. Asked for by the user: possible problems when new parts are added to the workshop, to the game's own cars and to imported cars. Sources: our own experiments, and reported faults of 18 public projects (collected by the Gemini worker, the ones used here checked at their source).

**Marks:** *guarded* = a tool or the mod stops it or warns; *tested* = seen in the game to be harmless or handled; *open* = not tested.

## Tests, limits written before the runs

Cars: Furai and i8 from `startup-garage`; test saves only; parts put on by the game's own call unless "workshop" is written.

| Test | Runs | Passed | Failed |
|---|---|---|---|
| A. All own parts of a car on at once, then each one off and on again | `ra1` i8, `ra2` Furai | every part has its slot, none takes another one off, none pokes through body or wheels in the pictures | a part drops another, or shows through |
| B. Smallest and largest stock rim | `rb1` i8, `rb2` Furai | wheel stays in the arch as with the stock rim, car's height the same, no exception | tyre through the body, car sinks or floats |
| C. Own parts from 80 m | `rc1`, both cars | parts seen, in the car's colours | gone or black |
| D. A save with own parts, loaded with a set in which one part is missing | `rd1`, `rd2` | car stays in the garage, the other parts stay | car gone, crash |
| E. The same part bought twice in the workshop | `re1` | second time costs nothing or is refused | paid twice |
| F. Everything that needs an own part on a stock car: record loaded anew, traffic, Vitello owned before, two mods on one list | none | waits for the user's word on E080 | |

Added before the first run:

- **A** is one list for each car: every own part on, then each slot emptied and filled again.
- **B** became four runs: `rb1`, `rb2` i8 with the smallest and the largest rim, `rb3`, `rb4` the Furai. Each takes the same pictures before and after the change.
- **D** needs a bought car with an own part first (`rd0`, the i8 with "Track Wing"). `rd1` and `rd2` load its save with a set that no longer knows this part (`startup-gd`, the same set without the part's line), `rd3` with the whole set as a control. E078 (`by9`) already saw it once on the Furai: car kept, part gone.
- **G. Two cars of the same donor loaded together** (new, found while looking for the cause of the stripes, E087): tested by `pw16` to `pw21`, `pi1`, `pi2`.
- **E** is half answered by older pictures of `sh28h` (E085): our livery, once taken off, is "Not owned" again and costs the full $5,005 a second time (857,995 before, 852,990 after); while it is on, the page says "Applied" and offers no *Buy*. `re1` is therefore the control with a stock sticker: bought, *Enter* pressed again, taken off, bought again. Passed: ours behaves like the stock one.

## Results

- **B passed** (`rb1` to `rb4`): smallest rim `3ecc3497` and largest `30f7ca29` on both cars. The tyre's outer size, the car's height and the place in the arch stay the same, only the tyre's wall gets thicker or thinner.
- **E passed** (`re1`, stock sticker "Bay Shore" on the Furai): 80 paid; *Enter* pressed again while it is on: nothing, no money; taken off for 50; "Not owned" again and 80 a second time. Our own livery behaves the same (`sh28h`).
- **A, first part** (`ra1`, `ra2`): each step gave the slot the part that was asked for and nothing else changed. At most 9 steps fit into one view, so the end of both lists wasn't reached: repeated as `ra3` to `ra5`.
- **C, first try void for the i8** (`rc1`): the list put both cars' wings on both cars, so the i8 wore the Furai's wing, floating behind it. Repeated with own parts only (`ra3`, `ra5`).
- **New, I. The game doesn't check whether a part belongs to the car** (`gd1`, `rc1`): the call puts any part on any car, where its own car would have it. The workshop offers only the car's own list, so this concerns mods and test scripts.
- **New, H. The game's own windscreen stickers are sold for the Furai, paid, and don't show** (`re1`). Control: the stock Vitello (`ks1`), then the i8 (`ks2`), and the Furai once more with other stickers and sunstrips (`ks3`). Read beforehand (`panes.py`): on stock cars a window's corners carry the window's number in the first byte of channel 24 (windscreen 93, 94; side windows 101 to 107), on ours it is 0.
- **D void at first** (`rd0` to `rd3` didn't start: the save folder must be given with its full path); repeated under the same names.
- **A passed.** `ra3`, `ra4` (i8: wing, splitter, canards, diffuser or skirts, roof scoop, five at once) and `ra5` (Furai: flap, splitter, canards, livery): every part has its slot, each was taken off and put on again while the others stayed, and nothing pokes through body or wheels in the pictures. The pale plates at the ends of the i8's "Track Wing" are that wing's own surface, the same on both sides.
- **C passed** (`ra3`, `ra5`): wings, splitters, canards and livery are there at 22, 45 and 80 m, in the car's colours.
- **D passed.** `rd0`: i8 and "Track Wing" bought (136,500 and 2,400) and saved. `rd1`, `rd2`: the same save, but the set no longer has the wing's row: the car stands in its garage, all five cars are there, only the wing is missing, no exception. `rd3`, the control with the whole set: car and wing.

### H. Windscreen stickers: read, and predicted before the runs

Stock windscreens (Vitello, Deviant, Emerus; corners fitted to their place on the car, worst error under 0.7 % of the picture): the left half carries number 93, the right half 94 (rear window 97, 98) in the first byte of channel 24. Channel 30 is the livery's view from above, unbroken. Channel 31 is a picture of the windscreen alone: middle at 0.25, upper edge at 0.01, one scale for both directions, as large as fits into 0.5 x 0.24. Our glass has number 0 and no place on either (0, 1).

| Run | Set | Prediction |
|---|---|---|
| `ks1` | stock Vitello | stickers show |
| `ks2`, `ks3` | i8, Furai as they are | no sticker shows |
| `ks4`, `ks5` | Furai, i8 with number and places written into the finished files (`startup-ks`) | stickers show at the upper edge |

If `ks1` shows none, the test can't tell anything. If `ks4` shows none, the cause is another one.

- `ks1` (Vitello): lettering and white sunstrip show at the upper edge. `ks2`, `ks3` (i8, Furai as they are): nothing shows. As predicted.
- `ks4` (Furai), `ks5` (i8) with number and places: **the prediction was wrong, no sticker shows.** Something did change on the Furai: from the first sticker on, the glass reflects sharply, which it doesn't without the change. So the glass now belongs to the sticker's layer, but its colour is missing.
- Second change, before its runs: the other three bytes of channel 24. Stock glass has 255 in the last two (and 13 at the upper edge to 255 further down in the second one); ours has 0, 0, 60. `ks6` (Furai), `ks7` (i8): all three at 255. At most three changes; after that it stays a known limit.
- `ks6` (Furai), `ks7` (i8), all three bytes at 255: **lettering, black, faded and white strips show on both cars,** at the upper edge, readable the right way round, as on the Vitello. Now a tool: `glassmarks.py` (WOR-007); `newcar.sh` and `cars.sh` call it, `checkcar.py` warns without it.
- Before it goes into the play set: `ks8` with the new glass and `ks9` with the old one, both cars with a sticker, in daylight, from the driver's seat, and after a crash. Passed: the glass is as clear as before and still breaks.
- `ks8`, `ks9`: from outside, from the driver's seat and at 22 m the new glass looks like the old one, and the lettering shows only with the new one. **Not judged: breaking.** The push lasted 5 seconds and no window broke with either glass. Earlier copies of the Vitello with other values in channels 24, 30 and 31 broke as usual (E029, `gl21`), so nothing speaks against it; `ks10` pushes for 9 seconds as `i8crash` did, where windows broke.
- `ks10` (new glass, both cars, 9 seconds): **windows break on both cars, the windscreens too,** saves unchanged. With that the new windscreens passed and are in the play set (`startup-garage`, file for file the tested one).
- **Seen beside it, not solved:** after these crashes (`ks8`, `ks9`, `ks10`) thin black strips stand up from the i8's nose, with a splitter on none of them. They come with the old glass (`ks9`) as well, so the windscreens aren't the cause; `gd1`, a milder crash, shows none. Which piece of the i8's own nose tears isn't known. Only to be seen, no exception (DAM-012, `OPEN.md`).
- **Final set, loaded twice in a row:** `ev1`, `ev2` (copy of the garage save: i8 and Furai both there both times), `ev3`, `ev4` (the save of `rd0`: i8 with "Track Wing", car and wing there both times). No exception, own saves and `packs.rpf` unchanged.
