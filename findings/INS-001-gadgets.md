+++
claim = "Dials, screens and button marks are surfaces of the car's own model with stock textures. They stay black on an add-on until its textures are requested (MAT-005). The moving part (needles, revs, gear, speed) is a film that the dial set of the type record names; it is drawn only for a model that stands in a render-target preset file, so an add-on must bring one."
system = "instruments"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["MAT-005", "MET-003"]
affects = []
unknown = ["Whether the surfaces may be bent; tried only flat, smaller and tilted"]

[[evidence]]
kind = "game"
experiment = "E047-live-dials.md"
runs = 4
seen = "di1, di2: stock Vitello live, all copies dead; dj1, dj2: with a preset file of their own the copies are live, one with the dial set of the Thrax shows the Thrax's needle, one with that of the Phoenix the Phoenix's pointer"

[[evidence]]
kind = "game"
experiment = "E066-dials-in-a-new-dashboard.md"
runs = 2
seen = "dl9, dl10: the Vitello's two dial surfaces on a new body: rev band 1 at rest and 8.2 at full gas, gear, speed and warning lights as bright as on the stock car beside it"

[[evidence]]
kind = "game"
experiment = "E067-dials-in-the-furai.md"
runs = 2
seen = "fd4, fd5: in the Furai at 75 % of their size and tilted by 20 degrees: the same gear, speed, revs and side bars as on the Vitello beside it"

[[evidence]]
kind = "game"
experiment = "E066-dials-in-a-new-dashboard.md"
runs = 4
seen = "dl5, dl6: a second material with the film's picture stays dark; dl7, dl8: with the donor's own material the film is live, but dim and purple while the vertices carry the colours of a car body"

[[evidence]]
kind = "game"
experiment = "E066-dials-in-a-new-dashboard.md"
runs = 1
seen = "dl2: a picture in the file's own list without pixels stops the game as the car appears (loaded texture placed with memory 0x0)"

[[evidence]]
kind = "command"
run = "python dialscreens.py --stock"
expect = '''389 models; vitello yes phoenix yes[\s\S]*; 1 different entry'''

[[evidence]]
kind = "code"
rva = ["0x3d3c3a0", "0x27f93a0", "0x19ea370", "0x25c7720"]
says = "the instrument component of the player's car asks for a film by dial set; the film is tied to the car through tables by model name; 0x25c7720 fills one of them from files of type RENDER_TARGET_PRESET_FILE"

[[evidence]]
kind = "record"
source = "that the dial set names a film drawn in front of the printed dial, and that a script's camera shows none, was learned from Vice City Studio (DVS-code); its code is not used"

[[evidence]]
kind = "game"
experiment = "E031-dials.md"
runs = 2
seen = "in13, in18: a Vitello copy with the dial set of the Thrax shows the same dial face as an unchanged copy, black without the request, lit with it"

[[evidence]]
kind = "command"
run = "python dialsets.py"
expect = '''26 dial sets, 25 with a known name\nvitello set vit_high_end_cars_set_1 face a636be2395781aba.*sanchez set - face -'''

[[evidence]]
kind = "game"
experiment = "E043-tracker.md"
runs = 2
seen = "tk1, tk2: slot tracker holds bcd8a25f on an unchanged copy and on the stock Vitello, nothing on a copy whose look lacks the entry; empty after the remove call; a look put on later changes nothing in this slot"

[[evidence]]
kind = "command"
run = "python mods.py --tracker vitello"
expect = '''672 looks with a tracker: 411 integrated 198 advanced 63 military\nvitello: 20 looks, with a tracker: 539d2986 advanced'''

[[evidence]]
kind = "record"
source = "that a tracker is a part in a slot of its own was learned from Kerosene (ACDevkit, MIT) and real-garages-vi (korpsicle, MIT); their code is not used"

[[evidence]]
kind = "record"
source = "checklist 12 and 13: an add-on inherits the donor's Advanced Tracker; the Furai, whose body has no dial surface, has no working gauge"
+++
**For producers:** `tools/dialscreens.py SET` writes the preset file (one entry per add-on, a copy of the entry all stock vehicles share) and names it in the changeset; `run.py` does it for every run. Keep the dial set of the car whose printed dial you use. **A dashboard of your own** needs both surfaces from a stock car: `tools/dials.py DONOR OUT.glb` writes them (`dial_print`, `dial_film`). Place them together behind the wheel; they may be scaled and tilted, the UV map stays; `newcar.sh`, or `patchset.py SET NEWSET CAR dials DONOR` after another build, gives them the donor's two materials and white vertex colours. One material per file may name the film (`a800afccf01aa36b`): the game draws into the first.

The dial face is a small surface with shader `5a693bbe` right behind the steering wheel. Cars with the same dial set carry the same picture on it. The joint `dials` has no mesh.

**The Advanced Tracker is a part of the look**, like a rim: slot `tracker` (8c570222), items `basic_tracker`, `integrated_tracker`, `advanced_tracker` (bcd8a25f), `military_tracker`. A car has the one that stands in the look it is made with. To leave it out, choose a look without one (`mods.py --tracker CAR`) or replace its entry in the add-on's look (`lab/fields.sh SET "NAME:look.defaultMods[N]=HASH"`, HASH = a part the look lists already). On a car that is already there only the game's remove call takes it off.
