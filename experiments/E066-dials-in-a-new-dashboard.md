# E066: do the dials work in a dashboard of our own?

25 December 2026, build 1.0.2.1. Follows E047 (INS-001): a copy of a stock car has live dials once a preset file names it. Open since then: a body that isn't the donor's.

## Read in the files first

- The film's surface has the same picture name (`a800afccf01aa36b`) on Vitello, Phoenix, Thrax, Schafter3 and Asterope, and draw flags of its own (layer 8, the printed face layer 1). The printed face behind it has the same UV map and lies 1 mm farther from the driver.
- The compiler draws lenses with the very shader of the dials (`5a693bbe`) and gives the material the same layout. Only the picture is one of its own, inside the file, where a stock car has a name.

## Changed

`tools/dials.py` writes the donor's two surfaces as a model (`dial_print`, `dial_film`) to be placed on the new dashboard. After the build, `patchset.py ... dials DONOR` finds them by their UV map, puts the donor's names in place of the compiler's pictures and takes over the donor's values and draw flags of both materials. `newcar.sh` does it by itself if the model has a `dial_film`; `testbody.py` puts both on the box car's dashboard.

## Test

Box car `boxdial1` on the Vitello beside the stock Vitello, the game's own first person at rest (`first`) and at full gas against the handbrake (`firstrev`). Runs `dl1`, `dl2`.

**Limits, written before the runs**

- Passed: the box car shows the printed face and a rev band, larger at full gas than at rest, in both runs, like the Vitello beside it.
- Half passed: the printed face alone, or a film that doesn't move.
- Failed: neither, in both runs.
- Doesn't count: the Vitello's dials are dead, the dashboard isn't in the picture, or an exception. An exception on the box car alone is a failure.
- At most three attempts.

## Result

**First attempt, `dl1`, `dl2` (25 December): failed, the game stopped.** In `dl2` as the box car appeared: `loaded texture ... placed with memory 0x0`, `no size for this resource ... width: 0`, then the breakpoint `0x140abfe1b`. Cause: a built file has a list of its own pictures (drawable +0x10, there +8; hashes and records), a stock car has none. The game makes a picture of each entry, and two of the 21 entries were the records that had just become names, without pixels. `dl1` stopped earlier, before the box car was there (a jump to address 0); whether that is the same fault is open.

**Changed:** `dials.py` takes the two out of the list; `checkcar.py` fails a car with a listed picture without pixels. Second attempt: `dl3`, `dl4`, limits unchanged.

**Second attempt, `dl3`: no crash, the printed face is lit in the new dashboard, but the run doesn't count.** The box car's dashboard is low, so the dials sat 5 to 10 cm lower than in the Vitello and the wheel's spoke hid the middle, where the rev band runs. `dl4` is the same car.

**Changed for the third and last attempt:** the box car carries the dials at the donor's height, between rim and spoke. Nothing else. Runs `dl5`, `dl6`, limits unchanged.

**Third attempt, `dl5`: half passed.** The Vitello's printed face stands sharp in the new dashboard, between rim and spoke, at rest and at full gas. The film is missing: no rev band, no gear, no speed, while the stock Vitello beside it shows all three.

## A new lead, read in the files after the third attempt

Compared piece by piece, the film's material of the box car is that of the Vitello (all pictures but one, all values, the flags). The difference is their number: each stock file with a film (five cars, `_mid` and `_hi`) has **one** material with the film's picture. The box car has two: number 18, the Vitello's own, left in the file by the compiler and used by no surface, and number 35, the one I had changed. If the game draws into the first it finds, mine stays dark.

**Changed:** `dials.py` replaces no picture any more. It gives both surfaces the donor's two materials that are in the file anyway (2 bytes each). That also removes the cause of the crash in the first attempt. This is a fourth attempt, taken because of the new lead; there will be no fifth on the same idea. Runs `dl7`, `dl8`, limits unchanged. **Prediction:** rev band, gear and speed as on the Vitello.

**`dl7`: the lead was right, the film is live in the new dashboard.** The rev band reaches 1 at rest and 8.2 at full gas and the speed shows 0, like on the Vitello beside it. So the game draws into the first material with the film's picture, and there must be one only. By the limits this is passed (repeat: `dl8`).

**But it is dim and purple**, and the gear can't be made out. Read in the files: every vertex of the stock dials has `ffffffff` in both colour channels (24, 25); the compiler writes part number and paint data of a car body there (`0000003c`, `c540ff21`).

**Changed:** `dials.py` writes full white into both channels of the two surfaces. Runs `dl9`, `dl10`. **Limits, written before the runs:** passed if band, gear and speed are as bright and white (gear red) as on the Vitello beside it in both runs; failed if still dim or tinted.

**`dl9`, `dl10` (25 December): passed, 2 of 2.** `dl8` had shown the dim film again. Now band (1 at rest, 8.2 at full gas), gear (P, then 1, red), speed and warning lights stand in the new dashboard in the brightness and colours of the Vitello beside it. No exception, archives unchanged. Not compared: the fuel bar at the right edge, whose red end mark is there while the driver's thumb hides the rest.

## Result

Dials work on a dashboard of one's own if four things are true:

1. both of the donor's surfaces are there, printed face and film, with their UV map unchanged, the film 1 mm nearer to the driver;
2. they use the donor's own two materials: the game draws into the first material with the film's picture, a second one stays dark;
3. both colour channels of their vertices are full white;
4. the car stands in a preset file (`dialscreens.py`) and its type keeps the donor's dial set.

`dials.py` makes the surfaces, `patchset.py ... dials DONOR` does 2 and 3, `newcar.sh` both by itself.

