+++
claim = "A car's family record lists every part it may wear. Most parts exist only for that car. A part has a slot, a shop item, shop kinds, features and up to several part models of its own."
system = "workshop"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "any vehicle"
depends_on = ["MET-004", "WOR-001"]
affects = ["BUY-001", "WOR-004"]
unknown = ["How a part of another shape dents and collides", "What the features of a part switch on", "What the workshop's menu itself shows; only its list call was tried"]

[[evidence]]
kind = "game"
experiment = "E023-workshop-calls.md"
runs = 2
seen = "wk11, wk12: spoiler, bonnet, roll cage and livery fitted and removed on a copy as on the stock car"

[[evidence]]
kind = "game"
experiment = "E040-own-part.md"
runs = 4
seen = "pa21, pa22, pa31, pa32: the workshop's list call names the parts in the family record of the copy, a new part of its own included, and only for the shop kinds in the part's flags; the new part fills its slot but isn't seen, because its model record was missing"

[[evidence]]
kind = "game"
experiment = "E040-own-part.md"
runs = 2
seen = "pa41, pa42: with a model record the own spoiler is drawn on the copy and on the stock Vitello, goes when taken off, and exactly its three files are read"

[[evidence]]
kind = "game"
experiment = "E062-part-with-own-shape.md"
runs = 2
seen = "ps11, ps12: the own spoiler with a mesh half as wide is drawn in that shape and in the car's paint, on the copy and on the stock Vitello; the stock spoiler after it in full width"

[[evidence]]
kind = "game"
experiment = "E065-part-larger-than-its-box.md"
runs = 4
seen = "ps101, ps102, ps111, ps112: a spoiler twice as wide, 1.1 m beyond the car on each side, is drawn whole while the car is in the picture, with the donor's boxes and with fitted ones alike; with nothing else of the car in the picture it is left out"

[[evidence]]
kind = "code"
rva = ["0x2011050", "0x2e0ef70", "0x3812ec0"]
says = "while the tables load, the model of each element is looked up by name among the model records and kept at +0x28, once; the builder of fitted parts asks for no file when it is 0"

[[evidence]]
kind = "game"
experiment = "E017-looks-and-parts.md"
runs = 2
seen = "wo11, wo12: changing only the part list of a look fits or removes the parts, without new files"

[[evidence]]
kind = "command"
run = 'python mods.py vitello'
expect = '25536 parts, 367 families, 3879 looks[\s\S]*vitello: 138 usable parts in 23 slots[\s\S]*Bonnet +3 parts, +3 only for this car, +3 with a model'
+++
The record is `CVehicleSpecData`, field `usableMods`; the parts are `CVehicleModData`. The body itself is a part too: slot `chassis`, whose only model is the car.
**A part of your own needs four things:** the part (`CVehicleModData`), its element (`CVehicleModElementData`: joint, hidden joints, model name), the **model record** (kind `35113883`: name, three files, box) and the three files `NAME`, `NAME_mid`, `NAME_hi`. `tools/ownpart.py` does it for a copy of a stock part. The mesh may then be another one (E062, `tools/ownshape.py`), also a larger one (E065); after moving vertices its spheres must be made anew (`tools/partboxes.py`, MES-004). Without the model record the part sits in its slot and nothing is drawn, with no message.

A look (`CVehiclePresetData`, `defaultMods`) is a list of parts, one per slot. Slots a car does not have are in `disabledSlots`.
Names found for 79 of the 181 slots are in `tables/slots.tsv` (`tools/slotnames.py`).

An add-on made from a donor has its own family record with the donor's list. A foreign body therefore refers to parts that were made for the donor's shape.
