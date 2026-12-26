# E048: which level of detail does the game load for an add-on's textures?

24 December 2026, build 1.0.2.1. Follows E031, where three ways to make the textures sharp failed. This time the loader is measured first.

## Read before the runs

- A request (`0x2eaeb0`) is a record of 16 bytes behind the pointer at `0x98cc2c8`: a wanted and a granted level (0 = all detail, 4 = none) and the root of a tree of texture names (`0x98cc2d8`, 48 bytes per node, up to four names).
- Every texture has one object (`0x98cc2d0`), whoever asks for it. Bits 26 to 28 of its second word are the level being loaded. It leads to the loaded texture and a count of what is there (`0x2e7220`, `0x3e42ff0`).
- `0x5e6010` and `0x51ac2b0` change the level a holder asks for, after the request was made. So a car in view could ask for more than our plain request.

## Test

`PHOENIX_TEXTURE_LOG=1` lets the registration mod read these records once a second for every add-on's request and log what changed. Nothing is called and nothing written. Set `rt1`, only `vittia0` (a Vitello copy with live dials) and then the stock Vitello, twice in turns, the game's own first-person view. Both use the same textures, so the log shows their level while the copy is seen and while the stock car is seen.

**Predictions, written before the runs:** while only the copy is there most textures stay at a level above 0 or hold fewer details; when the stock car comes, the same objects go to level 0, and back later.

**Limits, written before the runs**

| | |
|---|---|
| Cause in the loader | the same texture has a better level or count with the stock car than with the copy, in both rounds of both runs |
| Cause elsewhere | the numbers are the same with both cars though the pictures differ: then the blur arises in the drawing, not in the loading |
| Doesn't count | no line for the copy, the dials look alike on both cars, or an exception |

## Read while `tx1` was running: the scale runs the other way

- A texture's object counts how many holders are granted each level. The level it works towards is the **highest** one with a holder (`0x4de7e10`), and the size of a level grows with its number (`0x3e42fc0`). So **0 is the coarsest version and 3 the finest**; E031 had read it the wrong way round.
- `0x2eaeb0` makes a request for the level in its third argument. Our mod gives 0. The program raises the level of its own requests later (`0x5e6010`, `0x51ac2b0`).
- First lines of `tx1`: our requests stand at wanted 0, granted 3, and textures that only we hold at level 0 with one step loaded, those also used by cars nearby at level 3 with four.

**So our own request asks for the coarse version.** Next, `tx3` and `tx4`: the same as `tx1`, with level 3 in the request (`PHOENIX_TEXTURE_LEVEL=3`), nothing else changed.

**Prediction, written before `tx3` and `tx4`:** the copy's textures reach level 3, and its printed dials are as sharp as the stock car's.

**Limits:** passed if the numbers on the copy's dial can be read like the stock car's in every round of both runs, and couldn't in `tx1`, `tx2`. Failed if the levels rise and the picture stays blurred, or the levels don't rise.

## Result of the first four runs

**`tx1`, `tx2` (level 0 as before):** beside the copy all 61 textures stay at level 0 with one step loaded, in both rounds of both runs. As soon as the player sits in the stock car the same objects go to level 3 (28 of them) and 1 (10); 23 have only one step. In the outside view the stock car asks for level 1. The copy's dial is blurred, the stock car's sharp.

**`tx3` (level 3 in the request):** the copy reaches the same levels as the stock car (28 at 3, 10 at 1, 23 at 0), and every number of its dial can be read, like the stock car's.

**Next, `tx5`, `tx6`:** the mod now does what the game does for its own cars: level 1 in the request, and level 3 by the game's own function (`0x51ac2b0`) while the player sits in that add-on. **Prediction, written before these runs:** first-person view sharp as in `tx3`, levels fall back to 1 after leaving the car, no exception.

## Result: solved

- **`tx4`** repeats `tx3`: the copy's dial can be read in both rounds, levels as on the stock car. Passed, 2 of 2 runs.
- **`tx5`, `tx6`** (final form): level 1 in the request, level 3 while the player sits in the add-on. In both rounds of both runs the copy's dial is as sharp as the stock car's. When the player has left for the stock car, the shared textures stand at level 1 (38) and 0 (23) until the game itself raises them for its own car. No exception, `packs.rpf` unchanged.
- **One difference to the game stays:** the stock car falls back to level 1 in the outside view although the player still sits in it; our mod keeps 3 as long as the player sits there. It costs a little memory and changes nothing to see.
