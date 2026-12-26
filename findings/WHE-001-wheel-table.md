+++
claim = "Each car has a wheel table in its component catalog. Without it the game draws brakes far too large and faces the right rims inwards. The size of tyre and rim and the ride height come from the tyre disc in the collision data, not from this table."
system = "wheels"
level = "verified"
build = "1.0.2.1"
vehicles = ["vitello"]
scope = "cars"
depends_on = ["LOA-001"]
affects = []
unknown = ["What tyre width, tyre radius and rim radius are used for (no effect seen, E011)", "Whether the width of the tyre comes from the disc too", "Why the smallest disc at the Mule's twin rear wheels is not the brake"]

[[evidence]]
kind = "game"
experiment = "E011-wheel-sizes.md"
runs = 2
seen = "wh11 and wh12: sixth number halved, brake disc half the size; rim width .1, narrower rim"

[[evidence]]
kind = "game"
experiment = "E001-wheel-table.md"
runs = 2

[[evidence]]
kind = "game"
experiment = "E051-tyre-disc-and-joints.md"
runs = 2
seen = "tya1, tya2: tyre discs x1.25 lift the hub by 7 to 8 cm, x0.8 lower it by 5 to 6 cm; tyre and rim are drawn larger and smaller to match"

[[evidence]]
kind = "game"
experiment = "E059-rim-size-and-trunk.md"
runs = 2
seen = "rza1, rza2 and rzb1, rzb2: workshop rim sizes 0.50 and 0.90 on the Furai and the stock Vitello: rim and brake disc smaller and larger, tyre edge and hub height the same within 2 mm"

[[evidence]]
kind = "command"
run = '''python meta.py --catalog vitello'''
expect = '''wheelBone +(wheel_lf|c5632281)\s+wheelWidth +0.255\s+wheelRadius +0.331\s+rimWidth +0.255\s+rimRadius +0.231\s+927fe2cb +0.027\s+d6dd74db +0.16'''

[[evidence]]
kind = "command"
run = 'python brakes.py vitello italirsx asterope2 granger3600lx yosemite1500 rumpo mule'
expect = '26 of 28 the same'
+++

The game program names the numbers of each corner: joint, tyre width, tyre radius, rim width, rim radius, and two without a known name. Those are the brake disc's thickness (927fe2cb) and radius (d6dd74db): they repeat the disc in the collision data to 2 mm on seven vehicles.

In game (E011): the last two numbers and the rim width change what is drawn. Tyre width, tyre radius and rim radius show no effect, neither in the picture nor in ride height or driving.

The size of the wheel follows the radius of the tyre disc in the collision data (E051): tyre, rim and ride height change together by the same step. SixNG (pull request 60) says the same of the tread. Driving didn't change measurably between 26 and 45 cm.

**For producers:** set your car's tyre radius in the four tyre discs, in all three model files, and leave room in the arch: nothing keeps a larger wheel out of the body. `tools/edits.py ... tyre FACTOR` does it on a test copy. This scales rim and tyre together. The rim alone is a share of the tyre's radius, set by the look's slot `wheel_rim_size` (parts from 0.50 to 0.90, the Vitello's looks 0.73 to 0.82) or by the player in the workshop: the tyre's wall gets thinner or thicker, the car's height stays (E059). An add-on made from a donor offers it by itself.

Fill in all seven for your own wheels and brakes. PROJECT-OASIS starts from 0.09 and 0.45 of the tyre radius for the brake.
