# E030: can the same body be put on a donor of another kind?

- **Question (Phase 3 and 4):** the compiler knows the Phoenix and the Vitello, and with our `any-donor.patch` five more sports cars. What does it need to know to accept a four-door saloon, an SUV, a pickup, a van, a lorry?
- **Method:** the box car of E029, sized after the donor's joints (`testbody.py DIR DONOR NAME BELT ROOF`), with rear doors where the donor has them and only those lids it has. Everything the compiler must know about the donor is read from the donor's own files by `donorfacts.py` and `hingefacts.py`; nothing is typed in by hand. Chain: `newcar.sh`.
- **Control:** the stock donor in the same run.

## What stopped the compiler, one after the other (donor `asterope2`)

| Stop | Cause | Change |
|---|---|---|
| Hinges and lids unknown | tables written by hand for two cars | read from the joints: axis, angle, sign, handle, owners of windows and lamps (`hingefacts.py`) |
| "Unexpected child of target joint: breaklight_lr_glass" | a stock spelling mistake; the rule wanted `<lamp>_glass` | any child joint with *glass* in its name |
| "expected rigid bone stream" | new meshes copy the layout of the first section of the donor. In this car alone that section is weighted (4 bytes of joints per vertex) | first section whose vertices follow one joint |
| Comb-shaped doors (seen in game, `bs11`) | joint numbers stored two bytes wide although all are below 256 | `joint-width.patch`; see below |
| The donor's name on the display (seen in game, `bs11`) | the spec record has a `gameName` that overrides the vehicle type's | set to our own text |
| "No donor deformation samples for chassis" (SUV), "for door_pside_f" (van) | the SUV's body hangs on `bodyshell`; the van's door is weighted | take the shell's samples; they only serve joints the damage cage can't answer for |
| "Inconsistent hinge limits" (van) | one opening angle for all doors; the van's rear doors open 135 degrees | an angle per door |
| "hinge misses the expected end of the panel" (van) | rear doors of a van lie across the car | hinge expected at the side |
| "Unknown component group" (lorry) | a part worn in one look only | not left out, with a note |
| `KeyError` in the damage cage (lorry) | its lamp glasses have collision shapes of their own and move with the lamp | joints that hang on a moved one count as moved |
| "unexpected reference shader count" | the count of the donor's materials was compared with a list of six numbers | shader 0 must be a body paint; that is so in all 13 vehicles |

## Predictions, written before the first run of any of these cars

`bs11`, the saloon by day, crash at the end, beside the stock `asterope2`:

1. It spawns, seats the player at the wheel where the stock car does, and drives.
2. Front lid and boot open. The engine is at the front here.
3. The driver's door opens when the player gets out.
4. In the crash the body dents and at least one window breaks, as on the stock car.
5. The two rear side windows roll down by script like the front ones.

`bs12`, the same at night: head, tail and brake lenses and the indicators light.

Written before the first run of the other four, with the corrected compiler: `bs15` SUV, `bs16` pickup, `bs17` van, `bs18` lorry (each beside its stock donor), `bs19` SUV at night:

6. All four spawn, seat the player where the stock vehicle does, and drive.
7. No comb: every door and lid that opens is flat.
8. The van's rear doors open backwards.
9. Each shows "Box Car (2026)" as its name.
10. In the crash each loses at least one window.
11. The lorry's flat bed stays rigid in the crash; behind the cab its cage holds only the frame.

## Results

### `bs11` and `bs12`, saloon, 23 December

| Prediction | Outcome |
|---|---|
| 1. Spawns, seats, drives | **Right** |
| 2. Front lid and boot open | **Right**, but the front lid and the opened rear door were drawn as a comb: every second vertex stayed behind |
| 3. Driver's door | **Right**, seen in `bs14` |
| 4. Dents, a window breaks | **Right.** Windows after the crash: box `1111000100` at body health 0.85, stock `1011001100` at 0.88 |
| 5. Rear side windows roll down | **Right.** In `bs13` windows 0 to 3 of the stock car go from up to down after the script call, on the box car those the crash had left (0 and 3); in `bs11` the box car's 0 to 3 |

Not predicted: the display showed the donor's name, "ASTEROPE GZ", under our make "TEST".

### Why a comb

The door's joint is 58. Stored in two bytes that is `3A 00`; read one byte per vertex it becomes 58, 0, 58, 0: every second vertex hangs on joint 0, the chassis, and stays there when the door turns. All 443 stock sections with one joint per vertex keep one rule without exception: one byte when every number is below 256, two only when one is above (*later the same day: a flag tells the game which; see the end of this file*). Our writer took the width of its template section. On the sports cars that section is one byte wide, so nobody saw the fault, except in the far file (`base`), where every car built so far has it, the Furai too. `bs13`: same model, same compiler but for the width: **flat doors and lid**. `bs14` again. `bs20`, the old set once more: the comb is back.

### Why the donor's name

`CVehicleSpecData.gameName` is empty on eight of the thirteen vehicles and set on the Itali RSX, Asterope, Granger, Yosemite and Sanchez. Where it is set, it wins over the name in the vehicle type. `bs14`, with that one field set to our own text: "BOX CAR (2026)".

### `bs15`, SUV, 23 December

| Prediction | Outcome |
|---|---|
| 6. Spawns, seats, drives | **Right**: hips within 1 mm of the stock Granger, head within 1.2 cm |
| 7. No comb | **Right**: front lid, rear door and rear lid are flat |
| 9. Name | **Right**: "BOX CAR (2026)", also set in this donor's spec record |
| 10. Loses a window | **Right**: `1001001111` after the crash and lowering, stock `0011001111` (body health 0.80 and 0.78) |

Seen on the way: the roof can't be seen from below or from inside the car. It is one sheet, and a surface shows only its front. A real body needs an inner skin (headlining, inside of doors and lids).

### `bs16`, pickup, and `bs17`, van, 23 December

| Prediction | Pickup | Van |
|---|---|---|
| 6. Spawns, seats, drives | **Right**: hips within 1 mm | **Right**: hips within 1 cm, head 3.6 cm further back |
| 7. No comb | **Right**: front lid | **Right**: front lid, rear door |
| 8. Rear doors open backwards | has none | **Right** |
| 9. Name | **Right** | **Right** |
| 10. Loses a window | box and stock car end alike, `1000111100` | not decided: no state from before the crash. `bs21` asks before and after |

The van carries its random load (boxes, an amplifier) at the donor's place, on the box body too.

**Seen on the way:** by day the tail lenses of the pickup are red and yellow, those of the van and the SUV a pale white. `bs19` (SUV), `bs22` (van) and `bs23` (pickup) look at them at night. **Prediction, written before these runs:** tail and brake lenses shine red on all three.

### `bs18`, lorry, 23 December

| Prediction | Outcome |
|---|---|
| 6. Spawns, seats, drives | **Right**: hips within 2 mm |
| 7. No comb | **Right** as far as seen; only the two doors can open, and they were ajar after the crash |
| 9. Name | **Right** |
| 10. Loses a window | not decided: `0100000100` after the crash, stock `0000000100`, no state from before |
| 11. The flat bed stays rigid | **not tested**: the donor's box body stood on it |

Not predicted, all from the donor's look: a **box body** in place of the flat bed, an inflatable pig and blue sacks as its load, standing in the open cab, and the cab **painted with wooden boards** (a livery, a picture laid out for the donor's surfaces). The stock lorry of the same run had a flat bed with timber: its looks choose among cargo bodies. The tool had left out only slots that bring a model of their own.

**Change:** `newcar.py` always leaves out the livery, and `car.toml` can name more slots (`leave_out = ["080c1e2a"]`; that slot has 65 parts on the lorry, three of them in its looks). **Prediction, written before `bs25`:** plain paint, no box body and no load, a flat bed of our own.

### `bs19`, SUV at night, 23 December

Head lamps, daytime strip (a row of dots) and brake lenses light up, the brake lenses over their whole face and only while braking. **The tail lenses show one red dot each**: prediction wrong. The Granger has 374 points, but one for each tail lamp.

### Lamps with one point (`bs12`, saloon at night)

Head, tail and brake lamps answer: each lens of the box saloon shows **one dot**, the brake lamps one with a red gleam on the ground, only while braking. The stock car's lenses glow over their whole face. Number of glow points in the donors' catalogues: Vitello 672, Itali RSX 856, Thrax 681, Emerus 641, Granger 374, Schafter3 135; but Asterope 26, Mule 25, Phoenix 22, Rumpo 21, Deviant 18, Yosemite 16. The second group has real bulbs with a reflector behind a cover, one point each; a flat lens of another shape needs more points than the donor's list holds.

**Change:** `lamp-points.patch` lengthens the new car's own list to 480 rows (`VF_LAMP_POINTS=NAME:480`), and `newcar.py` shares them out, 32 per lamp here. **Prediction, written before `bs24`** (the same saloon with 480 points, at night): each lens is covered with dots, tail and brake lenses look red over their whole width, and the game reads the longer list without a crash.

### `bs21` to `bs24`, 23 December

- **`bs21`, van, windows before and after the crash:** box `1111001000` before, `1111000000` after (the windscreen); stock `1111001000`, then `1011001000` (a door window). Prediction 10 **right** for the van.
- **`bs24`, saloon with 480 points:** the longer list is read, no crash. Head, tail and brake lenses are covered with dots, the brake lenses only while braking. Prediction **right**, but one still sees the dots: about 6 cm apart here. Lenses of 30 cm by 7 cm look closed with 60 points or more.
- **`bs22`, van, one point per lamp:** tail and brake lenses shine over half their face, brighter while braking. Prediction **right**.
- **`bs23`, pickup:** tail, reversing and indicator lenses are lit **all the time**, by day too. Prediction **wrong**. Cause: the Yosemite's list has no such lamps, only a third brake lamp; its rear lamps come with a part. A lens without a lamp in the donor keeps the compiler's material, which always glows. `newcar.py` now says so before the build. The van's daytime lenses have the same fault.

### `bs25`, lorry without the livery and slot `080c1e2a`

**Prediction wrong**: the same box body, pig, sacks and boards, in the same places as in `bs18`. So they are not random and not in those slots. Windows: `1100001100` before the crash, `0100000100` after (box), `0000000100` (stock): prediction 10 is **right** for the lorry.

What the built look still has: the field `cargoPropset` = `d864a39f`, which only one of the lorry's 54 looks uses (19 other values, 14 looks none), and one part of slot `f225a922` with the feature `49d606aa` and no model. The compiler picks the look with the fewest parts, and that is this one.

**Next, one step each:** `bs26A` the field `cargoPropset` emptied; `bs26B` also slot `f225a922` left out. **Predictions, written before the runs:** A: pig and sacks are gone, box body and boards stay. B: the boards are gone too, plain paint.

**Result: both predictions wrong.** `bs26A` and `bs26B` look like `bs25`: box body, pig, sacks and boards are all still there. That was the third attempt, so the question is closed as **unknown**: none of the livery, slot `080c1e2a`, slot `f225a922` or the field `cargoPropset` brings them. Not tried: another of the donor's 54 looks as the base, and the vehicle's other records. For a producer: a body on the lorry spawns, drives and breaks its windows, but carries the donor's cargo body with it. The option `leave_out` is taken out of `newcar.py` again, as it changed nothing; the livery stays left out.

### Black rods out of the boot

`bs14`, picture `out` (saloon), and `bs15`, pictures `doors` and `in` (SUV): two black rods about 2 m long, rough like fur, come out of the rear end while the boot is open. The stock car in the same run shows none. After the crash, with the boot shut, they are gone. Two ideas:

1. an item of the boot's random load, at the donor's place, which the box body doesn't leave free;
2. a part of our own mesh.

**Test:** set `bxsnost` = the same SUV with `body_storage` hidden (no load, E008). `rd11` spawns the normal SUV four times, `rd12` the changed one four times, views `rear` and `doors`. **Prediction, written before the runs:** rods on at least one of the four in `rd11`, on none in `rd12`. If `rd11` shows none, nothing is decided. If `rd12` shows some, idea 1 is wrong.

**Result:** rods in 8 of 8 cars, `rd11` and `rd12` alike. The prediction for `rd12` was wrong and idea 1 with it: the rods are our own mesh. From behind and above (`rd13`) they are the left tail lens, pulled out of shape: half of its corners stay, the other half go along with the opened rear door.

**Cause, first by calculation.** The lens hangs on joint 338 and 340 (Granger), stored in two bytes. Read byte by byte, 338 is 82 and 1, 340 is 84 and 1; joints 82 and 84 sit on the left rear door. On the saloon (303, 305) the same sum gives the mirrors. The windscreen (347, saloon 313) shows the same fault: striped glass across the cabin in `rd13` and `rd14`, picture `right`, while the doors are open. So these sections are read with one byte per number although they are declared with two, exactly as in a stock file.

**Difference to stock:** in all 39 stock files a model uses each material once: 1,180 of 1,180 (`widemats.py --show`). The three models of a detail level may use the same material with different widths; one model never does. Our compiler writes one section per piece, so many sections share a material, and one-byte and two-byte ones are mixed: all lenses, and all panes.

**Test, one variable:** `widemats.py` copies the material record for the two-byte sections, so that no material has both widths; mesh, joints and textures stay. Sets `bxsuv2w` (`rd15`) and `bxsed5w` (`rd16`), views as in `rd13` and `rd14`, each run twice (`rd17`, `rd18`).
**Prediction, written before the runs:** with open doors the tail lenses stay on the body, no rods, and the windscreen is whole, in both cars. If the rods stay, the mix of widths is not the cause.

**Result: prediction wrong.** `rd15` shows the same rods and the same smeared windscreen as `rd13`. Mixed widths in a material are not the cause; `widemats.py` was thrown away again.

**Cause, second try.** Compared bit by bit, 706 stock sections with one joint per vertex differ between one and two bytes in the declaration (which ours copies) and in one more place: bit 17 of the first word of the meshlet buffer. It is set in all 261 two-byte sections and in none of the 445 one-byte ones. Our compiler never set it. So the game would read every two-byte section of ours as one byte: joint 338 as 82 and 1. It explains the comb as well: joint 58 in two bytes, read as 58 and 0.

**Test, one variable:** `edits.py CAR wideflag` sets that bit where the width is two bytes, nothing else. Sets `bxsuvF` (12 sections, `rd21`, `rd23`), `bxsedF` (16 sections, `rd22`, `rd24`), and `bxcombF`: the *old* comb saloon, all 424 sections two bytes wide, now with the flag (`rd25`, `rd26`).
**Prediction, written before the runs:** no rods and whole windscreens on SUV and saloon with open doors; the comb saloon has flat doors although its small numbers still take two bytes. If the comb stays, the width itself matters too.

**Results, 23 December:** `rd21` (SUV): no rods, tail lenses in place, windscreen whole. `rd22` (saloon): windscreen and rear window whole; `rd14` had smeared both. `rd25` (old comb saloon, all numbers in two bytes): front lid and doors flat. **All three predictions right.** So the flag alone decides; the explanation of the comb given above ("two bytes are read as one") is right, but its cure, one byte for small numbers, only avoided the fault. Repeats: `rd23`, `rd24`, `rd26`.

**Repeats and acceptance, 23 December evening:** `rd23`, `rd24`, `rd26` as before, all whole. Then SUV and van were built again from their models with `newcar.sh` alone, nothing corrected by hand (`ac11`, `ac12`): 0 failed checks, all doors and lids flat, the van's rear doors open backwards, lenses and panes whole. The van's random load (boxes, a sack) stands at the donor's place, here in the open.

## Rehearsal from an empty folder, 23 December, night

The repository was cloned into an empty folder and `WORKFLOW.md` followed word for word: setup, control car and first game run took 4 minutes and worked. Step 4 with the donor `asterope2` stopped: *Damage records miss their vertices by 0.13 m*. The working copy stopped as well, so it was no fault of the clone.

- **Cause:** the saloons that were built before had got their heights by hand (windows from 0.62 m, roof 1.12 m), and this was written nowhere. With the old standard heights (0.52, 0.96) the boot lid lies 10 cm lower. The compiler stretches a lid's cage over the new lid, but the cage of a saloon's boot holds lid and rear face, bent like an L: the low, flat lid lies in its hollow, 13 cm from the nearest cell.
- **Changes:** `testbody.py` takes its heights from the donor's windows and cage. `newcar.py` measures each door and lid the way the compiler does and names the part (`FAIL boot: lies 13 cm outside ...`). `newcar.sh --check DIR` does only this, for any donor; `newcar.py` alone can't, since the compiler doesn't know donors other than Vitello and Phoenix by itself, and the workflow had said to call it.
- On the saloon that failed the new check gives the compiler's own number, 13 cm; on the five box cars that were built before (saloon, SUV, pickup, van, Vitello) it finds nothing.

**Second pass, after the changes, in the refreshed clone:** `testbody.py` builds on all six donors with 0 failed checks. The saloon went through every run of step 7 with the commands of the workflow (`my-day` to `my-alone`): `packs.rpf` unchanged, no crash of the game, doors and lids open, player in and out, lamps as predicted by the tools (daytime strips always lit), dents, same outline up to 80 m, the same slow circle as the donor (4.2 m). In the fast circle the box car went round tighter than the donor (25 and 21 m against 33 and 27); one run each, so no conclusion.
Two more gaps in the text: `my-alone` took its first picture before the player sat, and 0 to 100 km/h can't be measured on a saloon, because `sprint` holds the gas for 7 seconds only (tried with 18 s: 18 to 19 m/s on both cars). Both are in the workflow now.

### Indicators: a gap found while repeating `bs12` (E032)

The prediction for `bs12` named the indicators, but the views `front,rear,stop` never switch them on, and the results above say nothing about them. The night pictures show their lenses dark, as they should be. So it was open whether an indicator lens on a new body works.

**Prediction, written before the runs `bs27` and `bs28`:** the box saloon with 480 points (`bs24`'s car) beside the stock Asterope, at night, both indicators switched on by the script call the views `blink` and `blinkrear` use: front and rear indicator lenses show dots in some pictures and are dark in others, as on the stock car, and no other lens changes with them.

**Result:** right, seen twice, for the left side. In both runs the left front and left rear lens of the box car shine amber in some pictures and are dark in others; head and tail lenses keep their light. The script call lights only the left side, on the stock Asterope as well, so the right lenses are not tested. Differences from stock: the Asterope's own indicators look red-orange with a wide gleam on the ground, those of the box car amber with a small one.
