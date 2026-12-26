> The working list of the port, as it was kept. "The user" and "you" are the person who drives the car, "I" is the agent. Paths under `vfs-port/` are in `kit/`; anything under `build/` is private.

# Furai: open issues

Reported by the user after driving the car on 2026-12-22. Tick an item only after it was seen working in game
(moving, not only in a still picture). "Suspected" is a guess to test, not a finding.

**State 2026-12-22 (late), Furai on the Vitello with in-game wheels and left-hand drive** (checked in my own test runs; the user has not driven this build yet):

- [x] **1. Tyres clip through the chassis.** No clipping seen driving straight and turning at 14-15 m/s, nor after a hit. Not tried: full lock, kerbs, jumps.
- [x] **2. Rims do not rotate together, or not at all.** *Reopened by the user's drive:* I had ticked it from joint rotations, but the drawn rims on the right stood still and the left ones stuttered. Now the game's own Vitello rims, tyres and brakes. Measured on the drawn spokes, five pictures a second apart per wheel: all four turn steadily, like the stock Vitello. The Furai's own rims may be possible after all: a public tool drops only the game's rims and keeps its tyres (test E026).
- [ ] **3. Entering from outside looks off.** Cockpit mirrored to left-hand drive. Door, getting out and getting in follow the stock car's sequence. Left: the leg passes through the Furai's side panel, which is higher and wider than the Vitello's sill.
- [x] **4. First person shows nothing.** Fixed by lowering the wheel, see 21. A dark roof bar still limits the view upwards.
- [x] **5. Hood and trunk roles.** Engine cover at the back, trunk in the nose, both open and close with their prompts. See 19 and 23.
- [x] **6. In a crash the player goes through the roof.** Fixed (`vfs-port/forge-linux/notes/damage-lattice.md`).
- [ ] 7. Light strips were dim at night. **In the car since 24 Dec, seen in my runs `ft6a` and `fr5`. Your drive: brighter, but it looks like Christmas lights, see 36.** All 19 outer lamps now have their glow points on the Furai's own lenses (`vfs-port/tools/gta5/furai_lamps.py`, last step of `furai.sh build`): both tail bars and the line round the nose glow over their full length, the left rear indicator blinks amber on the lower tail bar (the right one is not switched on by the test call), the middle lamp joins in when braking. Two things to judge: the high beam flares less than the Vitello's, and the lines round the nose turn blue-violet with the high beam, because the mod's own lamp picture is blue. The number plate stays dark.
- [ ] 8. Both doors open. The nose trunk now shows the game's "Clear trunk" prompt, like the Vitello's. Not tested: really taking or storing something.
  - **25 Dec:** the trunk was always empty because the Vitello's trunk floor lay above the Furai's trunk. It is 27 cm lower now, and things lie in it (E058).
  - **26 Dec (E074):** with a stash bag on your shoulder the nose trunk offers "Clear & stow bag", and then "Storage (1/2)", as on the stock Comet S2, in two runs. "Loadout" also shows, but only on a car that a script of the game has marked and with no loot in the trunk; same on stock cars. Not tried: taking the bag out, a second bag.
- [x] 9. The driver's left foot rested 40 cm to the left. Gone with left-hand drive: it is now 3 cm from the hips' line.
- [x] 10. Steering wheel: the game's own Vitello wheel, both hands on the rim. The logo and button icons are left out (plain trim). The Furai's display went with its own wheel.

Seen by the user while watching the tests (22 Dec):

- [x] 15. **Engine cover popped open at the slightest hit.** Inherited from the Vitello. The add-on now shuts it every tick while you drive: at most 4 degrees in a 90 km/h crash and six series of knocks. It still opens once the car has stood still for 3 s. Not covered: a Furai driven by someone else.
- [x] 16. **Door hinges hung in the air.** The hinge line now runs through the pillar (it was 29 cm too high). Seen opening in game without visible clipping.
- [x] 17. **The car turned into a rough grey-model look for a second.** The game's own fade-in of any newly spawned car; the stock Vitello does the same. No glitch in about 17 s of driving with the game's own camera. Not checked: how the Furai looks from far away.

From the user's drive (22 Dec, evening). Causes: `vfs-port/forge-linux/notes/furai-faults.md`. Fixes are checked in my own test runs; you have not driven them yet.

- [ ] 18. **Passenger clips through the car. Your decision: a wider footwell in Blender, made by me in a copy.** The game puts the passenger's feet where the Vitello's footwell is, whatever I change:
  - **25 Dec, your choice "another stock layout": none fits.** Thirteen were tried; the passenger's feet stay 0.29 to 0.39 m (left) and 0.42 to 0.58 m (right) from the middle, the seat is at 0.19 m. Nothing was installed (E058 g). Left: a wider footwell in Blender, a single seat, or leave it. What in the program places the feet is still being read.
  - Other seating data (`super_low`, `schafter3`): feet move at most 9 cm, but the head goes through the roof. Rejected.
  - Seat further out or back: simulated at 12 places, both legs cross the cockpit panels at every one.
  - The hips sit right in the seat (10.7 cm from its joint, Vitello 11.1), so moving the seat rail would not help either.
  - Driver and passenger sit 39 cm apart, so their shoulders should overlap by roughly 10 cm (worked out from poses measured one at a time, not seen with two people).
  - Choices: widen the footwell and lower the panels there in Blender, make the car a single-seater, or leave it.
  - **26 Dec, footwell in a copy (E069):** ready, not in your car. The footwell is shaped round the measured legs; the passenger's knee no longer goes through the dashboard, and getting in, hands, doors and trunk are as before (`fw10` to `fw13`). The dashboard's edge in front of the passenger now lies up to 30 cm further ahead. Copy: `vfs-port/furai/furai-footwell.blend`, set: `build/startup-furai-footwell`. **You decide whether it replaces your file.**
  - **26 Dec, afternoon: in your car** (your yes). Your old file is in `vfs-port/build/backup-2026-12-26-before-lamps`. Waits for your drive.
- [x] **19. Front trunk: the prompt did nothing.** (You meant the trunk in the nose; I had first looked at the engine cover, see 23.) The nose was one closed shell. The build now cuts a lid out of it, with a black tub below. In game the prompt opens it to 49 degrees (Vitello 49) with the front edge up, and closes it again. The seam is thin and the sticker is cut along it.
  - It no longer pops open: 7 degrees after a 90 km/h crash (46 before the fix, Vitello 6). My 4 degree goal was **missed**: over 12 more knocks it creeps to 16 as the nose bends (Vitello 22). It stays flush in the pictures.
  - Not tried: storing and taking items (8). The tub is plain black.
- [x] **20. Body did not deform.** Every vertex now stores its own place in the damage cage (0.0 cm off, was 26-51). In game the nose creases around the badge and lights like the Vitello's, without tears. Simulated 20 cm hit: nose moves 13.0 cm (was 3.9, Vitello 16.6).
  - Still open: bumpers and wings cannot come loose, since the body is one piece (would need splitting in Blender).
- [x] **21. First person blocked.** The camera follows the steering wheel, which sat too high. The wheel is now 12 cm lower: the view is open from -5 to +5 degrees and in game the road shows over the rim, with both hands on it. The rim clears everything by 1.9 cm (was 0.6). White dashboard and engine parts are dark now (they had no colour set). Not seen in motion with the wheel turned.
- [x] **22. The stats panel had an empty name bar.** It now shows "MAZDA / FURAI". The panel also wants to know which text table a name comes from and drew nothing without that.
- [x] **23. Engine cover opened at the wrong end** (my mistake, found while looking into 19). It now hinges at the cabin and lifts at the tail to 29 degrees (Vitello 30), with the rear wing on it, and closes again. Knocks: 2 degrees after a 90 km/h crash, at most 4 for eight knocks, 7 at the ninth (Vitello pops to 52).
- [x] **24. Found by the investigation: the add-on can crash the game after it is removed from the world.** Vehicle Forge copies the donor's handling file but leaves the donor's own 64-bit name inside. In tests with the unmodified copy the game stopped in 2 of 2 runs with the donor's name and in 0 of 2 with its own. The Furai and the Phoenix GT are both affected. **Fixed 23 Dec:** the Forge clones now write the car's own name (`forge-linux/patches/own-handling-name.patch`, with a check and a test); both installed cars were corrected with `forge-linux/own_handling.py`. Furai and stock Vitello in turn, eight cars per run: no crash in 2 of 2 runs.
- [ ] **25. Found by the investigation: the Furai still has the Vitello's hull data** (`hullinfo`, 712 points of the body shape, probably for water and air). Effect not tested.
  - **25 Dec, read in the program:** the game uses these points for the lift in water. So it only matters when the car goes into the sea, where the Furai would float like a Vitello. Nothing to fix for driving.
- [x] **26. The engine cover's joint was 25 cm off its place in the damage data.** Its hinge lies ahead of the cover, outside the cover's damage cage. The compiler now pulls the cage out to the hinge (`hinge-in-cage.patch`). Four hard crashes on 24 Dec (`fr6`, `fr7`, `fr9`, `fr10`): the cover stays in place, open at most 4 degrees where measured (`fr6`, `fr7`).
- [ ] **27. Found by the investigation: the Furai has the Vitello's shop item** (`fc4e8c1a`). Fine for driving; before it can be bought it needs a key of its own (BUY-001).
  - **26 Dec (E071):** with rows of its own in both lists, in the running game only, the Furai has its own price of 750,000. Buying is still refused: a third list, what is unlocked for purchase, lacks the car. Your decision.
  - **26 Dec, evening (E071), your yes to the third list:** the game sells the Furai. In two test runs exactly the price was paid and one Furai stood in the storage, also after loading. Only in tests so far, not in the car you play. Open: taking it out of a garage, and a shop. **If the game saves once without the mod, the bought car is lost.**
- [x] **28. The far-away model file was ten times as heavy as the Vitello's.** 37,035 vertices, now 14,967 (`far-model.patch`, `FAR` in `furai_fit.py`). Still four times the Vitello's 3,658; coarser body panels would start to show. No holes from 10 to 80 m beside the Vitello (`ft6d`).

For later (the user, 22 Dec):

- [x] 11. **Engine durability only in red: the game does this on stock cars too.** Three equal 90 km/h crashes each: engine left at 0 / 0.18 / 0.19 (Furai) and 0 / 0.31 / 0.36 (Vitello). Seen on both: yellow "Engine damaged" at about 0.3-0.4 and red below that; nothing above, for about 3 s. The Furai loses somewhat more per crash. Nothing was changed.
- [ ] 12. **Fuel gauge.** The Furai's own dashboard has no dials, so nothing could show (INS-001). **Ready since 2026-12-25 on a test copy (E067):** the Vitello's dials in a small black case behind the wheel, with fuel, revs, gear and speed as on the Vitello, two runs. `furai.blend` untouched, not in your car. Your decision; picture: `vfs-port/build/furai-dials/dials.jpg`, try it: `PHOENIX_STARTUP=build/startup-furaidial python3 tools/run.py play --run` in `vfs-port`.
  - **26 Dec:** not yet, your word.
- [ ] 13. The Furai inherited the Vitello's **Advanced Tracker**. Wanted if the car can appear in traffic; keep it in mind for that stage.
  - Answered by INS-001: leave the look's entry for the tracker out when the car goes into traffic.
- [ ] 14. Retexture the in-game rims and steering wheel, or bring the Furai's own back.
- [ ] 29. Windows that break. **In the car since 24 Dec. Your drive: the door glass sits outside the door, see 32.** Windscreen, rear window and both side windows can break; the roof glass in the doors and the two small corner panes stay whole. In two hard crashes the game reported one (front left) and two (front left, windscreen) broken, the Vitello three. The glass is so clear that the pictures show the difference only faintly.
- [x] 30. Joint numbers misread by the game (MES-003): in the far file 14 pieces of each front door, 17 of the lids and 10 of the steering wheel were drawn like a comb when they moved. Rebuilt with the corrected compiler on 24 Dec; `checkcar.py` finds none. Not seen from afar with the doors open.
- [x] 31. Stock textures were missing (found 2026-12-23, MAT-005): the game loads them only for cars from its own archives. The registration mod now asks for them; seen in `in20` against `in21`: the front splitter has its carbon weave. **24 Dec (E048):** the mod asked for the coarse version; it now asks for the fine one while you sit in the car. Tested on a Vitello copy, not yet looked at on the Furai.

From the user's drive of the rebuilt car (24 Dec): "overall fine", no single item confirmed. Five new points, **deferred by the user**; nothing changed yet. "Suspected" is untested.

- [x] **32. The door glass is outside the door.** Suspected: my window change of the same day (29). The panes now hang on the donor's window joints; their parent joint is one the game places itself, for the Vitello's door hinge, and the Furai's hinge lies about 80 cm further in. My pictures showed only the far door, so I missed it. The build from before (`vfs-port/build/startup-furai2-before24`) does not have this fault, but none of that day's fixes either.
  - **25 Dec, in the car:** the glass sits in its frame on both sides, doors shut and open, and still breaks in a crash like the Vitello's (E058 d).
  - **26 Dec, confirmed by you:** "everything okay except the headlight".
- [x] **33. The wing does not stay on the engine cover when it opens.** Seen in run `ft6b`: the wing goes up with the cover, its two struts stay on the body.
  - **25 Dec, in the car:** the two struts now hang on the cover and go up with the wing (E058 b).
  - **26 Dec, confirmed by you:** "everything okay except the headlight".
- [x] **34. The nose trunk's hinges are not attached to the chassis.** The lid was cut out of a closed shell; no hinge parts were ever modelled.
  - **25 Dec, in the car:** the lid turns on its own rear edge and stays on the body, no gap at any angle. No hinges, as you said (E058 c).
  - **26 Dec, confirmed by you:** "everything okay except the headlight".
- [x] **35. The player sometimes gets in through the passenger side** although the driver's side is free. Cause open. First step: the stock Vitello at the same spots.
  - **25 Dec, in the car:** nothing changed, because it is the game's own rule: the player takes the door on their own side and slides across. The stock Vitello does the same at all eight places tried (E058 h).
  - **26 Dec, confirmed by you:** "everything okay except the headlight".
- [ ] **36. The lights look like Christmas lights or LEDs, not like a diffuse lamp.** Follows from the many single glow points (512 on 19 lamps). To look at: the surface behind the lens lit as a whole, fewer and larger glows, the light cast on the road. Lead from Vice City Studio's notes, untested: the glowing part of a stock lamp is a surface of its own behind the glass. **Second lead (24 Dec, measured):** the car still carries the Vitello's lamp areas, (0.0159 m2 against 0.0047 in the list). **Corrected in the car on 24 Dec, evening:** headlamp lens 16 to 19 % darker, inside better visible; no change at the tail, so this isn't the cure (old set: `vfs-port/build/startup-furai2-beforelamps`). **Third lead, most likely the cause:** only 3 of the Furai's 23 lamps have a glowing surface, the Vitello has 22 of 23. The bars are drawn by the glow points alone.
  - **25 Dec, in the car, not good enough (you still saw "Christmas lights" and darker spots):** the bars glow as smooth lines. The cause was that every point of a lens named the same place on the row of glow points (E058 e). Left to know: by day the unlit rear bars look white on both sides, and braking and indicating add shorter lines that cross the bars.
  - **26 Dec (E068):** new lamps ready, not in your car: a glow point every 10 mm instead of 27 to 119, and the headlamp lit as one surface instead of seven dots. They stay in place after a 90 km/h crash. **One gap of about 1.5 cm is left** at night in the lower nose line where the indicator crosses it, so it didn't pass my own limit. A drawing from the file says one more step closes it; that would be a fifth try, so you decide.
  - **26 Dec, afternoon: in your car (E073).** All light lines run through, by night and day, left and right: day lines, tail bars, brake lines, turn signals, hazard lights, side strips. The breaks came from dark holders in front of the lines, not from the glow points. After a 90 km/h crash everything stays in place. Waits for your drive.

- [ ] **37. Sound (your choice, 25 Dec): the Furia's.** In the car. Revving it is as loud as the stock Furia and close to it in tone. Your mix of three cars made the game crash and was given up (E058 f, f2).
- [ ] **38. Far shape of its own (your yes, 25 Dec).** In the car: right after a spawn the Furai fades in with its own outline (E058 a).

## Changing the donor (measured 2026-12-22 from the stock files)

Chosen by the user: **Pegassi Vitello**. An unmodified copy under its own name works in game (wheels, doors, engine cover, boot, name). The Furai is on it since 2026-12-22. Notes: `vfs-port/forge-linux/notes/vitello-donor.md`. Heights and seat positions are metres from the wheel centres / the middle of the wheelbase, the Furai scaled to each wheelbase.

| | Furai | Phoenix (now) | Itali RSX | Thrax | Emerus | Vitello |
|---|---|---|---|---|---|---|
| Hood (`bonnet`) | rear engine | front | rear engine | none | none | rear engine, 50 deg |
| Trunk (`boot`, storage) | - | rear | nose | nose | none | nose, 50 deg |
| Door hinge in the model | butterfly | upright | upright | upright | upright | **leaning, swings up** |
| Seating/entry layout | - | f55e6dcf (we borrow 8b20ea40) | 8b20ea40 | 8b20ea40 | 8b20ea40 | **d9d664fe** (also `infernus2`) |
| Highest point of the body | ~0.65 roof, 0.73 scoop | 0.93 | 0.84 | 0.89 | 0.88 | **0.79** |
| Driver ahead of the middle | 0.45 | -0.15 | 0.25 | 0.19 | 0.26 (from -0.02, axles sit further back) | 0.15 |
| Rear tyre radius / half width | 0.34 / 0.16 | 0.324 / 0.112 | 0.355 / 0.160 | 0.355 / 0.175 | 0.341 / 0.157 | 0.360 / 0.168 |

- Item 1: the Furai's rear tyres are about 9 cm wider and 3 cm taller than the Phoenix's, a likely cause. Any of the four supercars has room for them.
- Item 5: the Vitello and the RSX have exactly the wanted roles. On the Thrax only the nose opens, on the Emerus nothing does.
- Item 3: the Vitello's own layout is the only one here made for doors that swing up (inferred from the hinges, not watched). It is still left-hand drive, so the right-hand seat stays a separate problem.
- Item 6: a lower collision shape and a seat that is moved less should help; the cause is not proven.
- Items 2 and 4 do not depend on the donor: put the rims back on the `wheel_*` joints, and test the game's own first person.

Work it needs: Forge knows only Phoenix and Deviant (PR #29 adds the RSX, fixed body only). Done for the Vitello: pinned entries and startup data. Still needed: a skeleton without `door_droop_*` joints (Forge demands them), and our door, lid, seat and prop code ported from the Phoenix's tables.
Decoded files: `~/.cache/donors` (private, stock game data). Scripts: `vehicle-research/tools/`; `rtread ... at <offset>` names the entry at an archive offset.
Locations: `levels.rpf` Thrax base 0x10e3dcf000 rows 182/275/263, Emerus same base rows 171/136/49, Vitello base 0x1142280000 rows 324/361/243 (base/hi/mid). `packs.rpf` base 0x8ac6000: handling rows 377/711/1903. Rows 1758/1611/51 also carry the model IDs, but the RSX's pinned info entry (row 1173) does not. Confirmed info rows: Vitello 344, Thrax 1039, Emerus 251, RSX 1173.
