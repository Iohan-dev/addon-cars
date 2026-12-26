+++
claim = "The seating layout decides where the passenger's feet are. The seat joint, the drawn floor, the collision floor and the other type fields don't move them. On an add-on made from a donor they stay where the donor's passenger has them."
system = "seats"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello", "emerus", "mule", "thrax", "italirsx"]
scope = "cars"
depends_on = ["SEA-001", "SEA-004", "SEA-007"]
affects = []
unknown = ["What in the model file shifts the pose by up to 12 cm between stock cars of one layout; no joint they share explains it"]

[[evidence]]
kind = "game"
experiment = "E042-passenger-feet.md"
runs = 2
seen = "fa1, fa2: on a Vitello body the left foot moves by 8.5 cm with the layout of the Emerus and by 30 cm with that of the Mule; fb1, fb2: seat joint 10 cm ahead, hips follow, feet 0 cm"

[[evidence]]
kind = "game"
experiment = "E042-passenger-feet.md"
runs = 6
seen = "fc1 to fc4: drawn floor 10 cm higher, feet 0 cm; fg1, fg2: collision floor 10 cm higher, feet 0 cm"

[[evidence]]
kind = "game"
experiment = "E042-passenger-feet.md"
runs = 1
seen = "fh1: four more layouts, each spawned twice, feet equal to 1 mm; 0.68 to 0.92 m ahead against 0.99 with the Vitello's"

[[evidence]]
kind = "game"
experiment = "E058-furai-fixes.md"
runs = 1
seen = "ly1b, ly1c, ly2b, ly2c: thirteen stock layouts on Vitello copies, each spawned once: left foot 0.29 to 0.39 m from the middle, right foot 0.42 to 0.58 m; none keeps the feet inside a cockpit whose passenger sits 0.19 m from the middle"

[[evidence]]
kind = "record"
source = "fault notes: the Furai's passenger sits 42 cm further ahead than the Vitello's, with the feet at the same place to the centimetre"

[[evidence]]
kind = "game"
experiment = "E069-wider-footwell.md"
runs = 4
seen = "fw10 to fw13: a footwell shaped round the measured legs on a copy of the Furai; the passenger's knee, which went through the dashboard before (fw9), is free, seen from both seats"
+++
Each seat of a layout names an animation set (`layout.py --full CAR`); 28 types share the set of the Deviant, 27 that of the Asterope, 27 that of the Emerus, only the Vitello and one other the Vitello's.

The same Vitello body with seven stock layouts, from the car's origin:

| Layout of | Left foot, ahead / left / up in m | Right foot |
|---|---|---|
| Vitello | 0.990 / -0.377 / -0.089 | |
| Deviant | 0.922 / -0.340 / -0.081 | 0.932 / -0.424 / -0.082 |
| Emerus | 0.910 / -0.349 / -0.061 | |
| Dominator | 0.821 / -0.339 / -0.077 | 0.836 / -0.541 / -0.076 |
| Asterope | 0.818 / -0.339 / -0.078 | 0.832 / -0.541 / -0.076 |
| Mule | 0.692 / -0.318 / -0.068 | |
| Blade | 0.680 / -0.265 / -0.439 | 0.635 / -0.505 / -0.434 |

**A narrow cockpit can't be cured by a layout:** thirteen were tried for the Furai, none brings the passenger's feet further in than 0.29 m (left) and 0.42 m (right).

**For producers:** put the footwell where the donor's passenger has the feet (method for a finished model: E069), or choose another stock layout (`lab/fields.sh SET NAME:type.layout=@CAR`) and measure with the view `swap`. The hips follow the seat joint, the feet don't: a seat moved ahead bends the legs. The layout also brings its own doors, seats and driver's pose, so check those as well (SEA-004).
