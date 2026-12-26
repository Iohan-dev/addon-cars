# E031: which record chooses the dials?

- **Question (study 12):** what draws a car's dials, and what must a new dashboard have to show them?
- **Read in the files first:**
  - `instrumentType` of the type record names a dial set. 25 of its 26 values are names from public word lists: `VIT_DECADES_50S` (Phoenix, 14 vehicles), `VIT_DECADES_90S_10S_SET_1` (Asterope, Schafter3, Yosemite, 55), `VIT_HIGH_END_CARS_SET_1` (Vitello, Emerus, Itali RSX, 4), `VIT_HIGH_END_CARS_SET_4` (Thrax, 4), `VIT_TRUCKS_SET_1` (Mule), sets for boats, aircraft and motorcycles. 50 types have none, the Sanchez among them.
  - Every one of the thirteen vehicles except the Sanchez has a small surface with shader `5a693bbe` exactly behind the steering wheel, the dial face. Its first texture is the same on cars with the same dial set, and on the Phoenix, Asterope, Schafter3, Yosemite and Granger it carries the very name of the set.
  - The game file contains `UpdateInstruments` and `vehicle_instruments_%d`.
  - The joint `dials`, present on twelve vehicles, carries no mesh.
- **Hypotheses, most likely first:**
  1. the game draws the dials of the set at run time into the texture that the dial surface names; the type record says which set to draw;
  2. the type record only chooses a scale (numbers, top speed), the picture comes from the material;
  3. the type record concerns the display on screen, not the car.
- **Method:** Vitello copies `vittia0` (unchanged), `vittia1` (`instrumentType` of the Thrax), `vittia2` (of the Phoenix), and the stock Thrax. New view `dials`: over the steering wheel at the dial face. Set `ins1`, runs `in11`, `in12`.
- **Prediction, written before the runs:** the control and the Thrax show lit dials. If hypothesis 1 holds, `vittia1` and `vittia2` show other or dark dials than the control, because their material still names the Vitello's set. If all three copies look alike, 1 is wrong.

**`in11`, 23 December:** the stock Thrax shows a lit dial, all three Vitello copies a black glass, the unchanged one too. So the prediction about the control was wrong and the run can't decide between the hypotheses. New question: is the Vitello's dial dark on the stock car as well, or does an add-on get no dials?

**Next, both runs beside the stock car of the same model:** `in13`: `vittia0` to `vittia2` and the stock Vitello. `in14`: an unchanged Asterope copy and the stock Asterope (a Thrax copy can't be built: `types.sh` stops at "Handling part of unknown size"). **Prediction, written before the runs:** the stock Vitello and the stock Asterope are lit, the copies dark, that is, add-ons get no dials; the Furai's dead fuel gauge (checklist 12) would be the same fault.

**`in13` and `in14`, 23 December: as predicted.** The stock Vitello and the stock Asterope show lit dials, every copy a black glass. An enlarged picture shows more: the copy lacks **every texture of its own**, also the centre screen, the badge on the steering wheel, the marks on its buttons, leather grain, stitching and light trim. Not the dials are missing but the car's textures. `in15`: the same on a Thrax copy (which could be built once the sizes of all handling parts were known, HAN-005).

**Where the textures hang (read in the files):**
- A model names its textures by a 64-bit hash; the pixels lie in the databases `data/ttdb/**.ttpf`, not in the model.
- The table of contents of a game archive has a section with the texture names its files need (73 for the archive of the Vitello), and column `97c27d974803ffec` gives each file a count and a place in a list of one-byte numbers into those names. `vitello_hi`: 60 names, `vitello_mid` 58, `vitello` 25. The 60 hold every one of the 59 names of that section which the material table of `vitello_hi` uses.
- An add-on's files don't come from such an archive. Nobody tells the game to load these textures; only what other files keep loaded can be seen.

**Next, `in16` and `in17`: same copies, only the order changes.** `in16`: stock Vitello first, then `vittia0` while the stock car still stands there. `in17`: `vittia0`, stock Vitello, `vittia1`. **Prediction, written before the runs:** the copy that comes after the stock car has its dials, screen and badge; the copy before it doesn't.

**`in16`, 23 December: as predicted.** The Vitello copy that comes after the stock Vitello has its dials, the badge and the centre screen; nothing in the copy was changed.

**How the game does it (read in the program):** when a model from an archive has loaded, the loader asks the archive for the model's list (`0x518c4c0` counts, `0x4657a0` reads) and hands the names to a request function (`0x2eaeb0`, 41 callers); the request is stored under the model until it is unloaded (`0x528f2e0`). At registration a file is marked only if its source is an archive (kind 9). Files from any other source are never asked.

**The same list can be made from the model itself:** `texturelist.py --check` finds the names in the model files of ten vehicles; they agree with the archive's lists in all 30 files, but for three names: `5d7a3a87cc19967d` is in models and never in a list; `9b9e4c13b447d171` (Vitello) and `e2a94fec5fcbceb5` (Itali RSX, Mule, Sanchez) stand in a list although that model file doesn't name them.

**Cure under test:** the registration mod calls the game's own request function once per add-on, with the names of its three model files (`stage3/textures.rs`, `textures.tsv`). `in18`: `vittia0`, `vittia1` (dial set of the Thrax), then the stock Vitello. `in19`: Asterope copy, then the stock car. `in20` and `in21`: the Furai with and without the request. **Prediction, written before the runs:** both Vitello copies and the Asterope copy have dials, screens and badges without a stock car having been there. `vittia1`: the same picture as `vittia0`, if the dial set only chooses a scale; another picture if hypothesis 1 holds. The Furai: its in-game steering wheel and rims gain detail; its own dial stays dark, since it has no dial surface.

**`in17`, 23 December: as predicted.** The copy before the stock car is dark, the one after it is lit. With `in16` the second proof that only the loading of the textures is missing.

**`in18` and `in19`, 23 December: the request cures it, as predicted.** Both Vitello copies and the Asterope copy show dials, screen, badge and button marks with no stock car there before. `vittia1` with the Thrax's dial set shows the same dial face as `vittia0`: hypothesis 1 is wrong, the picture belongs to the model's material. What the dial set of the type record does is still open: the needle's scale wasn't measured.

**`in20` (request) and `in21` (none), the Furai:** with the request the carbon weave of the front splitter appears and the black trim of splitter and dashboard changes; without it both are smooth black. Rims and steering wheel look the same in both, so that part of the prediction was wrong. The Furai has no dial surface, so its dial stays dark, as predicted.

**Next, `in25`: do the needles move, and does the dial set matter then?** `vittia0`, `vittia1` (dial set of the Thrax), `vittia2` (of the Phoenix) and the stock Vitello, each at rest (`dials`) and at full gas against the handbrake (`dialsrev`). **Prediction, written before the run:** on the stock car and on `vittia0` the needle stands higher at full gas; on `vittia1` and `vittia2` it stands elsewhere or doesn't move, because the set tells the game how to turn revs into needle angles.

`in22` and `in23` (weights "1 tick", "8") are void: with `eye` as the only view the picture was taken before the driver sat. Repeated with `dials` first as `in26` ("1 tick"), `in27` ("8"), `in28` ("8 tick").
**Why these runs:** in `in18` the copies' centre screen and the marks on the steering wheel are blurrier than the stock car's, which stood there last. The request has a weight (`0x528f760`, 0 to 8), which the game itself repeats while a model is in use. **Prediction, written before `in26` to `in28`:** with the weight repeated every tick the copies are as sharp as the stock car; with a weight given once nothing changes.

**`in26`, `in27`, 23 December: the prediction was wrong.** A repeated weight and weight 8 leave the copies as blurry as before. In `in16` and `in17` the copy after the stock car is just as blurry, although the same textures had been sharp a moment earlier. So the weight is not what chooses the sharpness; the game picks a coarse version for add-ons.

**Read in the program after that:** the game keeps the request of a model under its streaming index (`0x528f2e0` writes). Every car in the world looks the request of its model up there (`0x54bd00` by index, 7 callers; `0x4fd09e0` by entity, 5 callers), and the loader waits until those textures are there before a car appears (`0x4e3ee00`). Our own request isn't in that list, so an add-on's cars have none. Likely this is where the game learns which textures are looked at from how near.

**Next, `in29` and `in30`:** two detours answer these lookups with our request, for our models only (`PHOENIX_TEXTURE_LOOKUP=on`). `in29`: as `in27`, only this added. `in30`: Asterope copy, stock Asterope. **Prediction, written before the runs:** the copies' screens and button marks are as sharp as the stock car's.

**`in25`, 23 December: not decided.** At full gas no car shows a needle, the stock Vitello neither, so there is nothing to compare; the three copies look alike whatever their dial set. (The pictures at rest came too early, before the player sat.) What the dial set does stays unknown; it has no visible effect on a parked car. The picture shows the blur of the add-ons best: numbers unreadable on all copies, sharp on the stock car.

**`in29`, 23 December: the prediction was wrong.** Both lookups are answered (log), and the copies are as blurry as before. Second failed try.

**Read in the program after that:** a request is a record of 16 bytes: counters for the levels wanted, weight, a wanted level (0 = all detail, 4 = none), a granted level (starts at 3), and a group of 4 bits. A function shares the texture memory out, group by group, sorted, and lowers the granted level when it runs short (`0x3e44a50`, `0x3e44d50`). The loader takes the group from a table by the kind of the request (`0x655bcf0`): 0 for the first eight kinds, 9 for most others. We ask with 9.

**Next, `in31` and `in32`:** the request with group 0 (`PHOENIX_TEXTURE_GROUP=0`), else as `in18`; `in31` Vitello copies, `in32` Asterope copy. **Prediction, written before the runs:** the copies are as sharp as the stock car. If not, this is the third failed try and the question is closed as unknown.

`in30` (lookups answered, Asterope) is void for the dials: its first view was taken before the player sat.

**`in31` and `in32`, 23 December: the prediction was wrong.** With group 0 the Vitello copies and the Asterope copy are as blurry as with group 9; on the Asterope copy the numbers of both dials can't be read, on the stock car beside it they are sharp. Third failed try, so by the rule of this investigation **the question is closed as unknown**.

- **Excluded as the cause:** the weight and how often it is given (`in26` to `in28`), the two lookups from model to request (`in29`), the group (`in31`, `in32`), missing pixels (the same textures were sharp on the stock car a moment before, `in16`, `in17`).
- **Best guess, not tested:** the game learns from the picture how near a texture is seen, and connects this feedback only with models from an archive.
- **For a producer:** whatever must be readable needs a texture of its own inside the model; the Furai's stickers are sharp that way (MAT-004).
- The switches for weight, lookups and group are out of the mod again; only the plain request stays.

## Second round, 24 December: with the game's own camera

**Why:** Vice City Studio (DVS-code, KNOWLEDGE.md, 20 December) reports that the needles are drawn only in some states of the camera: with a camera made by a script there are none, on stock cars either. Our view `dialsrev` is such a camera, so `in25` could not show a needle. It also reports that the dial set names a film (`vit_*.gfx`) that the game plays into a layer 1 to 1.5 mm in front of the printed dial.

**Method:** the cars of `in25` (`vittia0` unchanged, `vittia1` dial set of the Thrax, `vittia2` of the Phoenix, stock Vitello), the game's own first person, at rest (`first`) and at full gas against the handbrake (`firstrev`). Runs `di1`, `di2`.

**Limits, written before the runs:** the method works if the stock Vitello's needle is seen and stands clearly higher at full gas; else the run doesn't count. The set matters if the needle of `vittia1` or `vittia2` is missing or more than 10 degrees off that of `vittia0` in both runs; it doesn't if all are within 10 degrees in both. After three attempts: unknown.

**Prediction, written before the runs:** the stock car and `vittia0` show a moving needle; `vittia1` and `vittia2` show other needles or none, because their film was drawn for another printed dial.

**`di1`, `di2`, 24 December: the method works, the question stays open here.** The stock Vitello's instruments are live and rise with the gas in both runs. But all three copies show a dead dial, the unchanged `vittia0` too, against the prediction, so nothing can be compared. An add-on gets no film at all. The cause and the answer about the dial set are in E047.
