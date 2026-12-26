+++
claim = "A script mod can put an add-on car into traffic without changing any table: it creates the car near the player, seats a civilian and gives a driving task. Three at once work, and once released they drive on as ordinary traffic until the game removes them out of sight."
system = "traffic"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["TRA-001", "TRA-003"]
affects = []
unknown = ["More than three at once"]

[[evidence]]
kind = "game"
experiment = "E044-long-drive.md"
runs = 3
seen = "ld1, ld3, ld4: a created driver takes a Vitello copy through downtown traffic for 80 s, 297 to 583 m without a crash"

[[evidence]]
kind = "record"
source = "DEADSH beta 1.0.0.0, strings and settings of its traffic script: one attempt at a time, limits for memory, distance and missions; the file was read, never run"

[[evidence]]
kind = "game"
experiment = "E044-long-drive.md"
runs = 2
seen = "th3, th4: three copies with drivers 92 to 150 m away after 25 s; released, they drive on and vanish after 36 s or more, at 129 m or more from the player; stock cars alike"
+++
The other way, a row in a street group, needs a change in `data.rpf` (TRA-001) and the user's decision.

Each step was shown to work on an add-on by itself (TRA-003): create the car, create a person, seat it, give the task. It also works beside running traffic for 80 s (E044), with the player in the car.

**The driver is invisible at first.** A person made by script arrives hidden; without `SET_ENTITY_VISIBLE` the car drives with an empty seat (E044, `dv1` against `dv2`). Seat only the person you made: a passer-by put at the wheel gets out again after some 20 s (`dv3`, `ld2`). With both done, the user judged the positions of driver and passenger as good (pictures, 24 December 2026).

**For producers of a traffic mod:** show the driver, ask for one car per script step (two requests in one instant gave one car), and release car and driver (`SET_ENTITY_AS_MISSION_ENTITY`, then `SET_ENTITY_AS_NO_LONGER_NEEDED`), so that the game cleans up by itself.
