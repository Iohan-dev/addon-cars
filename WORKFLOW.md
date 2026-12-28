# Workflow: a new vehicle for GTA VI, from an empty folder to a tested car

For a person or an AI agent who knows nothing of how this was found out. Game build 1.0.2.1 on Linux with PengVIn 0.3.1. Follow the steps in order; each names the findings it rests on, the automatic check and what must be true before the next step.

- **Why something is so:** the finding with that ID in `findings/` (overview `findings/INDEX.md`).
- **What may move and what must follow:** `RULES.md`. Read it before step 4.
- **What nobody knows yet:** `OPEN.md`. **Risk** below means: seen to work, reason not proven, so test it on every car.

## What you get

An add-on car under its own name, spawned by a test mod in offline story mode: it can be entered, driven, crashed, resprayed and lit, with moving doors and lids and windows that break. The game's workshop serves it like its donor and can sell parts of your own for it (`IMPORT.md`, chapter 7, WOR-005). A stock vehicle, the **donor**, supplies skeleton, collision, damage cage, seating, animations and everything nobody understands yet. Its sounds do not come along: every add-on sounds like the game's general car (SOU-001). You supply the body, its places and its numbers.

Not possible yet, so don't promise it (`OPEN.md`): an engine sound of its own (the sounds of any stock car can be borrowed in a test run, SOU-002), buying in the shop (works as a test call with three rows in memory, E071; a shop for players is missing, and the car is lost if the game saves without the mod, BUY-001), street traffic (works in a test, as often as each other model of its group, but only with another entry of `data.rpf` changed in memory, TRA-004), a new part for a stock car (E080), motorcycles and lorries with a new body, dials of your own design (a stock car's work in a new dashboard, INS-001), rims of your own that surely turn.

## Rules without exception

1. Never switch off or go around the game's archive signature check, and never change a game archive.
2. Never replace a stock vehicle or use its name.
3. Every game run goes through `run.py`: separate profile, scratch copy of the saves, dry run first. Never point it at real saves or the real mods folder.
4. Game files, stock model data, other people's models and decompiled code stay in private folders and are never committed or shared.
5. The only game data changed in memory is the vehicle table entry of `packs.rpf`. If your idea needs another entry (traffic, shop, sounds), stop and ask the person you work for.
6. Say what you saw. A picture you did not look at is not a passed test; a run with one car proves less than a run beside the stock car.

---

## Step 1. Set up (once, about half an hour of machine time)

You need: Linux, PengVIn with its source, your own copy of the game, Rust, Python 3.11 or newer, git, bubblewrap, about 25 GB.

Follow `kit/README.md`, part "From nothing to a control car". It installs the tools, copies the donor's data into a private folder, builds an unchanged copy of the Vitello and shows it in the game.

| | |
|---|---|
| Findings | LOA-001 to LOA-004 |
| Check | `python3 checks/check_findings.py --fast` ends without problems |
| Accept | the copy and the stock car stand side by side in the picture sheet and look alike; the run says `packs.rpf ... UNCHANGED` |

If the control car fails, stop. Nothing later can be judged without it.

Below, `$PY` is the Python of the kit, as a full path: from the repository's folder `export PY=$PWD/kit/vfs-port/build/forge-venv/bin/python`. `DIR` is your car's own folder outside the repository. Tools run from `tools/`, everything that begins with `tools/` (the lab, `run.py`) from `kit/vfs-port`.

## Step 2. Write the brief

One page in `DIR/brief.md`, before any modelling:

- name, make, year; two-seater, saloon, SUV, pickup or van; where engine and luggage are; number of doors;
- wheelbase, track, length, width, height, tyre size in metres, with the source of each number;
- mass, engine torque or power, drive (rear, front, all), top speed, 0 to 100 km/h;
- which parts must open, which lamps it has, colours;
- where the model comes from (original work, or whose, and what its licence allows). **You have a finished model?** `IMPORT.md` leads from it to `DIR/body.glb` and `DIR/car.toml`, in place of steps 4 and 5.

Mark each number you could not check as unverified. A real car's model by somebody else stays private.

| | |
|---|---|
| Accept | every line filled in or marked as not applicable |

## Step 3. Choose the donor

```sh
$PY stock.py all                     # once: private copies of the thirteen vehicles this work looked at; donors.py knows only copied ones
$PY donors.py WHEELBASE TRACK        # copied vehicles, nearest size first, with the scale your body would get
$PY usable.py NAME                   # may a vehicle's driving profile be copied? if yes, stock.py NAME copies the vehicle and donors.py lists it
```

In this order, because the first ones can't be changed later:

1. same number of doors and seats, and the same kind of seat height (the entry animation and the passenger's feet belong to the donor);
2. engine and luggage at the same ends;
3. every lamp the car needs: a lamp the donor lacks shines all the time (`newcar.py` says so);
4. wheelbase within 5 %, then track, width and roof height. The body is scaled to the donor's wheelbase.

Tested with a new body: `vitello`, `phoenix` (two doors), `asterope2` (saloon), `granger3600lx` (SUV), `yosemite1500` (pickup, no rear lamps of its own), `rumpo` (van). Any other four-wheeled vehicle is a try: do steps 5 to 7 with the box car first. Not for new bodies: `mule` (its cargo body stays), motorcycles.

| | |
|---|---|
| Findings | TYP-004, HAN-005, SEA-004, SEA-007, DOO-001, LAM-007, MES-002 |
| Check | `usable.py NAME` prints its parts; scale between 0.95 and 1.05 |
| Accept | the donor and the reason in one sentence in the brief, with what it will cost (missing lamp, other sill height) |

## Step 4. Drive a box car first

```sh
$PY testbody.py DIR/box DONOR boxcar1
cd ../kit/vfs-port && tools/lab/newcar.sh DIR/box box       # 2 to 3 minutes; must end with "0 failed, ..."
SET=startup-box CMP=DONOR tools/lab/go.sh box1 3 front,right,rear,doors,eye
```

A car of flat boxes in the right layout, sized after the donor. It shows that donor, tools and game work together before you spend time on a body, and it is the best example of the layout: open `DIR/box/body.glb` and `tools/testbody.py`.

| | |
|---|---|
| Findings | E029, E030 |
| Accept | it spawns, the player sits at the wheel, doors and lids open |

## Step 5. Make the body

One file `DIR/body.glb` (glTF binary, metres). In Blender the nose looks along +Y and the right side is +X; export with the usual "+Y up". Write it with a script (Blender's Python, or as `testbody.py` does) so that every change can be repeated. If a person models it by hand, never overwrite their file.

**Objects.** The name says what a thing is; the origin says where. `*` must exist.

| Object | What |
|---|---|
| `body` * (`body.001` ...) | everything that doesn't move, with cabin, underside and engine bay |
| `wheel_lf` `wheel_rf` `wheel_lr` `wheel_rr` * | empties at the hubs. The game puts its own tyres, rims and brakes there |
| `door_l` `door_r`, rear `door_lr` `door_rr` | doors with their inner side |
| `bonnet` | lid over the **engine**, wherever it is; `boot`: lid over the **luggage** |
| `hinge_door_l`, `hinge_bonnet` ... | empty on the hinge line, its own up axis (blue) along the line |
| `windscreen` `windscreen_r` `window_l` `window_r` ... | panes that can break: one object, one material `glass ...`, one skin, roughly flat. Other panes by the donor's joint name (`glass.py DONOR` lists them) |
| `headlight_l` `headlight_hi_l` `drlight_lf` `taillight_l` `brakelight_l` `reversinglight_l` `indicator_lf` `indicator_lr`, and `_r` | lenses, one object and one material `lamp ...` each |
| `steeringwheel` | flat in its own plane, own up axis towards the driver; hands and first-person camera follow it |
| `seat_l` `seat_r` | empties where the stock seat joints are relative to the cushions; `testbody.py` shows the place |
| `pedal_brake` `pedal_gas` | empties at the pads |
| `storage` | empty on the floor in the middle of the luggage space |

**Materials.** The name decides:

| Name | Result |
|---|---|
| `p0 ...`, `p1`, `p5`, `p59` to `p62` | paint: body, lids, doors and wings. Only these can be resprayed |
| `pNN ...` | the donor's own surface number NN: 9 black, 11 and 12 chrome, 23 aluminium, 30 rubber, 31 steel, 40 and up the cabin (`surfaces.py` without a name lists them; with a name it needs that car's copied files). No texture |
| `glass ...`, `lamp ...` | glass; lens, with an emission colour |
| anything else | your own colours and textures: badges, labels, stickers. Keep textures at 1,024 pixels or less |

Prefer the donor's surfaces to your own: they react to dirt, light and paint like stock cars. Their pictures reach an add-on in full detail while the player sits in it (MAT-005), so stock dials and lettering can be read.

**What a body needs that one forgets:**

- **Dials:** `$PY dials.py DONOR dials.glb` writes the donor's two dial surfaces. Import them, place them together behind the wheel where the driver sees them between rim and spoke, and leave UV map, object names (`dial_print`, `dial_film`) and materials as they are; size and tilt are free, for both alike. `newcar.sh` ties them to the game (E066, E067).
- **Inner skins.** A surface is seen from its front only. Roof, doors, lids and pillars need an inner side, or one looks through them from the cabin.
- **Something under each lid:** a tub for the luggage, a bay round the engine. The donor's engine stays and may stick out of a low lid.
- **Even, fairly small faces.** A panel dents only where it has vertices: edges of about 6 cm. Under 60,000 vertices in all is safe; `checkcar.py` compares with the donor.
- **Gaps:** 4 to 6 mm round doors and lids; wheel arches with room for steering and springs (about 6 cm round the tyre).
- **Outline close to the donor's.** Collision and damage cage keep the donor's shape. A lid or door more than 5 cm outside the cage of the donor's own is refused by the compiler; a saloon's boot, whose cage is bent like an L, is the usual case. What sticks out passes through walls and doesn't dent.
- **The driver's leg.** Sill and door opening not higher or wider than the donor's; footwell free round the donor's pedals and in front of the passenger.

Put facts into `DIR/car.toml`:

```toml
model = "mycar01"       # 7 to 31 small letters, digits and _; no stock name, never changed later
name = "Road Car"
make = "Maker"
year = 1989
donor = "vitello"
body = "body.glb"

[handling]              # optional, step 8
# fMass = 1200

[angles]                # optional: how far something opens, in degrees
# door_l = 60
```

| | |
|---|---|
| Findings | SKE-002, SKE-009, MAT-002, MAT-004, DOO-001, DOO-002, GLA-002, SEA-001, SEA-002, SEA-003, DAM-003, WHE-002, E029 |
| Check | `tools/lab/newcar.sh --check DIR` (from `kit/vfs-port`, under a minute): no `FAIL`. It names missing objects, wrong axes, hinges that can't work, lids and doors too far from the donor's, lenses the donor has no lamp for, and the share outside the damage cage |
| Accept | you looked at the body (Blender or any glTF viewer) from six sides and from the driver's eye, next to a reference picture; at most 3 % of it outside the damage cage, or the reason noted |

## Step 6. Build

```sh
tools/lab/newcar.sh DIR mycar            # from kit/vfs-port
```

It writes the project, compiles it, registers it beside the test car, hangs lenses on the donor's lamps, spreads their glow points, lists the textures and checks the result. The set is `build/startup-mycar`. Never edit a built set by hand; change model or `car.toml` and build again.

| | |
|---|---|
| Findings | LOA-001 to LOA-004, LOA-009, DAM-001, DAM-002, COL-001, LAM-002, LAM-006, LAM-007, MES-003, MET-009, WHE-001 |
| Check | the last lines: `checkcar.py` with **0 failed**. Read every `WARN`; the finding behind it says what will be missing |
| Accept | 0 failed; each warning fixed or written down as accepted |

If the compiler stops, read `DIR/build.log` from the end. A message about a donor's joint or lid usually means that the model asks for something the donor doesn't have.

## Step 7. Test in the game

Always beside the donor (`CMP=DONOR`), so that a fault of the test or of the game shows on both. One run takes 2 to 5 minutes. Put several runs into the queue and look at their sheets together:

```sh
tools/lab/queue.sh add my-day startup-mycar 3 front,left,rear,doors,wheelfl,dash,eye,seat CMP=DONOR
tools/lab/queue.sh add my-in startup-mycar 4 out,in,in2,in3 CMP=DONOR
tools/lab/queue.sh add my-night startup-mycar 4 front,stop,brake,blink,blinkhazard,blinkhazardrear,beam,rear CMP=DONOR PHOENIX_CLOCK=22:00
tools/lab/queue.sh add my-lamps startup-mycar 3 lampnear,stripnear,tailnear,beamnear CMP=DONOR PHOENIX_CLOCK=22:00
tools/lab/queue.sh add my-drive startup-mycar 8 sprint,circle,circleright,crawl CMP=DONOR
tools/lab/queue.sh add my-crash startup-mycar 8 tryfacts,crash,after CMP=DONOR
tools/lab/queue.sh add my-far startup-mycar 3 far10,far22,far45,far80 CMP=DONOR
tools/lab/queue.sh add my-alone startup-mycar 5 dash,dials,eye CMP=
tools/lab/queue.sh work
build/forge-venv/bin/python tools/lab/sheet.py day.png front,left,rear,doors,eye my-day
```

The test place lies on a runway: about 46 s after the spawn an airliner lands and rolls over it. A car flung away in a view that long is no fault of the car; look at the pictures (`PHOENIX_KEEP=1`). Aircraft also hit cars much earlier (`tb0`, `tb4`, `fi1`).

The game writes its prompts at the bottom right of the picture. Look there at full size before noting that a prompt is missing (E074).

The first view of a run is taken before the player sits: begin with an outside view, or with `dash` when all others are inside.

**First every time:** `build/lab/runs/NAME.out` must say `exit=0`, `packs.rpf ... UNCHANGED` and no `unhandled exception`. Then the pictures.

| Run | Accept when | If not |
|---|---|---|
| day | paint, trim and glass right from all sides; no holes; lids and doors open flat, about their hinges; rims face out | table below |
| eye, seat | road visible over the wheel rim; both hands on the rim; hips in the seat, head below the roof | move `steeringwheel`, `seat_l` |
| in | the player opens the door, gets in and out; legs through the sill are a **limit** if the sill is higher than the donor's | lower the sill, or another donor |
| night | each lamp lights its own lens without a break; brake lamps only while braking; the left indicators flash in `blink` and `blinkrear`, both sides in `blinkhazard` and `blinkhazardrear` | step 5 lens names |
| drive | four wheels turn; numbers from `measure.py` near the brief | step 8 |
| crash | dents where it was hit, some windows broken, nothing jumps to another place | table below |
| far | same outline at every distance, no missing part, no comb | build again; vertices |
| alone | dials, carbon, badges and leather not plain black, **without** the donor near by | textures, table below |

A crash differs from run to run by a factor of four, and one where the car comes in turned by more than 3 degrees costs far more (DAM-008). Judge what happens at all, not how much, and repeat a crash before you call it a fault.

### Symptom, cause, cure

| You see | Cause | Cure | Finding |
|---|---|---|---|
| nothing spawns | a record or the base file is missing | `checkcar.py`, run log | LOA-001 |
| the game hangs while loading | a joint can't be found | never edit joints; build again | SKE-008 |
| another car, even a stock one, loses its wheels after yours has spawned | your car renames or hides joints but keeps the donor's three skeleton numbers | give it numbers of its own, or keep the names | SKE-010 |
| a crash when another car of the donor's kind is around | the handling file carries the donor's name | `checkcar.py`; build with the patched compiler | LOA-005 |
| part of the body missing | seen from its back, or on a joint that isn't listed | turn the faces; inner skin | SKE-002 |
| a door or lid like a comb, a lens drawn out like a rod | joint numbers read with the wrong width | patches missing in the compiler; run `setup.sh` again | MES-003 |
| surfaces plain black or smooth that should have grain, dials dark | textures not asked for | `texturelist.py`, `textures.tsv` in the set; `PHOENIX_TEXTURES` not `off` | MAT-005 |
| for a second after the spawn the car looks like its donor | the far shape is still the donor's | `farshape.py`, then `ownfar.py` (their first lines say how); the car's model name must be as long as the stock name in the frame file; needs stage 3 | LOA-006 |
| invisible for a second after the spawn | a far shape of its own, but stage 3 didn't fill its batch | `batches of far shapes` in `stage3.log`; or a stock car's name with `setfield.py` | LOA-006 |
| dials lit but needles, gear and speed missing | no render-target preset for the model | `dialscreens.py SET` (run.py does it); `PHOENIX_DIALS` not `off` | INS-001 |
| the same in a dashboard of your own, or needles dim and purple | the surfaces have materials or vertex colours of their own | `patchset.py SET NEWSET CAR dials DONOR` | INS-001 |
| whole pieces of the body vanish near the edge of the picture | vertices moved in a finished file, the spheres of their triangle groups not | `checkcar.py`; build again, or for a part `partboxes.py SET NEWSET PART` | MES-004 |
| needles in the wrong place on the dial | dial set of another car | `instrumentType` of the car whose printed dial it is | INS-001 |
| stock dials or screens lit but blurred | the registration mod asked for the coarse version | a mod built before 24 Dec 2026: build it again; `PHOENIX_TEXTURE_LEVEL` not set; `PHOENIX_TEXTURE_LOG=1` shows the levels | MAT-005 |
| things from the trunk stick out of the tail | the storage place is behind the floor of your luggage space | move `storage` | DOO-005 |
| the trunk opens but is always empty | the storage joints were moved below the donor's trunk floor, or close behind the wall one looks over; both stay in the collision body | `newcar.sh` lowers floor and wall with `storage` by itself. If it is still empty: move `storage` 10 cm away from the wall. By hand: `patchset.py SET OUT CAR lift X0,X1,Y0,Y1,Z0,Z1 X,Y,Z` | DOO-005 |
| trunk holds too much or too little | the donor's trunk size | field `90fd77d1` of the type record: 2, 4, 6, 8 or 10 places | DOO-007 |
| lid without a prompt | wrong name: `bonnet` is the engine's lid | rename | DOO-001 |
| lid opens at the wrong end or into the car | hinge line | move or turn `hinge_...` | DOO-002 |
| wheels too large or small, car too high or low | the donor's tyre discs in the collision data | set their radius to your tyre's | WHE-001 |
| tyre's wall too thick or too thin | rim size of the look | slot `wheel_rim_size` of the look, 0.50 to 0.90 of the tyre; the car's height stays | WHE-001 |
| huge brakes, right rims inside out | no wheel table | build with `newcar.sh` | WHE-001 |
| lens glares or stays dim, light on the ground is right | the lamp list still holds the donor's lens areas | `lampsizes.py --fix-set SET CAR`; `newcar.sh` does it | LAM-004 |
| lens always lit | the donor has no such lamp | plain glass, or another donor | LAM-002 |
| lens dark, dots of light beside the car | lens name, or points not moved | names of step 5; `checkcar.py` | LAM-002, LAM-006 |
| a long lamp looks like a string of bulbs | glow points more than 10 mm apart, or every corner of the lens names the same place on their row; from 6 m it looks right, so look from 2 m (`lampnear`, `stripnear`, `tailnear`) | `newcar.sh` builds lenses of 25 cm or more, four times as long as wide, like stock strips. Make the lens one long piece | LAM-006, LAM-007 |
| a dark spot in a lit line | another strip crosses in front of it, unlit | lead the unlit one behind the lit one over the whole crossing, not only at one corner (E068) | LAM-006 |
| a lens is blotchy by day | its corners have picture coordinates or colours of their own | one coordinate and one colour for all, as `edits.py lenses` writes them | LAM-006 |
| white dots in a headlamp with high beam | points without a surface | one point with the lens as its surface; high and low beam share the lens, half each | LAM-007 |
| a pane hangs beside its frame | the game places `window_*_mover` itself with the donor's numbers | leave the mover as the donor has it, put the step on the window joint below | SKE-003 |
| windows never break, shots leave no mark on them | pane made of two objects or materials | one object per pane | GLA-002 |
| a part jumps in the first crash | its place in the damage cage is old | `checkcar.py`, damage lines | DAM-002 |
| bumper, mirror or wing falls off too easily | its mounts start worn, or were not taken from the donor | `$PY mounts.py DONOR` shows how the donor's are held; `newcar.sh` takes them over | DAM-010 |
| the display shows the donor's name | the spec record has a name of its own | build with `newcar.sh` | MET-009 |
| passenger's feet through the floor | the pose of the donor's layout; seat and floor don't move the feet | footwell where the donor's passenger has the feet, or another stock layout | SEA-003 |
| rear cover pops up after a crash | stock cars do it too | leave it | DOO-004 |
| engine warning only when nearly dead | stock cars do it too | leave it | DAM-005 |

A cure is one change. Build, run the same view again, compare with the old picture. After three failed tries on one fault, stop: write it down as open and choose a way without it.

## Step 8. Make it drive like the brief

The car starts with the donor's profile. Set `[handling]` in `car.toml` in this order, one build per step:

1. `fMass` from the brief.
2. Engine torque: multiply it by the same factor as the mass to keep the donor's acceleration, then by what the brief wants. Torque is absolute.
3. Grip and steering lock: compare `circle` and `crawl` with the donor.
4. Drag, for the top speed.
5. Height of the centre of mass: only small steps, a high one rolls the car over.

What each field does and the tested ranges are in `findings/HAN-004-effects.md`. `newcar.sh` stops at a field the compiler doesn't take, among them drag and the centre of mass, and with other donors than Vitello, Phoenix, Schafter and Itali RSX it may take none: change those in the built set with `setfield.py SET NEWSET CAR:handling.FIELD=VALUE`. Leave every other value as the donor has it.

| | |
|---|---|
| Findings | HAN-002, HAN-004, WHE-004 |
| Check | `$PY tools/lab/measure.py RUN1 RUN2` (from `kit/vfs-port`): prints car and donor, and the spread between the runs |
| Accept | the numbers of the brief within 10 %, as far as they can be measured, or the limit noted; no roll-over in both circles; it brakes straight |

`sprint` holds full gas for 7 seconds and then brakes. That gives the times to 10 and 20 m/s, for a fast car also to 27.8 m/s (100 km/h), and the speed after 7 s. The throttle comes 1.0 s after the view begins: take that second off, or let `fidelity.py` do it (E088). A saloon reaches about 19 m/s in that time. For such a car compare with the donor and work out the ratio; the time to 100 km/h and the top speed are for the person's own drive (step 9).

### If the brief asks for a second look

The set must hold the car twice, the second time as a spare that is never spawned: give the spare a folder and a model name of its own, compile both, then in one workspace `forge-linux/compile.py install PACKAGE` for each and `compile.py startup OUT` once. No single command does this for a new body yet; the copies of a stock car that `tools/lab/edits.sh SET NAME1= NAME2=` makes are ready at once and good for trying it out. The set lies in `kit/vfs-port/build/`; `queue.sh` takes its folder name, the tools the path. Then:

```sh
$PY mods.py --slot SLOT DONOR                                    # the donor's parts and their hashes
$PY ownlook.py SET NEWSET CAR SPARE PART...                      # SPARE's look becomes the second look of CAR; prints its hash
tools/lab/queue.sh add my-looks NEWSET 8 trylooks CMP=DONOR PHOENIX_LOOKS=SECOND,FIRST,SECOND
```

`SECOND` is what `ownlook.py` prints; `FIRST` is the look the run's log names when the car is made.

Accept when body and parts are there with each look, and the first look comes back. Never copy the part list of a stock look: it names the donor's body, and yours disappears for good (WOR-001). The donor's parts fit the donor's shape.

### If the brief asks for a workshop part of its own

Build the car with a spare, as for the second look. The car's model name must be as long as the donor's. `SLOT` and the parts are hashes in hex, as `mods.py` prints them. Then:

```sh
$PY ownpart.py SET NEWSET CAR SPARE PART                         # PART: the donor's part to copy; prints the new part's hash
tools/lab/queue.sh add my-part NEWSET 8 tryparts CMP=DONOR PHOENIX_PARTS=SLOT:NEW,SLOT:NEW,SLOT:0,SLOT:0,SLOT:PART,SLOT:PART
```

Accept when the new part is seen, goes when taken off, and the run's `addon_reads` rise by the size of its three files. The last point matters while the part still looks like the donor's. Nothing seen and no bytes read: its model record is missing (WOR-002). The part may have another shape than the one it was copied from (E062: `ownshape.py` makes it narrower; the game draws it so, in the car's paint) and may be wider (E065); run `partboxes.py SET NEWSET PART` after moving vertices, or pieces vanish near the picture's edge (MES-004). Making a new mesh for a part in Blender has no tool yet.

## Step 9. Hand over

1. Build once more from `body.glb` and `car.toml` alone and repeat all runs of step 7.
2. Write `DIR/report.md`: donor, each acceptance line with the run and picture that shows it, accepted warnings, limits, and what only a person can judge.
3. Let the person drive: from `kit/vfs-port`, `PHOENIX_STARTUP=build/startup-NAME python3 tools/run.py play --run`, with scratch saves. Ask them to look at: how it feels, **how it sounds** (no test here can hear; to let them compare, add `PHOENIX_SOUND_AS=CAR=DONOR` to a test run, both as hashes in hex: `mmh3.hash64` of the car's name, `joaat` (in `tools/meta.py`) of the stock car's), getting in as a passenger, driving in the city, wheels at full lock over kerbs.
4. Put the car into the garage of the test save: `tools/lab/garage.sh SET` buys every car of the set and keeps the save; `play` starts from it and keeps what the player does (E086, `IMPORT.md`, chapter 8). In the workshop they can then try every part.
5. A real car: print the car card (`fidelity.py`, E088) into the report.
6. Tell them: on their **own** saves, do not store an add-on as an owned car. Loaded and saved once without the mod, the car is lost (E071). A story save made while sitting in one is safe (LOA-008).

| | |
|---|---|
| Accept | the report names no line as passed that has no picture or number behind it, and the person has driven the car |

## If you learn something new

A fault that isn't in the table is worth more than the car. Write an experiment (`experiments/`): question, prediction **before** the run, one change, a control, the result, also when you were wrong. A finding becomes *verified* only after two runs. `python3 checks/check_findings.py` must pass before you commit.
