+++
claim = "_mid and _hi list the lamp joints, each with the area of its glowing surface in square metres. The game divides the light of the lens by it: a number too large makes the lens dark, one too small makes it glare."
system = "lamps"
level = "consistent"
build = "1.0.2.1"
vehicles = ["vitello", "phoenix", "deviant", "schafter3", "italirsx", "thrax", "emerus", "asterope2", "granger3600lx", "yosemite1500", "rumpo", "sanchez", "mule"]
scope = "any vehicle"
depends_on = ["LAM-001"]
affects = ["LAM-002"]
unknown = ["How exactly the brightness follows the size; x20 and corrections by a factor of about 3 were tried", "Why 32 of 320 sizes are not the area, mostly small lamps and coarse levels"]

[[evidence]]
kind = "command"
run = 'python anatomy.py lamps'
expect = '(?s)vitello: no list\nvitello_mid: 23 joints.*vitello_hi: 23 joints.*emerus_hi: 23 joints'

[[evidence]]
kind = "command"
run = 'python anatomy.py lamps --types'
expect = '''mule: no list\nmule_mid: 25 joints'''
[[evidence]]
kind = "command"
run = 'python lampsizes.py all'
expect = '(?s)phoenix_hi: 22 lamps, 22 with a glowing surface, 22 sizes are its area.*together 288 of 320'

[[evidence]]
kind = "game"
experiment = "E052-six-small-questions.md"
runs = 2
seen = "lm11, lm12: all sizes x20: tail lenses clearly darker, headlamp glare small, light on the ground unchanged"

[[evidence]]
kind = "game"
experiment = "E052-six-small-questions.md"
runs = 2
seen = "ls against tb: sizes set to the lens areas of a new body: headlamps, size 0.0047 to 0.0154, lose 38 and 26 % of their light in the picture; brake lamps, 0.068 to 0.025, gain 36 and 34 %"

[[evidence]]
kind = "game"
experiment = "E052-six-small-questions.md"
runs = 2
seen = "fn against fo: the Furai, headlamps 0.0047 to 0.0159: lens 16 and 19 % darker in the picture, inside better visible, all else within 2 %"
+++
Skeleton `+0x50`. Nearly all entries are lamps; the Deviant adds its body and side markers, Thrax and Emerus the rear bumper. The sizes in _mid are about twice those in _hi, because that file holds two levels and their areas are added up.

**For producers:** `newcar.sh` does this. After building lenses in another way run `lampsizes.py --fix FILE.zft OUT.zft` on _hi and _mid. Without it the car keeps the donor's areas, and its lenses are too bright or too dark. In the picture the difference is much smaller than the ratio of the areas, because a bright lens is near white anyway: a factor of 3 gave 16 to 38 %.
