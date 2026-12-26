# E058: a port's glass, lids, lamps, sound and pose after its first drives

25 December 2026, build 1.0.2.1. Eight points from the user's drives of the Furai (a port on the Vitello, `furai.blend` untouched). Every fix is built on a test copy of the startup set first.

**Limits, written before the first run.** Two runs each, the stock Vitello beside the car where it can show the same thing. A run doesn't count if the stock car shows the fault too, or the pictures miss the spot.

| # | Point | Passed in both runs | Failed |
|---|---|---|---|
| a | far shape of its own, as a build step | in place in the first second, finished car unchanged | hole, stock outline, or changed near car |
| b | wing struts stay on the body when the engine cover opens | struts touch wing and cover, nothing left on the body, no poke through the body in the pictures | a strut stands alone or cuts through |
| c | nose lid floats away from the body | gap at its rear edge at most 1 cm at every opening angle, flush when shut, the Open prompt works | visible gap, or the lid cuts into the windscreen |
| d | door glass stands outside the door | glass within 1 cm of its frame, door shut and open, both sides; side windows still break in a crash | glass outside, or it no longer breaks |
| e | light bars look like rows of dots | no separate bright dots at night; brake, indicator and reversing lamps still switch; no lamp darker than before | dots remain, or a lamp stops working |
| f | sound of the Furia | the game reports the chosen record; the recording differs from the general car's | general sound, or none |
| f2 | idle of the Emerus, revving of the Furia, driving of the Vitello | right sound in all three states, no gap over 0.3 s, no click, no exception | anything else; then the Furia alone stays |
| g | another stock layout for the passenger | feet, knees and head inside the cockpit for driver and passenger, hands at the wheel, getting in works | anything pokes through |
| h | the player sometimes gets in on the passenger's side | cause named with a control, then in from the right in 5 of 5 tries | - |

**Causes as far as files tell, before the runs:**

- **b:** the two struts are pieces of `bodyshell`; the wing hangs on the cover's joint.
- **c:** the lid's hinge line lies 2 cm behind and above its rear edge.
- **d:** the panes hang on `window_lf` and `window_rf` below `window_*_mover`, below the door. In the file they stand right. The game places the mover itself (as SKE-003 for the seats), and if it uses the donor's numbers, the glass must be off by the difference of the two hinges: 0.82 m sideways, 0.29 m back, 0.38 m up. **Prediction:** the joint log shows `window_lf` that far from its place in the file, on the Vitello within 1 cm.
- **e:** the bars are 512 single glow points; 3 of 23 lamps have a glowing surface of their own, on the Vitello 22 of 23.
- **h:** unknown.

## Before pictures

Run `fx0`: the Furai as played (`startup-furai2`) and the stock Vitello.

## Results

Sets: `fx1` struts, lid, glass; `fx2` the same with the Furia's sounds; `lp1` `fx1` with the new lamps; `fx3` everything so far with the far shape. In all runs the title ended normally and `packs.rpf` was unchanged.

**a, distant shape: passed** (`fx6a`, `fx6b`, three spawns each, first three pictures after every spawn). In the first picture the Furai's own outline with its wing fades in (4 of 6) or a coarse Furai stands there already; no hole and no Vitello outline in any. The finished car looks as before.

**b, struts: passed** (`fx1a`, `fx1b`, `fx2a`). With the cover up the wing still stands on its two supports, nothing is left on the body and nothing pokes through. The struts now hang on the cover (`tools/gta5/struts.py` of the project cuts them at its surface).

**c, nose lid: passed for the gap** (`fx1a`, `fx1b`, views `lidside` and `trunk`). It turns on its own rear edge; no gap to be seen at any angle, nothing in the windscreen. The Open prompt is checked with the finished car.

**d, door glass: passed, cause as predicted.** In `fx0` a pane hung above the roof. The game places the window movers itself with the donor's numbers, whatever the file says, so the offset the compiler had put on them was lost. Now the mover keeps the donor's numbers and the window joint below it takes the offset: `window_lf` stands at 0.269 / 0.699 / 0.556 in both runs and stays 0.70 m from the door joint with the door open, on both sides. It still breaks like the stock car's: shot at and then removed (`fx4a`, `fx4b`), the ten window states follow the Vitello's at every step, from 1100001111 to 0000000011. The crash itself: `fx5a` and `fx5b` don't count, their views lasted 3 s and ended before the cars had speed; repeated with 9 s and a harder crash as `fx5c`, `fx5d`. **They passed:** in four crashes a run both door windows of the Furai broke in both runs (`fx5c` in the first, second and fourth crash, `fx5d` in the third, one of the two in every other but one), the Vitello's in the same way. The pictures show the glass gone from its frame on both cars, none hanging beside it.

- The native that should smash a window (the test's `tryglass`) did nothing on either car, so it says nothing.

**e, light bars: cause found, and it was not the one expected.** Not the number of points but the address on the lens: on a stock strip every vertex of the lens names its own place on the row of points, on the Furai every vertex named the middle. The lenses also hung on the body instead of the lamp's joint, and a metal part of the engine had been taken for a second right-hand tail lamp. With both put right (`lp1a`, `lp1b`, `lp1c`, 22:00, Vitello beside it) the tail bars and nose lines glow as even lines without dots, and the left indicators light up over their whole length. The right ones weren't switched on by the call the test uses, as before. Braking (`lp1b`, `lp1c`) adds the two shorter crossing lines and the lettering on the centre panel, as it adds the middle strip on the Vitello. The number plate stays dark on the Furai, before and after (`ft6a`, `fr5`).

**f, the Furia's sounds: right record, recording to be repeated** (`fx2c`, `fx2d`). The Furai's record lies at the same address as the stock Furia's in the same run. Idling, the recording differs from a run without the choice (`fx1s`) by 3.1 to 3.7 dB, two takes of the same car by 2.0.

- **My mistake:** these views lasted 3 s, and the gas goes down only after 3 s. A first version of this note compared "revving" and "horn" from them; those numbers meant nothing and are taken out. Repeated with 9 s as `sf2`, `sf3` (with the choice) and `so1`, `so2` (without), beside the stock Furia. Limit, written before these runs: revving, the Furai with the choice is nearer to the Furia than without it in both pairs, and the two differ by more than two takes of the Furia do. **Passed** (difference of the revving recordings from the stock Furia's, dB):

| Furai | to the Furia of the same run | to the Furias of the other pair's runs |
|---|---|---|
| with the choice, `sf2`, `sf3` | 2.9 and 1.8 | 1.4 to 3.3 |
| without, `so1`, `so2` | 6.0 and 4.0 | 4.1 to 6.0 |

Two takes of the stock Furia differ by 1.2 to 2.6. With the choice the Furai revs as loud as the Furia too (within 0.6 dB; without it 6 dB quieter). Idling it is about 6 dB louder than the stock Furia and further from it (5.4 dB) than two Furias are (2.2); not looked into.

- `fx2a`, `fx2b` and `fx1s` ended early because the view `out` leaves the car. The recordings before that are whole.
- `en1`, `en2` don't count: the test mod refused views longer than 30 s and did nothing. Repeated as `en3`, `en4`. `ly1a`, `ly2a` were taken out before they ran, a run holds four cars at most.

**g, another stock layout: failed, nothing installed** (`lyf1` the Furai's own pose; `ly1b`, `ly1c`, `ly2b`, `ly2c` thirteen layouts on copies of the Vitello, one run each; read with `tools/lab/layoutfit.py` of the project, which puts the measured feet into the Furai's cockpit). The passenger's hips follow the seat (0.19 m right of the middle), the feet don't: left 0.29 to 0.39 m, right 0.42 to 0.58 m, whichever layout. The Vitello's own gives 0.38 and 0.49 m. Nearest is `vitlgan` with 0.34 and 0.42 m, still through the panels, and its driver's left foot goes 0.61 m out instead of 0.22 m. What places the feet is read separately; it isn't the seat joint.

**h, getting in from the right: the game's own rule** (`en3`, `en4`, stock Vitello in the same runs). The player starts at eight places round the car, all doors shut, driver's seat free, and asks to get in once.

| Starts | Furai | stock Vitello |
|---|---|---|
| left side, 3 places | left door, driver's seat | the same |
| right side, 3 places | **right door**, then across to the driver's seat | the same |
| straight ahead and behind | doesn't get in, stands too far off (3.1 to 3.3 m) | the same |

In 11 of 12 starts from a side the Furai's player sat at the wheel after 3 to 4 s, in the Vitello in 12 of 12. So it takes the door on the player's own side and there is nothing to mend. The twelfth start doesn't count: in `en4` the parked Furai was thrown 39 m within a second, before the player asked to get in, and stood there wrecked. The same happened in `nl1`, again about 46 s after the car appeared, and there a picture shows why: **a landing airliner rolls over the test place.** Tests at the airport that last longer than 40 s have to be read with that in mind.

**Found on the way: nothing lies in the Furai's trunk** (`nl1`, `nl2`). The lid opens on the prompt and closes, and "Clear trunk" is offered, but the pistol and the cash that the Vitello shows in every run are missing. Read in the files: the joint the items hang on was moved down to the Furai's own tub (0.19 m under the car's origin; on the Vitello 0.08 above it), while the collision body is still the Vitello's, with a trunk floor at 0.05 to 0.08. So the items lie under that floor. Test set `fx7` = `fx3` with the five points of this floor 27 cm lower (`edits.py lift`), nothing else. **Limit, written before the runs `nl3`, `nl4`:** passed if the open trunk offers at least one item in both runs, as on the Vitello beside it; failed if it stays empty in both.

**`nl3`, `nl4`: passed.** With the floor lowered a pistol lies in the Furai's trunk in both runs, as in the Vitello beside it; in the four runs with the old floor (`nl1`, `nl2`, `tow1`, `tow2`) it was empty every time. `finish.sh` now makes the change in every build.

## f2: three cars' sounds in one car

Read in the code before the runs: the title has a flag of its own that asks for a car's sounds to be started again (number 8 of the car's flags). The update of the car's sound object (+0x53b6450) then stops them, picks the record again through the call our override sits at, and takes the flag down. So the mix only has to raise that flag when the state changes; no sound object is touched from outside. The test mod does it (`PHOENIX_SOUND_MIX=<model>=<idle>:<rev>:<drive>`): idling below 2 m/s without gas, revving with gas, driving from 2 m/s (until 0.7), each after it has lasted 0.3 s.

**Limits for `mx1` and `mx2`, written before the runs** (Furai, stock Emerus, Furia and Vitello in one run, views `rev` and `sprint`):

- the record after each change is the one of the wanted car (same address as the stock car's in that run);
- the engine is never more than 20 dB under its level before and after for longer than 0.3 s around a change;
- no click: no moment around a change at which 70 % of the bands jump by 7 dB together, unless the stock car does the same when the gas goes down;
- no exception; both runs. Otherwise the Furia's sound alone stays.
- `mx1`, `mx2` don't count: a reading added to the test mod the same hour called a function of the game with the wrong calling convention and crashed it when the player got in. Repeated as `mx3`, `mx4`.

**`mx3`, `mx4`: failed.** Both runs ended at the first change (idling to revving, the car standing) with 0xc0000005 at +0x5050062, a read at address 0. The game walks its list of playing sounds in one thread (+0xfd7810) while the restart in another thread takes sounds out of that list; an entry becomes empty between two reads. No call of the title was found that raises flag 8 with a fixed number, so when the title itself asks for a restart isn't known. More tries wouldn't change the cause, and the code is taken out of the test mod. **The Furia's sound alone stays.**

Another way, not tried: an engine's recordings are kept in six groups, load, coasting and idling, each for engine and exhaust (SOU-003). An engine object put together before the car is set up could idle as the Emerus and do the rest as the Furia, without any restart. Revving and driving both use the groups for load, so these two can't be told apart that way.

## The finished car

All passed fixes go into the played Furai as one build (`furai.sh build`, set `startup-furai2`; the set before: `startup-furai2-before-fixes`). **Limits, written before the build and its runs:**

- The build ends without an error, `checkcar.py` finds nothing failed, and its files are the ones of the last test set (`fx7`), or every difference is explained.
- `fk1`, `fk2` (day): front, rear, both door panes shut and open, wing on the raised cover, nose lid, trunk, driver's view, both seats. Passed: as in the single runs above, nothing new sticks out.
- `fk3`, `fk4` (22:00): all outer lamps as in the runs of e.
- `fk5`, `fk6`: trunk with an item in it, prompts of trunk and cover, then the crash. Passed: item seen, both prompts work, a window breaks, no part left hanging in the air.
- All six: no exception, `packs.rpf` unchanged.

**Build:** no error; every file equal to `fx7`, byte for byte, so all runs with `fx7` hold for the finished car. `checkcar.py`: 0 failed, 7 warnings, all known.

**Runs:**

- `fk1`: all day pictures as in the single runs. The drive at its end timed out because its last view leaves the player on the passenger's seat; `fk2` ends on the driver's.
- `fk3`: lamps as in e, drive passed.
- `fk5`: a pistol lies in the trunk, "Clear trunk" is offered; the cover opens on its prompt with the wing on it. Then, 46 s after the spawn, the airliner took the car away, before trunk and crash views. So the crash gets runs of its own, `fk7` and `fk8` (9 s), and `fk6` only repeats trunk and cover, in 12 s each.
- `fk2`: as `fk1`, drive passed. `fk4`: as `fk3`, drive passed. `fk6`: a revolver in the trunk, cover opens on its prompt.
- `fk7`, `fk8`: door windows broken after the crashes, nothing hangs in the air; in `fk8` a front wheel is torn off, as hard crashes do on stock cars.

**Passed.** No exception in any of the eight runs, `packs.rpf` unchanged. What is left is the user's drive.
