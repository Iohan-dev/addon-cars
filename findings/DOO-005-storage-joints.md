+++
claim = "Items in the trunk need the joints body_storage and chassis_lowlod. Without either the trunk opens and offers its prompts, but nothing lies in it. The joint cargo_volume is not needed for them: its collision part is the box of the load space, which the game marks as such."
system = "doors"
level = "verified"
build = "1.0.2.1"
vehicles = ["phoenix", "vitello"]
scope = "cars"
depends_on = ["SKE-009", "SKE-010"]
affects = []
unknown = ["What a driver or passer-by notices of a missing or wrong cargo_volume box", "Which record decides what a car carries"]

[[evidence]]
kind = "game"
experiment = "E008-hidden-joints.md"
runs = 2
seen = "sj41 and sj42: the car without body_storage empty, the car without cargo_volume holds cash and a gun"

[[evidence]]
kind = "game"
experiment = "E008-hidden-joints.md"
runs = 2
seen = "sj31 and sj32: three cars of each run held cash and a handgun, the car without the joints none"

[[evidence]]
kind = "record"
source = "project log, 22 Dec"

[[evidence]]
kind = "code"
rva = ["0x12a60e0", "0x187e630", "0x6261c0", "0x3872110"]
says = "at set-up every collision part of cargo_volume gets a type flag of its own and the car a mark; for one kind of vehicle, if its box is smaller than 0.4 of the largest chassis_lowlod box, that box is marked as well; two more functions take cargo_volume first and only then the other joints of a list when something is put on or into a vehicle"
[[evidence]]
kind = "game"
experiment = "E057-shared-skeleton.md"
runs = 2
seen = "jx1, jx2, own skeleton numbers: without body_storage or without chassis_lowlod empty, without cargo_volume a gun and cash, like the unchanged copy"

[[evidence]]
kind = "game"
experiment = "E058-furai-fixes.md"
runs = 2
seen = "nl3, nl4: a foreign body whose storage joints lie 27 cm lower than the donor's holds a pistol once the trunk floor of the collision body is lowered as well; nl1, nl2 with the donor's floor: empty"
[[evidence]]
kind = "game"
experiment = "E064-new-car-lamps-and-trunk.md"
runs = 6
seen = "box car with storage 25 cm lower: with the floor alone lowered empty (bt3, bt4), with the top of the wall in front of it lowered as well a pistol (bta1, bta2), with the storage joints 12 cm away from that wall too (btb1, btb2); the same car at the donor's height holds one (bc1, bc2)"

+++

`cargo_volume` is a box, not a place (read in the program, not tried in game). It tells the game where the load space is. **For producers:** a new body with another luggage space should move both joints: `body_storage`, on which the items hang, and `cargo_volume` with its box. **The trunk floor of the collision body must go with them** (`edits.py lift`): items that lie below it are not offered, and the trunk looks empty. The wall one looks over counts as well: if its top stays up over a deep floor and the storage place is close to it, the trunk looks empty too. `newcar.sh` lowers both (tried on the Vitello; for other donors the place of the wall was only checked in the files).
