+++
claim = "The game finds the working parts of a car by joint name. Hide the joint of a door, a lid, a lamp, the driver's seat or the left front wheel and that function is lost, although mesh and collision are still there. Handles, engine and exhaust joints are not needed to enter, sit and drive."
system = "skeleton"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["SKE-008", "SKE-001"]
affects = ["DOO-005", "WHE-004", "SEA-001", "DOO-001", "LAM-002"]
unknown = ["Rear and right-hand joints were not hidden one by one", "What the joints without a visible effect are for"]

[[evidence]]
kind = "game"
experiment = "E008-hidden-joints.md"
runs = 2
seen = "sj11 and sj12, sj22 and sj23, sj33 and sj34 (lamps, at night): same losses each time"
[[evidence]]
kind = "game"
experiment = "E057-shared-skeleton.md"
runs = 2
seen = "each car with its own skeleton numbers: jv1 and jv2 without steering wheel joint the first-person camera sits 69 cm lower; jx1 and jx2 without chassis_lowlod the trunk is empty; jw1 and jw2 without the targets of the suspension arms the wheels lean"
+++
| Joint not found | What is lost |
|---|---|
| `door_dside_f` | the driver's door never opens; people pass through it |
| `seat_dside_f` | the driver is put on the passenger seat |
| `boot`, `bonnet` | no lid moves, no prompt, trunk items fall in front of the car |
| `wheel_lf` | see WHE-004 |
| `taillight_l` | that tail lamp stays dark, also when braking, and throws no light on the ground |
| `headlight_l` | low beam: no glare, dim lens; high beam still shines |
| `body_storage`, `chassis_lowlod` | no items in the trunk (DOO-005) |
| steering wheel | the first-person camera drops into the seat (SEA-002) |
| targets of the suspension arms (`link_*_target_*`, `pushrod_target_*`, `strut_*_target_*`, `shock_*_target_*`) while the arms are found | wheels lean or lie flat |
| `cargo_volume`, door handles, `engine`, exhausts, `chassis_dummy`, `camber_*` | nothing seen |
| 253 of 329 at once, wheels, doors, lids, lamps, seats and panes kept | nothing seen outside a crash (E057) |

The function hangs on the name, so a foreign body must use the stock names. A joint that is moved keeps its function at the new place.
