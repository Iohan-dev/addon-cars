+++
claim = "A part model is a small model of its own. It is fixed to a named joint of the car and hides named joints of the car, so that the original piece disappears. Most bring collision shapes and a damage cage of their own, and that cage is a copy of the cage of the car's body that carries the part. In a crash the part follows that body, also when it comes off."
system = "workshop"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus"]
scope = "any vehicle"
depends_on = ["WOR-002", "SKE-001"]
affects = ["SKE-006"]
unknown = ["How far a part is dented itself", "Parts on lids, wings and joints of their own in a crash"]

[[evidence]]
kind = "game"
experiment = "E040-own-part.md"
runs = 4
seen = "pc11, pc12, pc21, pc22: splitter and canards leave the car with the front bumper in five crashes of five and lie on the ground with it; on a loosened bumper they move with it (one car, two knocks); the spoiler on the chassis stays"

[[evidence]]
kind = "command"
run = 'python mods.py --models vitello phoenix deviant schafter3 italirsx thrax emerus'
expect = 'vitello: 48 part models, fixed to 7 joints, hiding 4[\s\S]*fixed to: Chassis 185, bumper_f 39[\s\S]*hidden: boot_mesh 13, exhaust_pipe_lr 13'

[[evidence]]
kind = "command"
run = 'python partfiles.py vitello --each'
expect = 'vitello_bonnet_01 +on Boot +no collision, cage[\s\S]*vitello: 45 part files; collision, cage 37; collision, no cage 5; no collision, cage 3'

[[evidence]]
kind = "command"
run = 'python partfiles.py vitello --cage'
expect = 'cages: no such body 3, same as bumper_f 9, same as bumper_r 2, same as chassis 26'

[[evidence]]
kind = "command"
run = 'python partfiles.py emerus --cage'
expect = 'emerus: 38 part files; .*cages: same as bumper_f 3, same as bumper_r 2, same as chassis 24, same as wing_lf 3, same as wing_rf 3$'
+++
The record is `CVehicleModElementData`: field `079baba7` is the joint, `hideBones` the hidden joints, `Asset` the model.
This is why a car has pairs such as `boot` and `boot_mesh`: the lid turns with `boot`, the visible panel hangs on `boot_mesh` and can be taken away while a replacement is fixed to `boot`.

The model file is a small fragment like the car's own file, with one group and 1 to 11 collision shapes. The bonnets have a cage but no shapes: the car's own shape of the lid stays. The parts on an attach joint of their own (spoiler `histr_16`, exhausts, bonnet lamps) have shapes but no cage. The other six cars show the same pattern; on the older models (`phoenix`, `deviant`) more parts lack one of the two (`tools/partfiles.py CAR`).

The copy of the cage has the same nodes, moved to the joint of the part. This holds for every part with a cage on all seven cars but the Vitello's three bonnets. So a new part needs the cage of its carrier, and a part of the donor fits only while the new car keeps the donor's cage.

Names found by trying words and checked against the part lists: `vitello_bonnet_01` to `_03`, `vitello_spoiler_histr_12`, `_13`, `_16`, `vitello_exhaust_histr_01`.

**For producers:** put exchangeable pieces (lid panels, bumpers, exhaust tips, spoiler) on the joints of that name, and leave `mod_*_attach` joints where a part should sit.
