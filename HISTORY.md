# History, 21 to 26 December 2026

What was tried, in order, including what failed. Numbers like E058 are files in `experiments/`, codes like LAM-006 files in `findings/`.

## 21 December: a new car in the game, on Linux

- **Goal:** native-quality add-on cars, later sold in the game's phone shops and seen in traffic. The first car is an original design, the [1977 Imponte Phoenix GT](cars/phoenix-gt/README.md).
- **No Linux way existed.** VISE could register vehicles on Windows without touching signatures. Its method was ported to a PengVIn mod in small steps: check the addresses (stage 1), watch when the game reads its vehicle list (stage 2), register (stage 3).
- **Vehicle Forge on Linux:** its compiler helpers were ported and run without a window ([forge-linux](kit/vfs-port/forge-linux/README.md)).
- **The one obstacle:** the vehicle table is read from a fixed place in `packs.rpf`, past every file name. It is replaced in memory while being read, after a hash check. The archive stays as it was.
- **Result:** the Phoenix GT spawns, seats the player and drives; all 327 stock vehicles of this build are unchanged. A save made in it loads with and without the add-on. Its name shows in the game's own panel.
- **What failed:** physics numbers of our own (replaced by the stock Phoenix's), and the look. Smoother edges and the game's own materials helped, but the body stayed far from the game's quality.

## 22 December: a port instead of an original

- The Phoenix GT was put on hold. A GTA V mod of the Mazda Furai took its place, **as a port, not an import:** as true to the real car as the game allows. The model stays private.
- On the Phoenix's skeleton nearly everything was wrong: tyres in the body, rims standing still, wrong lid roles, the player through the roof in a crash. A supercar donor with the engine behind, doors that swing up and a nose trunk fitted far better: the **Pegassi Vitello** (patches in `kit/vfs-port/forge-linux`).
- Found on the way: every joint is stored twice, the second time as a place in a damage cage. Left at the donor's place, parts jump in the first crash (DAM-002).
- Since then the car is edited in Blender and built by one command.

## 23 December: stop and find out why

- Too many cures were guesses, so a systematic investigation took over: one claim per file, each with evidence that can be repeated, one change at a time beside an unchanged control car. [RESEARCH.md](RESEARCH.md) explains the levels.
- **Found:** a copied handling file keeps the donor's name and can crash the game (LOA-005); stock textures are only loaded for cars from the game's archives (MAT-005); glow points of lamps stand in a catalogue, not in the model (LAM-006).
- At night the first [WORKFLOW.md](WORKFLOW.md) was written and tried with cars made of boxes on six donors.

## 24 December: the list of open questions

- 37 ranked questions worked through (E033 to E057). Answered among others: dials, own window glass, trunk, borrowed engine sounds, traffic, workshop parts, far shape.
- A person heard three cars blind and named them right nine times out of nine (SOU-002).
- After three failed attempts a question is written down as open. That happened to rims of our own: they stand still on about 3 of 162 spawns (WHE-003).

## 25 December: cures into the car

- The Furai got wing struts on the engine cover, a nose trunk that stays attached, door glass in its frame, light strips, a trunk that holds things, the Furia's sounds and a far shape of its own (E058).
- Thirteen seating layouts were tried for the passenger's feet. None fits the narrow cockpit.
- Parts of our own shape (E062, E065), working dials in a new dashboard (E066, E067), trunk sizes (E059), and how the game finds a price (E060, only read).
- **Judged by the person driving it:** all fine except the headlights, which look like a string of bulbs. The test pictures had been taken from too far away to show it. Stock strips have a glow point every 10 mm, ours one every 27 to 119 mm.

## 26 December: even lamps, a footwell, and a way in for other models

- **Lamps (E068):** a glow point every 10 mm and a headlamp lit as one surface. The dots are gone. One gap of 1.5 cm is left where two light lines cross; four tries didn't close it.
- **Footwell (E069):** pulling single corners of large panels tore the dashboard twice. Dividing the panels first and moving them softly worked: the passenger's legs fit for the first time.
- **Trunk and shop (E070, E071):** the trunk size is one value. A price row added in memory gives the car a price; buying is still refused, because a second list lacks the car.
- **Import (E072):** [IMPORT.md](IMPORT.md) and `tools/importcar.py` take a foreign model into the game with all decisions in one text file. An agent that knew only this folder mapped a car it had never seen, and that car spawns, drives, opens its doors and lights its lamps.
- **Lines without breaks (E073):** the last gap, and breaks in turn signals and brake lines, came from dark holders in front of the lines. A script that looks along the line of sight ([crossings.py](kit/vfs-port/tools/lab/crossings.py)) shows them without the game. Lamps and footwell are now in the car.
- **Stash bags (E074):** with a bag on the shoulder the trunk offers to stow it, on the port as on a stock car. Earlier tests carried no bag, and the prompt at the bottom right of the picture had been overlooked.
- **Buying, once more (E071):** with rows in both lists the price is right. The purchase was refused by a third list, the one of what is unlocked. With a row there too, **the game sold the car:** exact price, one car in the storage, still there after loading. Loaded and saved once without the mod, the car is lost.

## 27 December: the workshop, and a third car

- **The game's workshop takes add-on cars (E076).** It asks the same 402 questions as for the donor and sells the donor's parts at their prices. A crash another project warns of didn't show.
- **Own parts (E077).** `tools/addparts.py` turns a mesh into a part with its own name and price. The first part flew about in pieces: the head of every triangle list says "all corners on one joint", and ours didn't (MES-005).
- **Bought, fitted, saved (E078).** The Furai at 750,000 and a wing at 1,234 were paid to the dollar and are still there after a new start.
- **A road car as a test of the whole way:** a BMW i8 from a GTA V mod (no licence, so nothing of it is in this folder) went from the file to a car with eight own parts, the donor's dials on its own screen (`[dials]`), a narrower track (`[wheels]`, E079) and its real weight and acceleration (E081). It showed what the guide lacked.
- **Own splitters flew into long strips in hard crashes (E082).** Splitting the question in halves with test parts found it: a bumper tears at the borders of three damage cells, and each corner carries a place on a tear map. The tool now cuts shapes at those borders. That made the strips thinner but didn't end them: a front splitter of our own still tears in most hard crashes that knock it off. Open.
- **Not reached: a new part for a stock car (E080).** Three tries, each refused by the mod's own check before it changed anything. The list of parts stands one field further on than thought. (Corrected on 28 December, see there.)

## 28 December: liveries, whole splitters, a card for each car

- **The game's own liveries show on our cars (E087).** The workshop sold them for our cars, but nothing showed. Cause, found one change at a time: a corner wears a livery only if it has a place on the picture *and* a panel number other than 63, and Vehicle Forge writes 63 everywhere. `tools/liverymap.py` gives the places, the patch `livery-panels.patch` the numbers.
- **Splitters no longer tear (E082, fourth try).** They took joint and damage cage from the bumper, which tears into three pieces. With `base` in `addparts.py` they hang on the chassis, like the cars' own noses.
- **A race livery as an extra part (E085).** The Furai comes clean; its stickers, a wing flap, a front splitter and canards are options with own names and prices. The livery is a part of three pieces that carries its own picture; it stands on the workshop's page "Decals", because the page for liveries shows only the game's stripes. All four were bought at their prices and taken off again. On the way: a table between the pools of the vehicle table that must not move (MET-010).
- **Wheels like the real car's (E084).** The i8's wheels stood 3 to 4 cm too far in. Since then real figures come first: `tools/fidelity.py` puts the real car's and the game's side by side (E088). It showed at once that the i8 was a second too quick to 100 km/h, because an earlier measurement had counted from the wrong moment.
- **Cars in the garage (E086).** `garage.sh` buys our cars in a test save; `play` starts from it and keeps the progress.
- **The workshop's stripes on the Furai: cause found (E087, LOA-011).** In about half of the starts a design painted the whole car in one colour. The first two tries were aimed at the wrong pictures. Then a log of the game's own lists showed it: cars made from one donor carry its design records under the same names, and when the game unloads one car it takes its records out *by name*, so it can take the other car's. Our loader now takes out the entry that belongs to the unloaded file. Before: 6 of 12 starts with the fault. Since: 0 of 8, and in four of them the game would have taken the wrong one. Any two add-ons of one donor have this fault.
- **What can go wrong with parts (E089).** A list of risks, most of them tried in the game: all parts on at once, each off and on, the smallest and the largest rim, parts from 80 m, a part that is gone from the set, the same part bought twice. All of these passed. Two faults were found on the way: the game sold its windscreen stickers for our cars and nothing showed (the glass lacked its window number and its place on the picture; `tools/glassmarks.py`, WOR-007), and the game puts any part on any car if a mod asks for it. Still open: after a hard crash the i8 shows thin black strips at its nose, also without any added part.
- **Again not reached: a new part for a stock car (E080, fourth and fifth try).** The fifth found out why: **all thirteen runs had been void.** Our loader takes a part's file only if its name begins with a car of the set, a part for a stock car has another name, and one refused file switches off the whole set. The line that says so stood in a log nobody read. Now a run stops before the game starts if the loader would refuse its set. The lookup of the parts itself works.

## Next

A shop to buy the car in, a part for a stock car (the loader's rule is ready, untested), own workshop parts that wear the liveries too, and imports onto other donors than the Vitello.
